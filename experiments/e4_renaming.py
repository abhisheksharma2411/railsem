"""E4 -- does mapping a rail's event to the interface's nearest word fix
anything?

Two rails here emit something the interface cannot name: an ACH return and a
SEPA direct-debit reversal. Both look like a dispute -- money went back -- and
the obvious adapter move is to present them as one. That makes the refinement
check pass.

It should not be comforting. A return is initiated by the receiving bank inside
sixty days; a reversal is the payer's statutory right for eight weeks; a
dispute is the cardholder's, adjudicated by a scheme, for four months. A client
handling all three with one code path is handling three different rights with
three different windows and three different counterparties.

What this measures is the gap the rename papers over: whether the renamed
event's timing even fits inside the window the interface advertises, and how
much of the interface's window is unused. An event that fits comfortably is the
worst case -- nothing fires, and the semantic difference is invisible.
"""

from __future__ import annotations

from _common import write

from railsem.rails import ABSTRACT, DEFAULT_RENAMING, RAILS
from railsem.refine import SAFETY, TIMING, check

RENAMED = {"ach": ("return", "dispute"), "sepa": ("reversal", "dispute")}


def window(machine, op):
    for t in machine.transitions:
        if t.op == op:
            return t.when
    return None


def main() -> None:
    rows = []
    for rail, (native, mapped) in RENAMED.items():
        machine = RAILS[rail]
        raw = check(ABSTRACT, machine, renaming={})
        renamed = check(ABSTRACT, machine, renaming={native: mapped})
        native_window = window(machine, native)
        abstract_window = window(ABSTRACT, mapped)
        rows.append({
            "rail": rail,
            "native_event": native,
            "presented_as": mapped,
            "safety_violations_raw": len(raw.by_kind(SAFETY)),
            "safety_violations_renamed": len(renamed.by_kind(SAFETY)),
            "timing_violations_renamed": len(renamed.by_kind(TIMING)),
            "native_window": str(native_window),
            "interface_window": str(abstract_window),
            "fits_inside": abstract_window.contains(native_window),
            "unused_window_days": abstract_window.hi - native_window.hi,
        })

    write("e4_renaming.json", {
        "config": {"renamings": DEFAULT_RENAMING},
        "rows": rows,
        "headline": {
            "renamings_examined": len(rows),
            "safety_violations_before": sum(r["safety_violations_raw"] for r in rows),
            "safety_violations_after": sum(r["safety_violations_renamed"] for r in rows),
            "all_fit_inside_the_advertised_window": all(r["fits_inside"] for r in rows),
            "renames_that_fire_nothing": sorted(
                r["rail"] for r in rows
                if r["safety_violations_renamed"] == 0 and r["timing_violations_renamed"] == 0),
            "note": "a rename that fires nothing is the dangerous case: the check "
                    "is satisfied and the semantics still differ",
        },
    })


if __name__ == "__main__":
    main()
