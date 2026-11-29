"""E1 -- does the interface everyone writes abstract the rails it claims to?

Twelve machines against one interface, of three kinds:

* six rail archetypes, ours and described as such;
* five card configurations derived from published Stripe and Adyen
  documentation, via HoldSpec's provider profiles;
* one synthetic configuration, HoldSpec's ``incremental_auth``, which no
  provider documents and which exists to exercise incremental authorisation.

Results are reported per kind as well as overall, because they are evidence of
different things. Version 1.0.0 counted the synthetic configuration as
documented; it is one of the two machines that refine, so the claim that a
documented configuration refines was false. None of the five does.

Three failure kinds are counted separately because they have different fixes. A
safety failure means the rail does something on its own the interface cannot
name, and the fix is a wider interface. An availability failure means the
interface offers what the rail cannot do, and the fix is a narrower one. A
timing failure means the shapes line up and the clocks do not, and there is no
structural fix at all.
"""

from __future__ import annotations

from _common import write

from railsem import provenance as prov
from railsem.documented import (ARCHETYPE, DOCUMENTED, KINDS, SYNTHETIC,
                                disagreements, documented_machines,
                                holdspec_rails, synthetic_machines, validate)
from railsem.rails import ABSTRACT, DEFAULT_RENAMING, RAILS
from railsem.refine import AVAILABILITY, SAFETY, TIMING, check_all


def main() -> None:
    validate()
    by_kind = {
        ARCHETYPE: check_all(ABSTRACT, RAILS, DEFAULT_RENAMING),
        DOCUMENTED: check_all(ABSTRACT, documented_machines()),
        SYNTHETIC: check_all(ABSTRACT, synthetic_machines()),
    }
    all_results = {n: r for results in by_kind.values() for n, r in results.items()}

    per_machine = {}
    for kind, results in by_kind.items():
        for name, r in results.items():
            d = r.as_dict()
            per_machine[name] = {"kind": kind, "refines": r.refines,
                                 "by_kind": d["by_kind"],
                                 "n_violations": d["n_violations"],
                                 "pairs_explored": r.pairs_explored,
                                 "violations": d["violations"]}

    def names(pred, results=all_results):
        return sorted(n for n, r in results.items() if pred(r))

    refines = lambda r: r.refines  # noqa: E731
    fails = lambda r: not r.refines  # noqa: E731
    totals = lambda results: {  # noqa: E731
        k: sum(len(r.by_kind(k)) for r in results.values())
        for k in (SAFETY, AVAILABILITY, TIMING)}

    rails = holdspec_rails()
    write("e1_refinement.json", {
        "config": {"interface": ABSTRACT.stats(),
                   "machines_by_kind": {k: sorted(by_kind[k]) for k in KINDS}},
        "documented_provenance": {n: d.as_dict() for n, d in rails.items()
                                  if d.kind == DOCUMENTED},
        "synthetic_profiles": {n: d.as_dict() for n, d in rails.items()
                               if d.kind == SYNTHETIC},
        "provenance_summary": {n: prov.summary(n) for n in sorted(rails)
                               if rails[n].kind == DOCUMENTED},
        "documented_disagreements": disagreements(),
        "per_machine": per_machine,
        "headline": {
            "machines": len(all_results),
            "count_by_kind": {k: len(by_kind[k]) for k in KINDS},
            "refining": names(refines),
            "n_refining": len(names(refines)),
            "refining_by_kind": {k: names(refines, by_kind[k]) for k in KINDS},
            "failing": names(fails),
            "n_failing": len(names(fails)),
            "failing_by_kind": {k: names(fails, by_kind[k]) for k in KINDS},
            "failing_on_timing_alone": names(
                lambda r: bool(r.violations) and r.kinds == [TIMING]),
            "any_timing_failure": names(lambda r: bool(r.by_kind(TIMING))),
            "totals": totals(all_results),
            "totals_by_kind": {k: totals(by_kind[k]) for k in KINDS},
        },
    })


if __name__ == "__main__":
    main()
