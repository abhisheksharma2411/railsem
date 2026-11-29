"""Re-fetch the provider pages and confirm every stored quotation still appears.

Network-dependent, so not part of ``make verify``; run with ``make check-docs``.
Provider documentation changes without notice: two Stripe multicapture
sentences HoldSpec cited had been removed from the live page by the time
RailSem re-read it. A quotation that no longer appears means the provenance
record describes a page that no longer exists, and the record (and possibly the
value) must be revisited.

A prose quotation must appear verbatim after whitespace and typographic quotes
are normalised. A table quotation is whole rows, one per line, cells joined by
`` | ``; each row's non-empty cells must appear in order and adjacent on the
page, and so must the stored column-header row.

Usage:  python scripts/check_doc_quotes.py [--save DIR]
        --save DIR writes each fetched page's text there for inspection.
"""

from __future__ import annotations

import re
import sys
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from railsem import provenance as prov  # noqa: E402

#: Generic client name; no personal details go to the providers.
USER_AGENT = "Mozilla/5.0 (compatible; railsem-doc-check/1.0)"
SKIP = {"script", "style", "noscript", "svg", "head"}
BLOCK = {"p", "li", "td", "th", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "div",
         "section", "br", "dt", "dd", "caption", "table", "pre", "blockquote"}


class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.skip, self.out = 0, []

    def handle_starttag(self, tag, attrs):
        self.skip += tag in SKIP
        if tag in BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in SKIP and self.skip:
            self.skip -= 1
        if tag in BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def normalise(text: str) -> str:
    text = (text.replace("’", "'").replace("‘", "'")
            .replace("“", '"').replace("”", '"')
            .replace(" ", " ").replace("–", "-").replace("—", "-"))
    return re.sub(r"\s+", " ", text).strip()


def page_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read().decode("utf-8", errors="replace")
    parser = _Text()
    parser.feed(raw)
    return normalise("".join(parser.out))


def row_found(row: str, text: str) -> bool:
    """Non-empty cells, in order, separated only by whitespace on the page."""
    cells = [normalise(c) for c in row.split("|") if normalise(c)]
    return normalise(" ".join(cells)) in text


def found(quote: str, form: str, text: str, header: str = "") -> bool:
    if form != "table":
        return normalise(quote) in text
    rows = quote.split("\n") + ([header] if header else [])
    return all(row_found(r, text) for r in rows)


def main(argv: list[str]) -> int:
    save = Path(argv[argv.index("--save") + 1]) if "--save" in argv else None
    sources = {}
    for f in prov.FACTS:
        for s in f.sources:
            sources.setdefault((s.url, s.quote, s.form, s.header), []).append(
                f"{f.profile}.{f.parameter}")
    pages, missing, errors = {}, [], []
    for url in sorted({k[0] for k in sources}):
        try:
            pages[url] = page_text(url)
        except Exception as exc:  # network failure is reported, not a pass
            errors.append(f"{url}: {exc}")
        if save and url in pages:
            save.mkdir(parents=True, exist_ok=True)
            (save / (re.sub(r"\W+", "_", url) + ".txt")).write_text(pages[url])
    for (url, quote, form, header), used_by in sorted(sources.items()):
        if url in pages and not found(quote, form, pages[url], header):
            missing.append(f"{url}\n    {quote[:110]}\n    used by {', '.join(used_by)}")
    print(f"{len(sources)} quotations on {len(pages)} of "
          f"{len({k[0] for k in sources})} pages fetched")
    for e in errors:
        print(f"  FETCH FAILED {e}")
    for m in missing:
        print(f"  NOT FOUND {m}")
    if errors or missing:
        return 1
    print("every stored quotation still appears on its page")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
