# Peer review — RailSem

Adversarial review run 2026-09-29. Numbers re-derived from `results/*.json`
directly rather than from the prose or from `scripts/verify_claims.py`.

**Recommendation: accept.** The paper anticipates its own strongest objection
and answers it in the body before a reviewer can raise it. No correctness
defect found.

---

## Claims checked against the artifact

| Claim | Source | Verdict |
|---|---|---|
| Twelve machines, six archetypes and six documented | `e1.machines` 12, `archetypes` 6, `documented` 6 | exact |
| Two refine a card-shaped interface | `e1.n_refining` = 2 (`card`, `incremental_auth`) | exact |
| One of the ten failures is invisible to a structural checker | 12 − 2 = 10; `e3.n_hidden` = 1 (`adyen_multiple_partial_captures`) | exact |
| Greatest-common interface is authorize + capture | `e2.surviving_over_everything` = `["authorize","capture"]` | exact |
| Partial capture already gone over documented configs alone | `surviving_over_documented` omits `capture_partial` | exact |
| 7 of 8 timing violations survive a day of error, 5 survive three | `e5.violations_surviving_n_day_error` `{1:7, 2:7, 3:5}`, `base_timing_violations` 8 | exact |
| Renaming removes both structural violations | `e4.safety_violations_before` 2 → `after` 0 | exact |
| Sixty days of advertised window the event never uses | `e4.rows[0].unused_window_days` = 60 (ACH `[0,60]d` in `[0,120]d`) | exact |

## The objection the paper already answers

I went looking for an asymmetry in the sensitivity analysis: the paper reports
the robustness of its *violations* (7 of 8 survive a day of transcription
error) while `satisfied_checks_with_zero_slack` is 86 of 87 — meaning almost
every passing check passes by exactly zero days, so a one-day error in the
other direction would flip them.

The paper raises this itself, reports the 77 new violations a one-day widening
creates, and then writes: *"That last number is a fact about the corpus's
construction and not a discovery, and it would be dishonest to present it as
one."* The interface is the card machine with one window relaxed, so a check
the card rail satisfies it satisfies to the day. That is the correct reading
and the paper reaches it unprompted.

## Minor

### 1. `satisfied_margins` is truncated and the field name does not say so

`e5_granularity.py:108` stores `sorted(satisfied, ...)[:40]`, so the array holds
40 of the 87 satisfied checks. Anyone re-deriving `satisfied_checks_with_zero_slack`
from that array gets 40, not 86, and would report an inconsistency that is not
there. A `satisfied_margins_truncated_to` field, or a name ending `_sample`,
would cost nothing. This cost me a detour and would cost a reviewer one too.

## Scope, correctly stated by the paper

Half the corpus is authored archetypes; the other half derives from documented
provider profiles carrying the URL each capability was read from, which is the
half with external evidential weight. Windows are whole days while the
documentation is not, which is exactly why the sensitivity sweep exists.

**AI-written style score: 1/10.** One occurrence of "robust" in the rendered
PDF, used technically. No other markers.
