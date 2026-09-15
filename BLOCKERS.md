# Blockers

## Zenodo DOI not minted

No Zenodo token on this machine. Enable the repository in Zenodo *before*
cutting the release, then run `scripts/insert_doi.py`.

## arXiv submission

Primary cs.DC, cross-list cs.SE, cs.LO. Needs the author's login.

## No live provider sandboxes

The documented profiles come from HoldSpec, which states what providers
*document* rather than what their sandboxes do — no PSP credentials were
available for either paper. Checking documentation against implementation is
what HoldSpec's conformance suite is for, and it has not been pointed at a
live sandbox.

## Sub-day settlement timing

Day-granular intervals cannot express cut-off times, weekends or holiday
calendars, all of which move real settlement. A finer clock would need a
calendar model and per-provider cut-off data.
