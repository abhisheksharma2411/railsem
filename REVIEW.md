# Claim-to-evidence matrix, limitations, readiness

Release v1.0.1. Corpus: 6 rail archetypes, 5 documented configurations
(Stripe, Adyen), 1 synthetic configuration.

| # | Claim | Evidence | Strength |
|---|---|---|---|
| C1 | Two of twelve machines refine the card-shaped interface: the card archetype and the synthetic configuration | E1 `refining_by_kind` | Exact for this corpus |
| C2 | None of the five documented configurations refines it | E1 `refining_by_kind.documented` = [] | **Strongest**; rests on provider-documented capture counts and validity |
| C3 | Documented configurations disagree on documented values | captures 1 / 51 / no limit; validity 7d (Stripe CIT CNP) vs 10d (Visa CIT CNP at Adyen) | Strong, externally checkable; cancel-after-partial differs only via an assumed value |
| C4 | A structural checker certifies a configuration that does not refine | E3: `adyen_multiple_partial_captures` clean on shape, 10d vs 7d | **Conditional**: the timing violation rests on documented values; the shape cleanliness rests on HoldSpec's undocumented cancel-after-partial. E3 `sensitivity` reports both |
| C5 | The largest interface over the archetypes offers authorize and capture | E2, verified sound; maximality tested | Strong; rests on our archetypes |
| C6 | Over the documented configurations partial capture is lost | E2 `over_documented`; lost to configurations whose single capture is documented | Strong |
| C7 | Refund is lost to the instant rail and nothing else | E2: 720 of 720 orders | Strong; partial capture and void have no single cause |
| C8 | Renaming removes the violation without fixing the semantics | E4: 2 safety violations to 0; SEPA fires nothing | Strong; a stated limit of the method |
| C9 | Timing verdicts tolerate small transcription error | E5: 7 of 8 margins above one day; the two Adyen margins are exactly three | Strong for one- and two-day errors |

## What the evidence does not support

- **Provider behaviour beyond the documentation.** 10 of the 50 parameters the
  documented machines read are documented; no settlement, refund or dispute
  window is.
- **Any documented value outside its stated context** (scheme, initiation,
  card presence).
- **Conformance.** Whether an implementation matches its documentation is
  unchecked here.
- **Field prevalence.** Five card configurations from two providers.
- **Sub-day timing.** Cut-offs and settlement calendars are not modelled.

## Adversarial review, and what it changed

v1.0.0 (see PEER_REVIEW.md, which accepted it) contained five errors that
v1.0.1 corrects; EXPERIMENTS.md describes each:

1. the synthetic profile counted as documented, and a claim checker that
   pinned the wrong counts;
2. provenance judged by key names;
3. HoldSpec unpinned;
4. onboarding order sampled from a prefix that always began with ACH;
5. a false claim that the Adyen violation survives a three-day error.

## Gates

`make verify`: 85 claims against `results/`, taxonomy invariants (split,
refiners, provider and provenance of every documented configuration), forbidden
v1.0.0 phrasings, placeholders, HoldSpec pin and clean-tree provenance,
generated tables current, prose numbers. `make check-paper`: zero overfull
boxes, warnings, undefined references or missing files in both the main build
and the standalone build from the extracted arXiv archive; metadata page,
figure and table counts equal to the PDF and source; abstract ASCII and at
most 1,920 characters; no placeholder or stale-release text. 81 tests, each
gate with a positive control.

## Readiness

Prepared and validated locally. Not ready to post until the items in
BLOCKERS.md that need the author are done: the repository is private, and the
v1.0.1 release and its DOI do not exist yet.
