"""E1 -- does the interface everyone writes abstract the rails it claims to?

Twelve machines against one interface. Six are archetypes of rail classes, ours
and described as such. Six are card configurations derived from HoldSpec's
documented provider profiles, each capability carrying the documentation URL it
was read from -- those are the ones that carry evidential weight, because
nothing about them is our reconstruction.

Three failure kinds are counted separately because they have different fixes. A
safety failure means the rail does something on its own the interface cannot
name, and the fix is a wider interface. An availability failure means the
interface offers what the rail cannot do, and the fix is a narrower one. A
timing failure means the shapes line up and the clocks do not, and there is no
structural fix at all.
"""

from __future__ import annotations

from _common import write

from railsem.documented import documented_machines, documented_rails, disagreements
from railsem.rails import ABSTRACT, DEFAULT_RENAMING, RAILS
from railsem.refine import AVAILABILITY, SAFETY, TIMING, check_all


def main() -> None:
    archetypes = check_all(ABSTRACT, RAILS, DEFAULT_RENAMING)
    documented = check_all(ABSTRACT, documented_machines())

    def summarise(results, group):
        out = {}
        for name, r in results.items():
            d = r.as_dict()
            out[name] = {"group": group, "refines": r.refines,
                         "by_kind": d["by_kind"], "n_violations": d["n_violations"],
                         "pairs_explored": r.pairs_explored,
                         "violations": d["violations"]}
        return out

    per_machine = {**summarise(archetypes, "archetype"),
                   **summarise(documented, "documented")}
    all_results = {**archetypes, **documented}

    refining = [n for n, r in all_results.items() if r.refines]
    only_timing = [n for n, r in all_results.items()
                   if r.violations and r.kinds == [TIMING]]
    with_timing = [n for n, r in all_results.items() if r.by_kind(TIMING)]

    write("e1_refinement.json", {
        "config": {"interface": ABSTRACT.stats(),
                   "archetypes": sorted(RAILS), "documented": sorted(documented)},
        "documented_provenance": {n: d.as_dict() for n, d in documented_rails().items()},
        "documented_disagreements": disagreements(),
        "per_machine": per_machine,
        "headline": {
            "machines": len(all_results),
            "refining": sorted(refining),
            "n_refining": len(refining),
            "archetypes_refining": sum(1 for n, r in archetypes.items() if r.refines),
            "archetypes": len(archetypes),
            "documented_refining": sum(1 for n, r in documented.items() if r.refines),
            "documented": len(documented),
            "failing_on_timing_alone": sorted(only_timing),
            "any_timing_failure": sorted(with_timing),
            "totals": {
                kind: sum(len(r.by_kind(kind)) for r in all_results.values())
                for kind in (SAFETY, AVAILABILITY, TIMING)
            },
        },
    })


if __name__ == "__main__":
    main()
