# Claim-to-evidence matrix, limitations, readiness

| # | Claim | Evidence | Strength |
|---|---|---|---|
| C1 | A card-shaped interface is not refined by most rails | E1: 2 of 12 machines refine | Strong for this corpus |
| C2 | Documented card configurations disagree with each other | E1: captures ∈ {1,2,51,unlimited}, validity ∈ {7,10}d, with provenance URLs | **Strongest**; externally checkable, not ours |
| C3 | A structural checker certifies a wrong adapter | E3: `adyen_multiple_partial_captures` clean on shape, wrong on the documented 10-day validity | **Strong**; turns on a documented value |
| C4 | The honest interface over six rails offers two operations | E2: synthesis verified — every rail refines the result | Strong; construction is checked |
| C5 | Each lost promise has an identifiable cause | E2: 24 onboarding orders, same blame each time | Strong |
| C6 | Renaming removes the violation without fixing the semantics | E4: 2 safety violations → 0; SEPA fires nothing at all | Strong; and a stated limit of the method |
| C7 | Timing is a substantial share of failures | E3: 8 of 28, 28.6% | Property of our profiles |

## What the evidence does not support

- **Any specific provider's behaviour beyond what its documentation says.**
  The six archetypes are ours. C2 and C3 are the parts that are not.
- **Conformance.** Whether an implementation matches its documentation is
  unchecked here.
- **Field prevalence.** Twelve machines, one payment method documented, two
  providers.
- **Sub-day timing.** Cut-offs and settlement calendars are not modelled.

## Adversarial review, and what it changed

1. **The safety condition was wrong.** It counted client-initiated rail
   capabilities the interface does not expose, which the adapter never invokes.
   The synthesised interface failed its own verification under that reading —
   which is how the error surfaced. Corrected to spontaneous events only.
2. **Two profiles were malformed** — `settled` marked terminal with refunds
   still outgoing. Caught by the model validator.
3. **The corpus was entirely ours** until HoldSpec's documented profiles were
   consumed. Half of it now has provenance, and the paper distinguishes results
   resting on documented values from results resting on our archetypes.
4. **A rounding slip** — 29% written where the results give 28.6%. Caught by
   `verify_claims.py`.

## Reproducibility

`make reproduce` runs clean-room, fetching HoldSpec for the documented
profiles. 18 tests. `scripts/verify_claims.py` checks 36 numeric claims.

## Readiness

Ready to submit. Zenodo DOI unminted (see `BLOCKERS.md`).
