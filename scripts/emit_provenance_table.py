"""Emit the provenance tables from the records the experiments ran with.

Two tables, both generated from ``documented_provenance`` in
``results/e1_refinement.json``, which E1 copies from
:mod:`railsem.provenance`:

``paper/provenance_table.tex``
    One row per documented configuration, one column per parameter the
    machine reads, each cell marked documented or assumed.

``paper/sources_table.tex``
    One row per structural or validity parameter of each documented
    configuration: value, status, the transaction context it holds in, and the
    page it was read from. The verbatim quotations and retrieval dates are in
    the results file; a table cell is too small to hold them honestly.

v1.0.0 of this script decided documented-versus-assumed by whether a profile's
provenance happened to use a key with a matching name, and it listed the
synthetic profile among the "six documented configurations". Both tables now
come from explicit per-parameter records, over the five documented
configurations only, and the script refuses any other set.

Usage:  python scripts/emit_provenance_table.py [--check]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from railsem import provenance as prov  # noqa: E402

#: Columns of the summary table: the parameters a machine reads, in the order
#: the lifecycle uses them. The three instantaneous windows are counted in the
#: caption and not given columns.
COLUMNS = (("max_captures", "captures"), ("void_after_partial", "cancel after partial"),
           ("validity_days", "validity"), ("capture_window", "capture"),
           ("settlement_window", "settle"), ("refund_window", "refund"),
           ("dispute_window", "dispute"))

#: Provider pages, by URL, and the bibliography key each is cited under.
CITE = {prov.STRIPE_HOLD: "stripe-hold", prov.STRIPE_MULTI: "stripe-multicapture",
        prov.STRIPE_OVER: "stripe-overcapture", prov.ADYEN_CAPTURE: "adyen-capture",
        prov.ADYEN_ADJUST: "adyen-adjust", prov.ADYEN_CANCEL: "adyen-cancel"}

PARAM = {"max_captures": "captures", "void_after_partial": "cancel after partial",
         "validity_days": "validity (days)"}

ESC = str.maketrans({"_": r"\_", "&": r"\&", "%": r"\%", "#": r"\#",
                     "$": r"\$", "~": r"\textasciitilde{}", "’": "'",
                     "‘": "`", "“": "``", "”": "''", "–": "--", "—": "---"})


def tt(name: str) -> str:
    return r"\texttt{" + name.translate(ESC) + "}"


def first_sentence(text: str) -> str:
    head = text.split(". ")[0].rstrip(".")
    return head + "."


def shown(param: str, value) -> str:
    if param == "max_captures":
        return "no limit" if value == -1 else str(value)
    if param == "void_after_partial":
        return "yes" if value else "no"
    if param == "validity_days":
        return f"{float(value):g}"
    return str(value)


def load() -> dict:
    d = json.loads((ROOT / "results" / "e1_refinement.json").read_text())
    dp = d["documented_provenance"]
    kinds = {n: m["kind"] for n, m in d["per_machine"].items()}
    documented = sorted(n for n, k in kinds.items() if k == "documented")
    if sorted(dp) != documented or len(documented) != 5:
        raise SystemExit(f"provenance tables need exactly the five documented "
                         f"configurations; results give {sorted(dp)}")
    for n, p in dp.items():
        if p["provider"] not in ("Stripe", "Adyen") or not p["facts"]:
            raise SystemExit(f"{n}: provider {p['provider']!r}, "
                             f"{len(p['facts'])} provenance records")
    return dp


def summary_table(dp: dict) -> tuple[str, int, int]:
    rows, n_doc, n_all = [], 0, 0
    for name in sorted(dp):
        facts = {f["parameter"]: f for f in dp[name]["facts"]}
        cells = [r"\textbf{D}" if facts[param]["status"] == prov.DOCUMENTED else "A"
                 for param, _ in COLUMNS]
        for f in facts.values():
            if f["parameter"] in prov.MACHINE_PARAMETERS:
                n_all += 1
                n_doc += f["status"] == prov.DOCUMENTED
        rows.append(" & ".join([tt(name)] + cells) + r"\\")
    head = " & ".join(r"\rotatebox{90}{" + label + "}" for _, label in COLUMNS)
    text = "\n".join([
        r"\begin{table}[t]",
        r"\caption{Which parameters of the five documented configurations a"
        r" provider's page states (\textbf{D}) and which are assumed (A)."
        f" Of the {n_all} parameters the machines read, {n_doc} are documented;"
        r" the instantaneous authorise, fail and void windows, not shown, are"
        r" assumed for every configuration. The four windows on the right come"
        r" from the card archetype. Table~\ref{tab:sources} gives the"
        r" documented values, their context and their source.}",
        r"\label{tab:provenance}",
        r"\centering",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{3pt}",
        r"\begin{tabular}{@{}l" + "c" * len(COLUMNS) + r"@{}}",
        r"\toprule",
        "configuration & " + head + r"\\",
        r"\midrule",
        *rows,
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table}",
    ]) + "\n"
    return text, n_doc, n_all


def sources_table(dp: dict) -> str:
    rows = []
    for name in sorted(dp):
        facts = {f["parameter"]: f for f in dp[name]["facts"]}
        first = True
        for param in ("max_captures", "void_after_partial", "validity_days"):
            f = facts[param]
            keys = sorted({CITE[s["url"]] for s in f["sources"]})
            # An assumed value inferred from another page of the same provider
            # names that page in its note; cite it, so the inference is checkable.
            if not keys and "place-a-hold page" in f["note"]:
                keys = ["stripe-hold"]
            status = r"\textbf{D}" if f["status"] == prov.DOCUMENTED else "A"
            where = (r"\cite{" + ",".join(keys) + "}") if keys else "--"
            if f["status"] == prov.DOCUMENTED:
                text = first_sentence(f["context"]).translate(ESC)
            else:
                text = f["note"].strip().translate(ESC)
            rows.append(" & ".join([
                tt(name) if first else "", PARAM[param],
                shown(param, f["value"]), status, text, where]) + r"\\")
            first = False
        rows.append(r"\addlinespace")
    rows.pop()
    return "\n".join([
        r"\begin{table*}[t]",
        r"\caption{The structural and validity parameters of the five documented"
        r" configurations, each with the transaction context it holds in and the"
        r" provider page it was read from (retrieved " + prov.RETRIEVED + r")."
        r" \textbf{D}: stated by the provider; A: assumed, with the reason. The"
        r" verbatim quotation behind every \textbf{D} is recorded in the"
        r" artifact. A value scoped to one scheme or initiation type is not a"
        r" claim about others.}",
        r"\label{tab:sources}",
        r"\centering",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{4pt}",
        r"\begin{tabular}{@{}llcc>{\raggedright\arraybackslash}p{0.43\textwidth}l@{}}",
        r"\toprule",
        r"configuration & parameter & value & & context, or why assumed & source\\",
        r"\midrule",
        *rows,
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table*}",
    ]) + "\n"


def main(argv: list[str]) -> int:
    dp = load()
    summary, n_doc, n_all = summary_table(dp)
    outputs = {ROOT / "paper" / "provenance_table.tex": summary,
               ROOT / "paper" / "sources_table.tex": sources_table(dp)}
    if "--check" in argv:
        stale = [p.name for p, text in outputs.items()
                 if not p.exists() or p.read_text() != text]
        if stale:
            print(f"stale generated tables: {stale}; run scripts/emit_provenance_table.py")
            return 1
        print(f"provenance tables current ({n_doc}/{n_all} documented)")
        return 0
    for p, text in outputs.items():
        p.write_text(text)
    print(f"wrote paper/provenance_table.tex ({n_doc}/{n_all} documented) "
          f"and paper/sources_table.tex")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
