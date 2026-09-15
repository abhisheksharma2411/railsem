# Assumptions

**Timing is whole days.** Real settlement has cut-offs, weekends and holidays.
A day-granular interval over-approximates the fast end and under-approximates
the slow one. Finer granularity would change the numbers and not the shape.

**A rail is modelled as a single payment in isolation.** Concurrency between
operations on one payment, and retry idempotency, are T8's subject and are not
here.

**The six archetypes are ours.** Written from published descriptions of how
those rail classes behave. They are not documented in the sense the other six
are, and every result resting on them says so.

**The documented six use only what their profiles record.** Capture counts,
authorisation validity and void-after-partial come from HoldSpec's provenance
records. Settlement, refund and dispute windows are not in those profiles and
are taken from the card archetype, marked assumed. The Adyen timing violation
does not depend on an assumed value — it turns on the documented ten-day
validity.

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
