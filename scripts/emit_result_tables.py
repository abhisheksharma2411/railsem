"""Emit the paper's results tables from results/, so none is typed by hand.

v1.0.0 typed four tables into the paper. One listed the synthetic
``incremental_auth`` profile as a documented configuration, and nothing could
notice, because nothing compared the table with the data. These are now
generated, and ``--check`` fails when a committed table differs from what the
results give.

Tables written to paper/:

``per_machine_table.tex`` every machine's verdict, grouped by kind
``synth_table.tex``       the operations that survive synthesis over each set
``renaming_table.tex``    the two renamings and the window they leave unused

Usage:  python scripts/emit_result_tables.py [--check]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
PAPER = ROOT / "paper"
KINDS = ("archetype", "documented", "synthetic")
KIND_LABEL = {"archetype": "rail archetypes", "documented":
              "documented provider configurations", "synthetic":
              "synthetic configuration"}
ESC = str.maketrans({"_": r"\_"})


def load(name: str) -> dict:
    return json.loads((RESULTS / name).read_text())


def tt(x: str) -> str:
    return r"\texttt{" + x.translate(ESC) + "}"


def words(n: int) -> str:
    return ("zero one two three four five six seven eight nine ten eleven "
            "twelve").split()[n]


def per_machine(e1: dict) -> str:
    pm = e1["per_machine"]
    rows = []
    for k in KINDS:
        names = sorted(n for n, m in pm.items() if m["kind"] == k)
        rows.append(r"\midrule")
        rows.append(r"\multicolumn{4}{@{}l@{}}{\emph{" + KIND_LABEL[k]
                    + f" ({len(names)})" + r"}}\\")
        for n in names:
            m = pm[n]
            rows.append(" & ".join([
                tt(n), str(m["by_kind"]["availability"]), str(m["by_kind"]["timing"]),
                r"\checkmark" if m["refines"] else ""]) + r"\\")
    h = e1["headline"]
    return "\n".join([
        r"\begin{table}[t]",
        r"\caption{Every machine against the card-shaped interface: availability"
        r" and timing violations, and whether it refines. "
        + f"{words(h['n_refining']).capitalize()} of {words(h['machines'])} refine. "
        r"No machine has a safety violation, for the reason given in"
        r" Section~\ref{sec:fail}.}",
        r"\label{tab:per-machine}",
        r"\centering",
        r"\footnotesize",
        r"\begin{tabular}{@{}lrrc@{}}",
        r"\toprule",
        r"machine & avail. & timing & refines\\",
        *rows,
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table}",
    ]) + "\n"


def synth(e2: dict) -> str:
    h = e2["headline"]
    cfg = e2["config"]
    ops = lambda xs: ", ".join(xs).replace("_", r"\_")  # noqa: E731
    rows = [
        ("the interface as written", h["interface_operations"]),
        (f"the {words(len(cfg['documented']))} documented configurations",
         e2["over_documented"]["client_ops_offered"]),
        (f"the {words(len(cfg['rails']))} rail archetypes",
         e2["over_archetypes"]["client_ops_offered"]),
        (f"all {words(len(cfg['everything']))} machines",
         e2["over_everything"]["client_ops_offered"]),
    ]
    verified = all(e2[k]["verified"] for k in
                   ("over_archetypes", "over_documented", "over_everything",
                    "over_holdspec_derived"))
    if not verified:
        raise SystemExit("a synthesis did not verify; the table would misstate it")
    return "\n".join([
        r"\begin{table}[t]",
        r"\caption{Client operations the largest interface admitted by the model"
        r" still offers over each set. Every synthesis was verified: each"
        r" machine in the set refines its result.}",
        r"\label{tab:synth}",
        r"\centering",
        r"\footnotesize",
        r"\begin{tabular}{@{}l>{\raggedright\arraybackslash}p{0.48\columnwidth}@{}}",
        r"\toprule",
        r"over & operations that survive\\",
        r"\midrule",
        *[f"{a} & {ops(b)}" + r"\\" for a, b in rows],
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table}",
    ]) + "\n"


def renaming(e4: dict) -> str:
    rows = [" & ".join([r["rail"].upper(), r["native_event"], r["native_window"],
                        r["interface_window"], f"{r['unused_window_days']}d"]) + r"\\"
            for r in e4["rows"]]
    return "\n".join([
        r"\begin{table}[t]",
        r"\caption{Two rails emit an event the interface cannot name. Presenting"
        r" it as a dispute removes the safety violation and leaves part of the"
        r" dispute window that the event never uses.}",
        r"\label{tab:renaming}",
        r"\centering",
        r"\footnotesize",
        r"\begin{tabular}{@{}llrrr@{}}",
        r"\toprule",
        r"rail & native event & window & as dispute & unused\\",
        r"\midrule",
        *rows,
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table}",
    ]) + "\n"


def render() -> dict[Path, str]:
    e1, e2, e4 = load("e1_refinement.json"), load("e2_synthesis.json"), load("e4_renaming.json")
    return {PAPER / "per_machine_table.tex": per_machine(e1),
            PAPER / "synth_table.tex": synth(e2),
            PAPER / "renaming_table.tex": renaming(e4)}


def main(argv: list[str]) -> int:
    out = render()
    if "--check" in argv:
        stale = [p.name for p, t in out.items() if not p.exists() or p.read_text() != t]
        if stale:
            print(f"stale generated tables: {stale}; run scripts/emit_result_tables.py")
            return 1
        print(f"{len(out)} results tables current")
        return 0
    for p, t in out.items():
        p.write_text(t)
    print("wrote " + ", ".join(f"paper/{p.name}" for p in out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
