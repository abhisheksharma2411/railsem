"""Where each parameter of each documented configuration comes from.

RailSem builds five card-rail machines from HoldSpec's provider profiles. A
profile carries numbers and, for some of them, a URL and a sentence. Version
1.0.0 of this repository reduced that to a URL per field and then called every
field that had *any* URL "documented". Read against the pages, that was wrong
in both directions: some quotations did not establish the value they were
filed under, and some values had no quotation at all.

This module is the record that replaces it. It is owned by RailSem, not
HoldSpec, so correcting it does not require a HoldSpec release. Every entry
names the parameter the refinement check actually reads, the value the machine
uses, and one of two statuses:

``documented``
    A quotation from the cited page, retrieved on the date given, states the
    value in the transaction context given. Where the value follows from the
    quotation by one step (a partial capture releases the remainder, so there
    is nothing left to void), that step is written in ``note``. A value read
    from a table is marked ``form="table"`` and the quotation is the table row,
    not a sentence the page does not contain.

``assumed``
    No quotation on the configuration's own page establishes the value. It may
    be the card archetype's, or a fact from a different page applied by
    inference, or a modelling choice; ``note`` says which. A value is never
    ``documented`` merely because the profile contains a number.

Scheme- and transaction-specific facts stay specific. Stripe's seven days is
the customer-initiated card-not-present window; Adyen's ten days is Visa's
period for cardholder-initiated card-not-present transactions, and Adyen
separately expires authorisations after 28 days. Neither is "the provider's
validity".

Every quotation below was re-read on the live page on :data:`RETRIEVED`.
``scripts/check_doc_quotes.py`` re-fetches them.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

RETRIEVED = "2026-11-28"

DOCUMENTED = "documented"
ASSUMED = "assumed"

STRIPE_HOLD = "https://docs.stripe.com/payments/place-a-hold-on-a-payment-method"
STRIPE_MULTI = "https://docs.stripe.com/payments/multicapture"
STRIPE_OVER = "https://docs.stripe.com/payments/overcapture"
ADYEN_CAPTURE = "https://docs.adyen.com/online-payments/capture/"
ADYEN_ADJUST = "https://docs.adyen.com/online-payments/adjust-authorisation/"
ADYEN_CANCEL = "https://docs.adyen.com/online-payments/cancel/"

#: Parameters the refinement check reads from a documented configuration, in
#: the order the provenance table presents them. ``max_captures`` decides
#: whether the machine has ``capture_partial``; ``void_after_partial`` whether
#: it has ``captured --void--> voided``; ``validity_days`` the ``expire``
#: window. The rest are timing windows taken from the card archetype.
STRUCTURAL = ("max_captures", "void_after_partial")
TIMING = ("validity_days", "capture_window", "settlement_window",
          "refund_window", "dispute_window")
#: Point windows the archetype fixes at [0,0]: authorize, fail and void are
#: modelled as instantaneous. Recorded as assumed so nothing is silently
#: omitted from the audit; not shown as table columns.
INSTANTANEOUS = ("authorize_window", "fail_window", "void_window")
MACHINE_PARAMETERS = STRUCTURAL + TIMING + INSTANTANEOUS

#: Recorded because the profile carries it, but no transition reads it: the
#: interface has no operation that captures more than was authorised.
UNUSED_BY_MACHINE = ("over_capture_pct",)


@dataclass(frozen=True)
class Source:
    url: str
    #: Verbatim from the page as retrieved. For ``form="table"`` it is one or
    #: more whole rows, one per line, each row's cells joined by " | " exactly
    #: as the page has them (an empty cell under a merged group label stays
    #: empty), and ``header`` is the table's column-header row.
    quote: str
    retrieved: str = RETRIEVED
    form: str = "prose"
    header: str = ""


@dataclass(frozen=True)
class Fact:
    profile: str
    parameter: str
    value: object
    status: str
    provider: str
    #: The transaction context the value holds in: scheme, initiation,
    #: presence, configuration. Empty only where no context narrows it.
    context: str
    sources: tuple[Source, ...] = ()
    note: str = ""

    def as_dict(self) -> dict:
        d = asdict(self)
        d["sources"] = [asdict(s) for s in self.sources]
        return d


_ARCHETYPE = ("The card archetype's window. No provider page in the corpus "
              "states settlement, refund, dispute or capture timing for this "
              "configuration.")
_INSTANT = "Modelled as instantaneous, as in the card archetype."


def _windows(profile: str, provider: str) -> list[Fact]:
    """The archetype-supplied windows, identical for every documented profile."""
    from .rails import CARD

    by_op = {(t.source, t.op): t.when for t in CARD.transitions}
    spec = {
        "capture_window": by_op[("authorized", "capture")],
        "settlement_window": by_op[("captured", "settle")],
        "refund_window": by_op[("settled", "refund")],
        "dispute_window": by_op[("settled", "dispute")],
        "authorize_window": by_op[("created", "authorize")],
        "fail_window": by_op[("created", "fail")],
        "void_window": by_op[("authorized", "void")],
    }
    return [Fact(profile, name, str(w), ASSUMED, provider,
                 "Every transaction under this configuration; taken from the "
                 "card archetype, not from the provider.",
                 note=_INSTANT if name in INSTANTANEOUS else _ARCHETYPE)
            for name, w in spec.items()]


# --- the quotations, verbatim as retrieved -----------------------------------

_S_ONE_CAPTURE = Source(
    STRIPE_HOLD,
    "Although some card payments are eligible for multicapture, you can only "
    "perform one capture on an authorized payment for most payments. If you "
    "partially capture a payment, you can’t perform another capture for "
    "the difference.")
_S_PARTIAL_RELEASES = Source(
    STRIPE_HOLD, "A partial capture automatically releases the remaining amount.")
_S_CIT_CNP_TABLE = Source(
    STRIPE_HOLD,
    "Visa | 5 days* | 7 days\n"
    "Mastercard | 7 days | 7 days\n"
    "American Express | 7 days | 7 days\n"
    "Discover | 7 days | 7 days",
    form="table",
    header="Card brand | Merchant-Initiated Transaction authorization validity "
           "window | Customer-Initiated Transaction authorization validity window")
_S_MULTI_COUNT = Source(
    STRIPE_MULTI,
    "Stripe allows up to 50 non-final captures for a single PaymentIntent. You "
    "can then perform one additional final capture to complete the payment.")
_S_MULTI_PARTIAL_END = Source(
    STRIPE_MULTI,
    "Uncaptured PaymentIntents transition to canceled, while partially "
    "captured PaymentIntents transition to succeeded.")
_S_OVER_LIMIT = Source(
    STRIPE_OVER,
    # The last row of the Visa* group; its card-brand cell is empty on the page.
    " | Global** | All other merchant categories | +15%",
    form="table",
    header="Card brand | Merchant country | Merchant category | Percent limit")
_A_AUTO_CANCEL = Source(
    ADYEN_CAPTURE,
    "Any unclaimed amount that is left over after partially capturing a "
    "payment is automatically cancelled.")
_A_MULTI_DISABLED = Source(
    ADYEN_CAPTURE,
    "Multiple partial capture is disabled by default, so you need to contact "
    "our Support Team to enable this feature.")
_A_MULTI_NOT_CANCELLED = Source(
    ADYEN_CAPTURE,
    "The unclaimed amount after an initial partial capture is not "
    "automatically cancelled.")
_A_NO_CANCEL_AFTER_CAPTURE = Source(
    ADYEN_CANCEL, "After a payment has been captured, you can no longer cancel it.")
_A_VISA_CIT_CNP = Source(
    ADYEN_ADJUST,
    "Capturing Visa cardholder-initiated card-not-present transactions (CIT "
    "CnP) after the 10-day validity period may also incur an additional "
    "Extended Authorisation scheme fee, depending on regional requirements.")
_A_VISA_CIT_CNP_ROW = Source(
    ADYEN_ADJUST,
    "Visa | All | CNP Cardholder-initiated transactions (CIT) Applies to: "
    "Ecommerce / ContAuth + CardOnFile Ecommerce + Subscription / "
    "UnscheduledCardOnFile | All | All | 10 days",
    form="table",
    header="Scheme | Debit/credit | Environment | Authorization type | MCC | Days")
_A_PLATFORM_28 = Source(
    ADYEN_ADJUST,
    "For the global card schemes, Adyen expires (pre-)authorization requests "
    "automatically after 28 days from the day the payment is authorized.")

_STRIPE_CIT_CNP = ("Customer-initiated, card-not-present; Visa, Mastercard, "
                   "American Express and Discover. Not the merchant-initiated "
                   "Visa window (5 days, exactly 4 days 18 hours), not "
                   "card-present (2 days; Visa 5), and not an extended "
                   "authorization.")
_ADYEN_VISA = ("Visa scheme validity for cardholder-initiated card-not-present "
               "transactions, standard authorisation. Not Extended-Auth (30 "
               "days) or the pre-authorisation rows. This is the scheme's "
               "period; Adyen separately expires authorisations after 28 days "
               "for the global card schemes, which also lies outside a "
               "seven-day promise.")

_INHERITED_VALIDITY = (
    "This configuration's own page states no authorisation window. Seven days "
    "is the place-a-hold page's customer-initiated card-not-present window, "
    "applied here by inference.")


FACTS: tuple[Fact, ...] = (
    # --- Stripe, default -----------------------------------------------------
    Fact("stripe_card_default", "max_captures", 1, DOCUMENTED, "Stripe",
         "Online card payments without multicapture; Stripe qualifies the rule "
         "as holding 'for most payments'.", (_S_ONE_CAPTURE,)),
    Fact("stripe_card_default", "void_after_partial", False, DOCUMENTED, "Stripe",
         "Single-capture card payments.", (_S_PARTIAL_RELEASES,),
         note="The remainder is released by the partial capture itself, so "
              "nothing is left authorised to void."),
    Fact("stripe_card_default", "validity_days", 7.0, DOCUMENTED, "Stripe",
         _STRIPE_CIT_CNP, (_S_CIT_CNP_TABLE,)),
    *_windows("stripe_card_default", "Stripe"),

    # --- Stripe, multicapture ------------------------------------------------
    Fact("stripe_multicapture", "max_captures", 51, DOCUMENTED, "Stripe",
         "Multicapture: online card payments with manual capture, on IC+ "
         "pricing; most networks restrict it to card-not-present sales of "
         "goods shipped separately.", (_S_MULTI_COUNT,),
         note="50 non-final captures plus one final capture."),
    Fact("stripe_multicapture", "void_after_partial", False, DOCUMENTED, "Stripe",
         "Multicapture.", (_S_MULTI_PARTIAL_END,),
         note="A partially captured PaymentIntent ends succeeded, never "
              "canceled; its remainder is released by a final capture or when "
              "the authorisation window expires."),
    Fact("stripe_multicapture", "validity_days", 7.0, ASSUMED, "Stripe",
         _STRIPE_CIT_CNP, note=_INHERITED_VALIDITY),
    *_windows("stripe_multicapture", "Stripe"),

    # --- Stripe, overcapture -------------------------------------------------
    Fact("stripe_overcapture", "max_captures", 1, ASSUMED, "Stripe",
         "Overcapture.",
         note="The overcapture page states no capture count. One capture is "
              "the place-a-hold page's rule for most payments, applied here "
              "by inference."),
    Fact("stripe_overcapture", "void_after_partial", False, ASSUMED, "Stripe",
         "Overcapture.",
         note="The overcapture page does not address partial capture. That a "
              "partial capture releases the remainder is the place-a-hold "
              "page's statement, applied here by inference."),
    Fact("stripe_overcapture", "validity_days", 7.0, ASSUMED, "Stripe",
         _STRIPE_CIT_CNP, note=_INHERITED_VALIDITY),
    Fact("stripe_overcapture", "over_capture_pct", 15.0, DOCUMENTED, "Stripe",
         "Visa, merchant country global, 'all other merchant categories'. The "
         "same table gives +15% to +30% for other networks, countries and "
         "merchant categories.", (_S_OVER_LIMIT,),
         note="No transition reads this value: the interface has no operation "
              "that captures more than was authorised."),
    *_windows("stripe_overcapture", "Stripe"),

    # --- Adyen, default ------------------------------------------------------
    Fact("adyen_card_default", "max_captures", 1, DOCUMENTED, "Adyen",
         "Adyen's default capture configuration; multiple partial capture is "
         "off unless enabled by Adyen support.",
         (_A_AUTO_CANCEL, _A_MULTI_DISABLED),
         note="The remainder is cancelled after the first partial capture, so "
              "no second capture is possible."),
    Fact("adyen_card_default", "void_after_partial", False, DOCUMENTED, "Adyen",
         "Adyen's default capture configuration.",
         (_A_AUTO_CANCEL, _A_NO_CANCEL_AFTER_CAPTURE),
         note="Nothing remains authorised after a partial capture, and a "
              "captured payment cannot be cancelled."),
    Fact("adyen_card_default", "validity_days", 10.0, DOCUMENTED, "Adyen",
         _ADYEN_VISA, (_A_VISA_CIT_CNP, _A_VISA_CIT_CNP_ROW, _A_PLATFORM_28)),
    *_windows("adyen_card_default", "Adyen"),

    # --- Adyen, multiple partial captures ------------------------------------
    Fact("adyen_multiple_partial_captures", "max_captures", -1, DOCUMENTED,
         "Adyen",
         "Multiple partial captures, enabled on request by Adyen support. No "
         "fixed limit on their number is stated.",
         (_A_MULTI_NOT_CANCELLED, _A_MULTI_DISABLED),
         note="-1 is HoldSpec's encoding of 'more than one, no stated limit'."),
    Fact("adyen_multiple_partial_captures", "void_after_partial", True, ASSUMED,
         "Adyen", "Multiple partial captures.",
         (_A_MULTI_NOT_CANCELLED, _A_NO_CANCEL_AFTER_CAPTURE),
         note="HoldSpec models an explicit cancel of the remainder after a "
              "partial capture, and RailSem consumes that model. The capture "
              "page says only that the remainder is not cancelled "
              "automatically; the cancel page says a captured payment can no "
              "longer be cancelled. The value is therefore not documented, and "
              "it is the reason this configuration has no availability "
              "violation: without it the interface's void after capture is "
              "unavailable. E3 reports the configuration's verdict both ways."),
    Fact("adyen_multiple_partial_captures", "validity_days", 10.0, DOCUMENTED,
         "Adyen", _ADYEN_VISA, (_A_VISA_CIT_CNP, _A_VISA_CIT_CNP_ROW, _A_PLATFORM_28),
         note="HoldSpec v1.0.4 cites a sentence for this value that states no "
              "period ('The authorisation is valid for a limited period ...'). "
              "Replaced with the sentence that ties ten days to Visa CIT CnP."),
    *_windows("adyen_multiple_partial_captures", "Adyen"),
)


def facts_for(profile: str) -> list[Fact]:
    return [f for f in FACTS if f.profile == profile]


def fact(profile: str, parameter: str) -> Fact:
    hits = [f for f in FACTS if f.profile == profile and f.parameter == parameter]
    if len(hits) != 1:
        raise KeyError(f"{profile}.{parameter}: {len(hits)} provenance records")
    return hits[0]


def profiles() -> list[str]:
    return sorted({f.profile for f in FACTS})


def summary(profile: str) -> dict:
    """Counts over the parameters the machine reads."""
    rows = [f for f in facts_for(profile) if f.parameter in MACHINE_PARAMETERS]
    return {"documented": sum(f.status == DOCUMENTED for f in rows),
            "assumed": sum(f.status == ASSUMED for f in rows),
            "parameters": len(rows)}
