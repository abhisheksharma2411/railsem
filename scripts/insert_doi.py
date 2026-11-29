"""Write RailSem's Zenodo version DOI into the paper, metadata, README and CFF.

Run once, after the GitHub release of the version below has been archived by
Zenodo. The paper ships naming the release and no DOI, because a placeholder
in a posted preprint is worse than no DOI; this adds one sentence after the
release statement and nothing else.

The DOI goes in the artifact statement, the arXiv COMMENTS and README, and as
the top-level ``doi`` of CITATION.cff. It never goes in arXiv's External DOI
field, which is for the paper's own journal DOI.

Every target is anchored and the script fails if an anchor is missing, and it
refuses to run twice: an earlier version of this script in a sibling project
matched its anchor twice and appended the DOI twice.

Usage:  python scripts/insert_doi.py 10.5281/zenodo.NNNNNNNN
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "1.0.1"
PAPER = ROOT / "paper" / "railsem.tex"
META = ROOT / "paper" / "arxiv_metadata.txt"
CFF = ROOT / "CITATION.cff"
README = ROOT / "README.md"

PAPER_ANCHOR = re.compile(r"release\s+v" + re.escape(VERSION) + r"\.")
META_ANCHOR = f"(release v{VERSION})"
README_ANCHOR = f"Release **v{VERSION}**."


def main(doi: str) -> int:
    if not re.fullmatch(r"10\.5281/zenodo\.\d+", doi):
        print(f"refusing {doi!r}: not a Zenodo DOI")
        return 2
    texts = {p: p.read_text() for p in (PAPER, META, CFF, README)}
    if any(doi in t for t in texts.values()):
        print(f"{doi} is already present; refusing to insert it twice")
        return 1

    problems = []
    hits = PAPER_ANCHOR.findall(texts[PAPER])
    if len(hits) != 1:
        problems.append(f"{PAPER.name}: release anchor found {len(hits)} times")
    if texts[META].count(META_ANCHOR) != 1:
        problems.append(f"{META.name}: anchor {META_ANCHOR!r} not found exactly once")
    if texts[README].count(README_ANCHOR) != 1:
        problems.append(f"{README.name}: anchor {README_ANCHOR!r} not found exactly once")
    if re.search(r"^doi:", texts[CFF], re.M):
        problems.append(f"{CFF.name} already has a top-level doi")
    if problems:
        for p in problems:
            print(f"  {p}")
        return 1

    PAPER.write_text(PAPER_ANCHOR.sub(
        lambda m: m.group(0) + f" It is archived at DOI {doi}.", texts[PAPER], count=1))
    META.write_text(texts[META].replace(META_ANCHOR, f"(release v{VERSION}, DOI {doi})"))
    README.write_text(texts[README].replace(
        README_ANCHOR, README_ANCHOR + f" DOI [{doi}](https://doi.org/{doi})."))
    lines = texts[CFF].splitlines()
    at = next(i for i, l in enumerate(lines) if l.startswith("license:"))
    lines.insert(at, f'doi: "{doi}"')
    CFF.write_text("\n".join(lines) + "\n")
    print(f"inserted {doi} into {PAPER.name}, {META.name}, {README.name}, {CFF.name}")
    print("rebuild: make paper arxiv check-paper")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
