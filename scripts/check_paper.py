"""Gate the paper, its arXiv package and its metadata on the built artefacts.

Fails when:

* the main build log (paper/railsem.log) has an overfull box, an undefined
  citation or reference, a missing file, a balance warning, any LaTeX or
  package warning, or an error;
* the standalone arXiv build (scripts/make_arxiv.py, compiled from the
  extracted archive) reported any of the same, or a different page count;
* the page, figure or table count in the metadata's COMMENTS differs from the
  final PDF and the source;
* the abstract file is not what the paper's abstract generates, is not ASCII,
  or is longer than arXiv's 1,920 characters;
* the metadata names an External DOI, a report number or a journal reference,
  or the wrong categories;
* any of the paper, metadata, README or CITATION.cff carries a placeholder or
  forthcoming-style language, or disagrees about the release version.

Each was a defect in v1.0.0 or in a sibling paper's release, and none shows in
a passing test suite.

Usage:  python scripts/check_paper.py
"""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper"
VERSION = "1.0.1"
PRIMARY = "cs.DC"
CROSS = ["cs.SE", "cs.LO"]
STALE = re.compile(r"PLACEHOLDER|forthcoming|in preparation|under review|"
                   r"to be minted|once minted|zenodo\.X+|\bTODO\b|\bTBD\b", re.I)


def _arxiv_module():
    spec = importlib.util.spec_from_file_location("make_arxiv", ROOT / "scripts" / "make_arxiv.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def pdf_pages(pdf: Path) -> int:
    out = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout
    return int(next(l.split()[-1] for l in out.splitlines() if l.startswith("Pages")))


def expanded_source() -> str:
    tex = (PAPER / "railsem.tex").read_text()
    return re.sub(r"\\input\{([^}]+)\}",
                  lambda m: (PAPER / f"{m.group(1)}.tex").read_text(), tex)


def metadata() -> dict[str, str]:
    text = (PAPER / "arxiv_metadata.txt").read_text()
    fields, key = {}, None
    for line in text.splitlines():
        if line.isupper() and line.strip():
            key = line.strip()
            fields[key] = ""
        elif key:
            fields[key] = (fields[key] + " " + line.strip()).strip()
    return fields


def main() -> int:
    mk = _arxiv_module()
    problems: list[str] = []

    log_path = PAPER / "railsem.log"
    if not log_path.exists():
        print("paper/railsem.log missing: build the paper first")
        return 1
    main_counts = mk.count(log_path.read_text(errors="replace"))
    problems += [f"main build: {f}" for f in mk.failing(main_counts)]

    rep_path = PAPER / "arxiv_build_report.json"
    if not rep_path.exists():
        problems.append("no arXiv build report: run scripts/make_arxiv.py")
        report = {}
    else:
        report = json.loads(rep_path.read_text())
        problems += [f"arXiv build: {f}" for f in report["failures"]]

    pdf = PAPER / "railsem.pdf"
    pages = pdf_pages(pdf)
    if report and report["pages"] != pages:
        problems.append(f"arXiv build has {report['pages']} pages, main PDF {pages}")
    src = expanded_source()
    figures = len(re.findall(r"\\begin\{figure\*?\}", src))
    tables = len(re.findall(r"\\begin\{table\*?\}", src))

    md = metadata()
    m = re.search(r"(\d+) pages, (\d+) figures, (\d+) tables", md.get("COMMENTS", ""))
    if not m:
        problems.append("COMMENTS states no 'N pages, N figures, N tables'")
    else:
        stated = tuple(int(x) for x in m.groups())
        if stated != (pages, figures, tables):
            problems.append(f"COMMENTS says {stated} pages/figures/tables; "
                            f"the PDF and source give {(pages, figures, tables)}")
    if md.get("PRIMARY CLASS") != PRIMARY:
        problems.append(f"primary class {md.get('PRIMARY CLASS')!r} != {PRIMARY}")
    if [c.strip() for c in md.get("CROSS-LIST", "").split(",")] != CROSS:
        problems.append(f"cross-lists {md.get('CROSS-LIST')!r} != {CROSS}")
    for blank in ("EXTERNAL DOI", "REPORT NUMBER", "JOURNAL REFERENCE"):
        if md.get(blank, "(blank)") not in ("(blank)", ""):
            problems.append(f"{blank} must be blank; it says {md[blank]!r}")
    if f"v{VERSION}" not in md.get("COMMENTS", ""):
        problems.append(f"COMMENTS does not name release v{VERSION}")

    abstract = (PAPER / "arxiv_abstract.txt").read_text().strip()
    if abstract != mk._abstract("railsem"):
        problems.append("arxiv_abstract.txt is stale: regenerate with scripts/make_arxiv.py")
    if not abstract.isascii():
        problems.append("abstract is not ASCII")
    if len(abstract) > 1920:
        problems.append(f"abstract is {len(abstract)} characters, over 1920")

    for rel in ("paper/railsem.tex", "paper/arxiv_metadata.txt", "README.md",
                "CITATION.cff"):
        for i, line in enumerate((ROOT / rel).read_text().splitlines(), 1):
            if STALE.search(line):
                problems.append(f"{rel}:{i}: stale or placeholder text: {line.strip()[:80]}")

    cff = (ROOT / "CITATION.cff").read_text()
    if not re.search(rf"^version:\s*\"?{re.escape(VERSION)}\"?\s*$", cff, re.M):
        problems.append(f"CITATION.cff version is not {VERSION}")
    if f"v{VERSION}" not in (PAPER / "railsem.tex").read_text():
        problems.append(f"the paper's artifact statement does not name v{VERSION}")
    if f"v{VERSION}" not in (ROOT / "README.md").read_text():
        problems.append(f"README does not name v{VERSION}")

    print(f"paper: {pages} pages, {figures} figures, {tables} tables; "
          f"abstract {len(abstract)} chars, {'ASCII' if abstract.isascii() else 'not ASCII'}")
    print("main log: " + ", ".join(f"{v} {k}" for k, v in main_counts.items()))
    if report:
        print("arXiv log: " + ", ".join(f"{v} {k}" for k, v in report["log_counts"].items()))
        print(f"arXiv archive: {len(report['members'])} members")
    for p in problems:
        print(f"  FAIL {p}")
    if problems:
        return 1
    print("paper, package and metadata consistent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
