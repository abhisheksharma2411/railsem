# RailSem

**The interface is a card interface.** Payment platforms put one interface over
many providers (authorize, capture, capture_partial, void, refund), and those
five are a card rail's operations, because the card integration was written
first. RailSem checks mechanically whether other rails can honour it.

Release **v1.0.1**. DOI [10.5281/zenodo.24647260](https://doi.org/10.5281/zenodo.24647260). Paper: `paper/railsem.pdf`.

## What is checked

The interface and each rail are transition systems whose transitions carry a
window of whole days. Refinement is a search over their product, with three
failure kinds: **safety** (the rail does something on its own the interface
cannot name), **availability** (the interface offers what the rail cannot do)
and **timing** (a matched transition's window is outside the interface's).
Every failure comes with a trace.

## The corpus: twelve machines of three kinds

| kind | count | what it is |
|---|---|---|
| rail archetypes | 6 | card, ACH, SEPA, instant, wallet, BNPL; written by us |
| documented configurations | 5 | Stripe default card, multicapture, overcapture; Adyen default capture, multiple partial captures. Built from [HoldSpec](https://github.com/abhisheksharma2411/holdspec)'s provider profiles |
| synthetic configuration | 1 | HoldSpec's `incremental_auth`: provider `synthetic`, no provenance |

The kind of each machine is declared in `src/railsem/documented.py` and
checked against the data; it is never inferred from where a profile came from.
Every parameter a documented machine reads has a record in
`src/railsem/provenance.py`: **documented** (provider page, verbatim quotation,
retrieval date, transaction context) or **assumed** (with the reason). Of the
50 parameters the five documented machines read, **10 are documented**.

## Results

**Two of twelve machines refine the interface: the card archetype and the
synthetic configuration. None of the five documented provider configurations
refines it.**

| | all | archetypes | documented | synthetic |
|---|---|---|---|---|
| machines | 12 | 6 | 5 | 1 |
| refine | 2 | 1 | 0 | 1 |
| availability violations | 20 | 13 | 7 | 0 |
| timing violations | 8 | 6 | 2 | 0 |
| safety violations | 0 | 0 | 0 | 0 |

**Timing.** Both documented timing violations are Adyen's ten-day validity for
Visa cardholder-initiated card-not-present authorisations against the
interface's seven days. Each has a three-day margin, so a one- or two-day
transcription error does not remove it. `adyen_multiple_partial_captures` is
clean on shape and wrong only on the clock, **but only** under the
cancel-after-partial-capture step HoldSpec models and Adyen does not document.
Without it, the configuration also has an availability violation and a
structural check rejects it. E3 reports both.

**What survives.** The largest interface the model admits (tested sound and
maximal):

| over | operations that survive |
|---|---|
| the interface as written | authorize, capture, capture_partial, refund, void |
| the five documented configurations | authorize, capture, refund, void |
| the six rail archetypes | authorize, capture |
| all twelve machines | authorize, capture |

Over all 720 onboarding orders of the archetypes, refund is removed by the
instant rail every time and by nothing else. Partial capture and void have no
single cause.

**Renaming is not refinement.** Presenting an ACH return and a SEPA reversal as
disputes removes both safety violations and leaves 60 and 64 days of the
dispute window unused. For SEPA the renaming triggers nothing at all.

## Reproducing

```bash
make reproduce   # clean room: fetch pinned HoldSpec, E1-E5, tables, figures,
                 # paper, tests, every gate, arXiv package
make verify      # claims, taxonomy invariants, provenance, generated tables
make check-paper # LaTeX logs, arXiv archive build, metadata counts, abstract
```

HoldSpec is pinned to **v1.0.4, commit `2e864e1`**
([10.5281/zenodo.23226338](https://doi.org/10.5281/zenodo.23226338)) and its
`profiles.py` is hash-checked on every import. A sibling checkout is used only
if named in `RAILSEM_HOLDSPEC_SRC`, and must pass the same hash check. Results
record the HoldSpec version, commit and hash, and `scripts/check_provenance.py`
rejects any other.

`make check-docs` (network) re-fetches the six provider pages and confirms each
stored quotation still appears verbatim.

## Layout

```
src/railsem/
  lts.py         transition systems with day intervals
  rails.py       six rail archetypes + the card-shaped interface
  documented.py  the declared taxonomy; machines built from HoldSpec profiles
  provenance.py  per-parameter documented/assumed records, verbatim quotes
  refine.py      the three conditions: safety, availability, timing
  synthesis.py   the largest interface a set of machines admits
  perturb.py     transcription-error sweeps (E5)
  _p4.py         HoldSpec, pinned by commit and file hash
experiments/     E1-E5
scripts/         table emitters, claim checker, provenance and paper gates
```

## Limitations

Timing is whole days, checked transition by transition: no cut-offs, weekends,
holidays or clocks across transitions. The six archetypes are **ours**; results
resting on them, including "only authorize and capture survive", inherit that.
The documented configurations are five card configurations from two providers,
and only 10 of their 50 machine parameters are documented; settlement, refund
and dispute windows never are. Provider documentation changes; the quotations
were retrieved on 2026-11-28. See `ASSUMPTIONS.md`.

## Changes in v1.0.1

v1.0.0 counted HoldSpec's synthetic `incremental_auth` profile as a documented
configuration, so v1.0.0 reported six documented configurations, one of which
refined. The correct statement is five documented configurations, none
of which refines, plus one synthetic configuration that does. v1.0.1 also pins
HoldSpec by commit and hash (v1.0.0 used whatever sibling checkout existed),
replaces key-name provenance with per-parameter records, runs all 720
onboarding orders (v1.0.0's 24 all began with ACH), corrects the claim that the
Adyen violation survives a three-day error (its margin is exactly three days),
and generates every results table from `results/`.

## Licence

MIT. Author: Abhishek Sharma (ORCID 0009-0007-1103-2103).
