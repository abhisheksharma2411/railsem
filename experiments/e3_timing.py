"""E3 -- what a structural-only checker misses.

Refinement checkers for state machines are not new and a team could write one
in an afternoon. What they would get is the structural half: which operations
exist where. This measures the other half by running every machine twice, once
with the clock and once without, and comparing.

The question is not whether timing violations exist -- they are in the profiles
by construction -- but whether any machine is *clean* structurally and wrong on
the clock. Those are the ones a structural checker certifies, and an interface
certified by a checker that cannot see the failure is worse than an
uncertified one.
"""

from __future__ import annotations

from _common import write

from railsem.documented import documented_machines
from railsem.rails import ABSTRACT, DEFAULT_RENAMING, RAILS
from railsem.refine import TIMING, check


def main() -> None:
    everything = {**RAILS, **documented_machines()}
    renamings = {**DEFAULT_RENAMING}

    rows = []
    for name, machine in sorted(everything.items()):
        ren = renamings.get(name)
        timed = check(ABSTRACT, machine, renaming=ren, check_timing=True)
        structural = check(ABSTRACT, machine, renaming=ren, check_timing=False)
        rows.append({
            "machine": name,
            "structural_violations": len(structural.violations),
            "structural_clean": structural.refines,
            "timed_violations": len(timed.violations),
            "timing_only": len(timed.by_kind(TIMING)),
            "certified_by_structural_but_wrong": structural.refines and not timed.refines,
            "timing_details": [v.detail for v in timed.by_kind(TIMING)],
        })

    hidden = [r for r in rows if r["certified_by_structural_but_wrong"]]
    write("e3_timing.json", {
        "config": {"machines": len(rows)},
        "rows": rows,
        "headline": {
            "machines": len(rows),
            "structurally_clean": sum(1 for r in rows if r["structural_clean"]),
            "clean_structurally_but_wrong_on_the_clock": sorted(
                r["machine"] for r in hidden),
            "n_hidden": len(hidden),
            "timing_violations_total": sum(r["timing_only"] for r in rows),
            "share_of_violations_that_are_timing": (
                sum(r["timing_only"] for r in rows)
                / max(1, sum(r["timed_violations"] for r in rows))
            ),
        },
    })


if __name__ == "__main__":
    main()
