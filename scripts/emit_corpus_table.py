"""Emit the archetype corpus as LaTeX, so the paper's table is the code.

The limitations section says the six archetypes are ours rather than
documented. A reader can only take issue with a specific interval if they can
see it, and retyping twelve machines into a table is how a paper acquires a
number that no longer matches its artifact. So generate it.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from railsem.rails import ABSTRACT, RAILS  # noqa: E402

ESC = str.maketrans({"_": r"\_"})


def tt(x: str) -> str:
    return r"\texttt{" + x.translate(ESC) + "}"


def main() -> None:
    machines = {"abstract (the interface)": ABSTRACT, **RAILS}
    lines = []
    for name, m in machines.items():
        lines.append(r"\midrule")
        lines.append(r"\multicolumn{4}{@{}l@{}}{\textbf{%s}}\\"
                     % name.translate(ESC))
        for t in sorted(m.transitions, key=lambda t: (t.source, t.op)):
            lines.append(" & ".join([
                tt(t.source), tt(t.op), tt(t.target),
                f"{t.when} {'' if t.client_initiated else r'$\circ$'}",
            ]) + r"\\")
    # The whole float, not just the rows: an \input landing mid-tabular puts
    # \midrule where TeX expects a cell and the error it gives is unhelpful.
    out = "\n".join([
        r"\begin{table}[t]",
        r"\caption{Every transition of the interface and the six rail archetypes.",
        r"Windows are closed intervals of whole days; $\circ$ marks a spontaneous",
        r"transition. Generated from the machines the checker runs.}",
        r"\label{tab:corpus}",
        r"\centering",
        r"\scriptsize",
        r"\begin{tabular}{@{}llll@{}}",
        r"\toprule",
        r"from & operation & to & window \\",
        *lines,
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table}",
    ]) + "\n"
    (ROOT / "paper" / "corpus_table.tex").write_text(out)
    print(f"wrote paper/corpus_table.tex ({len(lines)} lines, "
          f"{sum(len(m.transitions) for m in machines.values())} transitions)")


if __name__ == "__main__":
    main()
