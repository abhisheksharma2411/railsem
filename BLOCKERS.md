# Blockers

Everything below needs the author's accounts or a decision; none of it can be
done from this checkout.

## The repository is private

`github.com/abhisheksharma2411/railsem` is private, and the paper's artifact
statement and the arXiv COMMENTS link to it. Make it public before the arXiv
submission, or the artifact link in a posted preprint does not resolve.

## Release v1.0.1 and its Zenodo DOI

Prepared locally and not executed: push the branch, tag `v1.0.1`, publish the
GitHub release, let Zenodo archive it (enable the repository in Zenodo first).
Then `python scripts/insert_doi.py 10.5281/zenodo.NNNNNNNN`, rebuild with
`make paper arxiv check-paper`, and commit. The DOI goes in the artifact
statement, COMMENTS, README and CITATION.cff, never in arXiv's External DOI.
`CITATION.cff` carries `date-released: 2026-11-29`; change it if the release
is cut on a later date.

## arXiv submission

Upload `paper/railsem-arxiv.tar.gz`; paste `paper/arxiv_abstract.txt`; fields
in `paper/arxiv_metadata.txt` (primary cs.DC, cross-lists cs.SE and cs.LO).
Needs the author's login.

## A modelling decision for the author

`adyen_multiple_partial_captures` takes `void_after_partial = True` from
HoldSpec, which Adyen does not document (see ASSUMPTIONS.md). It decides
whether that configuration is the corpus's one "clean on shape, wrong on the
clock" case. The paper reports both outcomes. Changing the value belongs in
HoldSpec's profile, followed by a new pin here and a rerun.

## HoldSpec's own metadata

HoldSpec's `CITATION.cff` at tag v1.0.4 (commit `2e864e1`) states
`version: 1.0.2`. RailSem pins the commit and the file hash, so this does not
affect any result, but HoldSpec's next release should fix it.

## No live provider sandboxes

The documented configurations state what Stripe and Adyen *document*, not what
their sandboxes do. Checking documentation against implementation is what
HoldSpec's conformance suite is for, and it has not been pointed at a live
sandbox.

## Provider documentation drifts

The quotations were retrieved on 2026-11-28. Two Stripe multicapture sentences
cited by HoldSpec had already been removed from the live page and were
replaced with current ones. `make check-docs` re-fetches the six pages and
reports any stored quotation that no longer appears.

## Sub-day settlement timing

Day-granular intervals cannot express cut-off times, weekends or holiday
calendars. A finer clock would need a calendar model and per-provider cut-off
data.
