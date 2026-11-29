# Assumptions

**Timing is whole days.** Real settlement has cut-offs, weekends and holidays.
A day-granular interval over-approximates the fast end and under-approximates
the slow one. Finer granularity would change the numbers and not the shape.

**Timing is checked transition by transition.** Each matched transition's
window must lie inside the interface's; there are no clocks across transitions.

**A rail is modelled as a single payment in isolation.** Concurrency between
operations on one payment, and retry idempotency, are not modelled.

**The corpus has three kinds of machine, declared, not inferred.** Six rail
archetypes; five configurations derived from published Stripe and Adyen
documentation; one synthetic configuration (HoldSpec's `incremental_auth`,
provider `synthetic`, no provenance). `src/railsem/documented.py` declares the
kind of every HoldSpec profile and `validate()` rejects an unclassified
profile, a documented profile whose provider is not Stripe or Adyen or which
has no provenance, and any split other than 6/5/1.

**The six archetypes are ours.** Written from how those rail classes behave.
They are not documented in the sense the five configurations are, and every
result resting on them says so.

**A documented machine reads ten parameters, and ten of the fifty are
documented.** Capture count, cancel-after-partial and authorisation validity
come from the profile; every window, including settlement, refund and dispute,
is the card archetype's. `src/railsem/provenance.py` records each parameter as
documented (URL, verbatim quotation, retrieval date 2026-11-28, transaction
context) or assumed (with the reason). Seven of ten structural and three of 25
timing parameters are documented; no settlement, refund or dispute window is.

**Documented values hold only in their stated context.** Stripe's seven days
is its customer-initiated card-not-present window; Adyen's ten days is Visa's
validity for cardholder-initiated card-not-present transactions. Neither is
generalised to other schemes, initiation types or card presence. Adyen's
separate 28-day platform expiry is recorded and not used.

**Three values are inferred within a provider, and marked assumed.** Stripe's
multicapture and overcapture pages state no authorisation window, so their
seven days comes from Stripe's general hold page; the overcapture page states
no capture count or partial-capture behaviour, so those come from the same
page.

**One modelling choice is HoldSpec's and is not documented by Adyen.**
`adyen_multiple_partial_captures` has `void_after_partial = True`: HoldSpec
models an explicit cancel of the remainder after a partial capture. Adyen
documents that the remainder is not cancelled automatically and that a
captured payment can no longer be cancelled. RailSem keeps HoldSpec's value so
the machine is the one HoldSpec checked, marks it assumed, and E3 reports the
configuration both ways: with the value it is the one machine clean on shape
and wrong only on the clock; without it, it also fails availability and a
structural check rejects it. Changing the value is a one-line change in
HoldSpec's profile and a rerun.

**The two documented timing violations rest on documented values.** Both are
Adyen's ten days against the interface's seven, with a three-day margin.

**The synthesis is sound and maximal relative to the candidate.** It keeps a
client transition only if every machine has it from the same state and gives
each kept window the hull of the machines' windows. Soundness (every machine
refines the result) and maximality (restoring any dropped client operation, or
tightening any window by a day, breaks refinement) are both tested.

**The synthesis assumes rails share state names.** These do, because they share
a lifecycle. Rails with a genuinely different shape need a state correspondence
supplied rather than inferred, and that is a limitation rather than a default.

**Safety counts spontaneous events only.** The adapter is the restriction: a
capability the interface does not expose is one the adapter never invokes. Our
first version counted every unexposed capability and was wrong, which showed up
as the synthesised interface failing its own verification.

**No conformance claim.** The check is between a model of a provider and a
model of an interface. Whether the provider's implementation matches its own
documentation is a separate question with a separate instrument.
