# Experiment log

## Iterations that changed the design

**The safety condition counted the wrong thing.** The first version flagged any
rail capability the interface lacked. But the adapter *is* the restriction: an
operation the client cannot name is one the adapter never invokes, so a card
rail supporting refunds behind an interface with no refund is a refund nobody
can reach. The error showed up as the synthesised interface — constructed to be
refined by every rail — failing its own verification. Corrected to spontaneous
events only, after which it verifies.

**Two rail profiles were malformed.** `settled` was listed as terminal for ACH
and SEPA while refunds and returns could still follow. The model validator
caught it, which is why the validator exists.

**The corpus was entirely our own invention** until HoldSpec's documented
profiles were consumed. That mattered more than expected: the documented
configurations disagree with one another, so the finding stopped being "our
model of a rail does not match our model of an interface" and became "two
providers' published card behaviour cannot both be abstracted by the interface
everyone writes."

**A rounding slip reached the paper.** 29% written where the results give
28.6%. Caught mechanically.

## The experiments

| | question | result file |
|---|---|---|
| E1 | Which machines refine a card-shaped interface? | `e1_refinement.json` |
| E2 | What can an honest interface promise, and what does each rail cost? | `e2_synthesis.json` |
| E3 | What does a checker without a clock miss? | `e3_timing.json` |
| E4 | Does renaming a rail's event fix anything? | `e4_renaming.json` |

## Negative and null results

- **No safety violations at all** across the corpus, once the condition was
  stated correctly. Rails do plenty the interface cannot name and nearly all of
  it is unreachable.
- **The SEPA rename fires nothing** — no violation of any kind — and the
  semantics is still wrong. A limit of what refinement against this vocabulary
  can find, reported rather than hidden.
- **Onboarding order does not matter**: 24 permutations give the same blame.
