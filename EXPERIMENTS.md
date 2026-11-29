# Experiment log

## Iterations that changed the design

**The safety condition counted the wrong thing.** The first version flagged any
rail capability the interface lacked. But the adapter *is* the restriction: an
operation the client cannot name is one the adapter never invokes. The error
showed up as the synthesised interface, constructed to be refined by every
rail, failing its own verification. Corrected to spontaneous events only,
after which it verifies.

**Two rail profiles were malformed.** `settled` was listed as terminal for ACH
and SEPA while refunds and returns could still follow. The model validator
caught it, which is why the validator exists.

**Documented configurations were added from HoldSpec.** They disagree with one
another on documented values (capture count, authorisation validity), so the
finding stopped being only "our model of a rail does not match our model of an
interface".

**A rounding slip reached the paper.** 29% written where the results give
28.6%. Caught mechanically.

## Corrections in v1.0.1

**The synthetic profile was counted as documented.** v1.0.0 called all six
HoldSpec profiles documented because they were imported from HoldSpec.
`incremental_auth` has provider `synthetic` and no provenance, and it is one of
the two machines that refine. The correct split is 6 archetypes, 5 documented,
1 synthetic; none of the five documented configurations refines. The claim
checker had pinned the wrong values (documented 6, documented refining 1), so
it certified the error. Kinds are now declared and validated, and the checker
tests invariants that do not depend on typed values.

**Provenance was judged by key names.** A parameter counted as documented if
the profile's provenance happened to use a matching key. It is now a record per
parameter, with quotation and context, re-read against the live pages on
2026-11-28. Result: 10 of 50 machine parameters documented.

**HoldSpec was not pinned.** v1.0.0's results came from a sibling checkout
between two tags and recorded `version: unknown`. HoldSpec is now fetched by
commit and its `profiles.py` hash-checked; results record version, commit and
hash, and the provenance gate rejects any other.

**Onboarding order was sampled from a prefix.** "24 orders give the same
blame" used the first 24 lexicographic permutations, all beginning with ACH
then BNPL. All 720 orders now run: refund is removed by the instant rail in
every order; partial capture and void have no single cause.

**A margin claim was wrong.** The abstract said five timing violations survive
a three-day error, "the ten-versus-seven case among them". The five are all
BNPL; the two Adyen violations have a margin of exactly three days and a
three-day shift removes them.

## The experiments

| | question | result file |
|---|---|---|
| E1 | Which machines refine a card-shaped interface, by kind? | `e1_refinement.json` |
| E2 | What can the largest admitted interface promise, and what does each rail cost? | `e2_synthesis.json` |
| E3 | What does a checker without a clock miss, and does it depend on an assumption? | `e3_timing.json` |
| E4 | Does renaming a rail's event fix anything? | `e4_renaming.json` |
| E5 | How much do timing verdicts depend on day-granular transcription? | `e5_granularity.json` |

## Negative and null results

- **No documented configuration refines** the card-shaped interface.
- **No safety violations at all** across the corpus, once the condition was
  stated correctly. Rails do plenty the interface cannot name and nearly all of
  it is unreachable.
- **The "clean on shape, wrong on the clock" case depends on an assumed
  value.** Without HoldSpec's cancel-after-partial-capture for
  `adyen_multiple_partial_captures`, no machine is in that class.
- **The SEPA rename fires nothing**, no violation of any kind, and the
  semantics is still different. A limit of what refinement against this
  vocabulary can find.
- **86 of 87 satisfied timing checks have zero slack**, a consequence of the
  interface being written from the card archetype, not a discovery.
