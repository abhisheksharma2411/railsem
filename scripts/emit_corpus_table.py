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


#: The machines in each half of the float. Two panels of about thirty rows
#: each: as one single-column table the corpus was 67pt taller than a column.
PANELS = (("abstract (the interface)", "card", "ach"),
          ("sepa", "instant", "wallet", "bnpl"))


def panel(machines: dict, names: tuple[str, ...]) -> list[str]:
    lines = [r"\begin{tabular}[t]{@{}llll@{}}", r"\toprule",
             r"from & operation & to & window \\"]
    for name in names:
        m = machines[name]
        lines.append(r"\midrule")
        lines.append(r"\multicolumn{4}{@{}l@{}}{\textbf{%s}}\\" % name.translate(ESC))
        for t in sorted(m.transitions, key=lambda t: (t.source, t.op)):
            lines.append(" & ".join([
                tt(t.source), tt(t.op), tt(t.target),
                f"{t.when} {'' if t.client_initiated else r'$\circ$'}",
            ]) + r"\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return lines


def render() -> tuple[str, int]:
    machines = {"abstract (the interface)": ABSTRACT, **RAILS}
    shown = [n for names in PANELS for n in names]
    if sorted(shown) != sorted(machines):
        raise SystemExit(f"corpus table panels {shown} != machines {sorted(machines)}")
    # The whole float, not just the rows: an \input landing mid-tabular puts
    # \midrule where TeX expects a cell and the error it gives is unhelpful.
    out = "\n".join([
        r"\begin{table*}[t]",
        r"\caption{Every transition of the interface and the six rail archetypes.",
        r"Windows are closed intervals of whole days; $\circ$ marks a spontaneous",
        r"transition. Generated from the machines the checker runs.}",
        r"\label{tab:corpus}",
        r"\centering",
        r"\scriptsize",
        *panel(machines, PANELS[0]),
        r"\hfill",
        *panel(machines, PANELS[1]),
        r"\end{table*}",
    ]) + "\n"
    return out, sum(len(m.transitions) for m in machines.values())


def main(argv: list[str]) -> int:
    out, n = render()
    path = ROOT / "paper" / "corpus_table.tex"
    if "--check" in argv:
        if not path.exists() or path.read_text() != out:
            print("stale paper/corpus_table.tex; run scripts/emit_corpus_table.py")
            return 1
        print(f"corpus table current ({n} transitions)")
        return 0
    path.write_text(out)
    print(f"wrote paper/corpus_table.tex ({n} transitions)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
