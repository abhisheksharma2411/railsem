"""Six rails, and the one interface a platform puts over them.

The profiles are written from how these rails actually behave rather than from
how a payments API presents them, which is the whole point: an interface that
matched every rail's behaviour would not need checking.

What differs between them is not decoration.

*Card* separates authorisation from capture, allows partial capture, permits a
void before settlement and a refund after, and settles in a couple of days.
Most payment interfaces are shaped like a card rail because that is what their
authors saw first.

*ACH* has no authorisation to hold and no partial anything. A debit is
submitted and settles days later, and what comes back is not a refund but a
*return* initiated by the receiving bank, on its own clock.

*SEPA direct debit* settles faster and carries a statutory reversal right for
eight weeks that the payer exercises, not the merchant.

*Instant rails* settle on the spot and are irrevocable. There is no void and no
refund: undoing one means sending a separate payment the other way, which is a
different payment with its own identity and its own failure modes.

*Wallets* settle immediately but keep a refund path.

*Buy-now-pay-later* captures on shipment and settles a week out.

``ABSTRACT`` is the interface: a card-shaped machine, because that is the one
teams write. Whether each rail refines it is the question.
"""

from __future__ import annotations

from .lts import UNBOUNDED, Interval, Machine, Transition

I = Interval


def _m(name, initial, transitions, terminal) -> Machine:
    states = frozenset([initial] + [t.source for t in transitions]
                       + [t.target for t in transitions])
    return Machine(name=name, initial=initial, states=states,
                   transitions=tuple(transitions), terminal=frozenset(terminal))


#: The interface a platform exposes. Authorise, capture (in part if you like),
#: void before settlement, refund after, and expect settlement within two days.
ABSTRACT = _m(
    "abstract", "created",
    [
        Transition("created", "authorize", "authorized", I(0, 0)),
        Transition("created", "fail", "failed", I(0, 0), client_initiated=False),
        Transition("authorized", "capture", "captured", I(0, 1)),
        Transition("authorized", "capture_partial", "captured", I(0, 1)),
        Transition("authorized", "void", "voided", I(0, 0)),
        Transition("authorized", "expire", "expired", I(7, 7), client_initiated=False),
        Transition("captured", "void", "voided", I(0, 0)),
        Transition("captured", "settle", "settled", I(0, 2), client_initiated=False),
        Transition("settled", "refund", "refunded", I(0, 1)),
        Transition("settled", "dispute", "disputed", I(0, 120), client_initiated=False),
    ],
    terminal=["failed", "voided", "expired", "refunded", "disputed"],
)

CARD = _m(
    "card", "created",
    [
        Transition("created", "authorize", "authorized", I(0, 0)),
        Transition("created", "fail", "failed", I(0, 0), client_initiated=False),
        Transition("authorized", "capture", "captured", I(0, 1)),
        Transition("authorized", "capture_partial", "captured", I(0, 1)),
        Transition("authorized", "void", "voided", I(0, 0)),
        Transition("authorized", "expire", "expired", I(7, 7), client_initiated=False),
        Transition("captured", "void", "voided", I(0, 0)),
        Transition("captured", "settle", "settled", I(1, 2), client_initiated=False),
        Transition("settled", "refund", "refunded", I(0, 1)),
        Transition("settled", "dispute", "disputed", I(0, 120), client_initiated=False),
    ],
    terminal=["failed", "voided", "expired", "refunded", "disputed"],
)

#: No hold, no partial, and what comes back is a return on the bank's clock.
ACH = _m(
    "ach", "created",
    [
        Transition("created", "authorize", "authorized", I(0, 0)),
        Transition("created", "fail", "failed", I(0, 0), client_initiated=False),
        Transition("authorized", "capture", "captured", I(0, 0)),
        Transition("captured", "settle", "settled", I(2, 3), client_initiated=False),
        Transition("settled", "refund", "refunded", I(0, 1)),
        # A return is the receiving bank's, not the merchant's, and it can
        # arrive long after settlement.
        Transition("settled", "return", "returned", I(0, 60), client_initiated=False),
    ],
    terminal=["failed", "refunded", "returned"],
)

SEPA = _m(
    "sepa", "created",
    [
        Transition("created", "authorize", "authorized", I(0, 0)),
        Transition("created", "fail", "failed", I(0, 0), client_initiated=False),
        Transition("authorized", "capture", "captured", I(0, 0)),
        Transition("captured", "settle", "settled", I(1, 1), client_initiated=False),
        Transition("settled", "refund", "refunded", I(0, 1)),
        # The payer's statutory reversal right, eight weeks.
        Transition("settled", "reversal", "reversed", I(0, 56), client_initiated=False),
    ],
    terminal=["failed", "refunded", "reversed"],
)

#: Settles on the spot and cannot be undone. Undoing one means sending a
#: separate payment the other way, which is a different payment.
INSTANT = _m(
    "instant", "created",
    [
        Transition("created", "authorize", "authorized", I(0, 0)),
        Transition("created", "fail", "failed", I(0, 0), client_initiated=False),
        Transition("authorized", "capture", "captured", I(0, 0)),
        Transition("captured", "settle", "settled", I(0, 0), client_initiated=False),
    ],
    terminal=["failed", "settled"],
)

WALLET = _m(
    "wallet", "created",
    [
        Transition("created", "authorize", "authorized", I(0, 0)),
        Transition("created", "fail", "failed", I(0, 0), client_initiated=False),
        Transition("authorized", "capture", "captured", I(0, 0)),
        Transition("authorized", "void", "voided", I(0, 0)),
        Transition("captured", "settle", "settled", I(0, 0), client_initiated=False),
        Transition("settled", "refund", "refunded", I(0, 1)),
        Transition("settled", "dispute", "disputed", I(0, 90), client_initiated=False),
    ],
    terminal=["failed", "voided", "refunded", "disputed"],
)

BNPL = _m(
    "bnpl", "created",
    [
        Transition("created", "authorize", "authorized", I(0, 0)),
        Transition("created", "fail", "failed", I(0, 0), client_initiated=False),
        Transition("authorized", "capture", "captured", I(0, 30)),
        Transition("authorized", "capture_partial", "captured", I(0, 30)),
        Transition("authorized", "void", "voided", I(0, 0)),
        Transition("authorized", "expire", "expired", I(30, 30), client_initiated=False),
        Transition("captured", "settle", "settled", I(5, 7), client_initiated=False),
        Transition("settled", "refund", "refunded", I(0, 1)),
        Transition("settled", "dispute", "disputed", I(0, 180), client_initiated=False),
    ],
    terminal=["failed", "voided", "expired", "refunded", "disputed"],
)

RAILS = {m.name: m for m in (CARD, ACH, SEPA, INSTANT, WALLET, BNPL)}

#: How each rail's vocabulary maps onto the interface's. An adapter that has no
#: mapping for one of its rail's operations is hiding it from the client, which
#: is a finding rather than a gap in the profile.
DEFAULT_RENAMING: dict[str, dict[str, str]] = {
    "card": {},
    "ach": {"return": "dispute"},          # both are "money came back"
    "sepa": {"reversal": "dispute"},
    "instant": {},
    "wallet": {},
    "bnpl": {},
}
