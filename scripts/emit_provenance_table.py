"""Emit which parameter of each documented profile is read and which is assumed.

The six documented configurations are not documented in every field. A profile
states a capture bound and an authorisation validity; it says nothing about
settlement, refund or dispute windows, and those are taken from the card
archetype. A reader auditing a timing result needs to know which of the two a
given number is, and burying that in prose makes it unauditable.

Generated from the provenance each profile already carries, so the table cannot
drift from what the checker actually ran.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

#: Every parameter the refinement check reads, paired with the source keys a
#: profile may cite for it. A profile documents capture behaviour and
#: authorisation validity under several names; the three windows it never
#: documents at all.
FIELDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("capture bound", ("capture_bound", "max_captures", "over_capture",
                       "over_capture_limit", "remainder")),
    ("validity", ("validity", "expiry")),
    ("settlement window", ()),
    ("refund window", ()),
    ("dispute window", ()),
)

ESC = str.maketrans({"_": r"\_", "&": r"\&", "%": r"\%"})


def main() -> None:
    d = json.loads((ROOT / "results" / "e1_refinement.json").read_text())
    prov = d["documented_provenance"]

    rows = []
    for name in sorted(prov):
        p = prov[name]
        assumed = {a.lower() for a in p.get("assumed", [])}
        sources = p.get("sources", {})
        cells = []
        for field, keys in FIELDS:
            documented_here = any(k in sources for k in keys)
            if documented_here and field not in assumed:
                cells.append(r"\textbf{D}")
            else:
                cells.append("A")
        rows.append(" & ".join([r"\texttt{" + name.translate(ESC) + "}"] + cells) + r"\\")

    documented = sum(r.count(r"\textbf{D}") for r in rows)
    total = len(rows) * len(FIELDS)

    out = "\n".join([
        r"\begin{table}[t]",
        r"\caption{Every timing parameter of the six documented configurations,"
        r" marked \textbf{D} where it was read from provider documentation and"
        r" A where it is assumed from the card archetype. "
        + f"{documented} of {total} are documented. "
        r"A timing result that turns on an A rests on our value, not a"
        r" provider's; the ten-versus-seven authorisation failure turns on a"
        r" \textbf{D}.}",
        r"\label{tab:provenance}",
        r"\centering",
        r"\scriptsize",
        r"\begin{tabular}{@{}l" + "c" * len(FIELDS) + r"@{}}",
        r"\toprule",
        "profile & " + " & ".join(f.replace(" window", "")
                                   for f, _ in FIELDS) + r"\\",
        r"\midrule",
        *rows,
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table}",
    ]) + "\n"
    (ROOT / "paper" / "provenance_table.tex").write_text(out)
    print(f"wrote paper/provenance_table.tex ({documented}/{total} documented)")


if __name__ == "__main__":
    main()
