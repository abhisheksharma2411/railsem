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

The one machine that answers yes is ``adyen_multiple_partial_captures``. Its
timing failure turns on a documented value: Visa's ten-day validity for
cardholder-initiated card-not-present transactions. Its clean *shape* turns on
an assumed one: HoldSpec models a cancel of the remainder after a partial
capture, which Adyen does not document -- its cancel page says a captured
payment can no longer be cancelled. So the machine is also run with that
transition removed, and both verdicts are reported. What the paper may claim
about a hidden timing failure depends on which one holds.
"""

from __future__ import annotations

from _common import write

from railsem.documented import (KINDS, corpus, counterfactual_machine,
                                machine_kinds, validate)
from railsem.rails import ABSTRACT, DEFAULT_RENAMING
from railsem.refine import AVAILABILITY, TIMING, check

#: The configuration whose structural verdict rests on an assumed parameter.
SENSITIVE = "adyen_multiple_partial_captures"


def main() -> None:
    validate()
    everything = corpus()
    kinds = machine_kinds()
    renamings = {**DEFAULT_RENAMING}

    rows = []
    for name, machine in sorted(everything.items()):
        ren = renamings.get(name)
        timed = check(ABSTRACT, machine, renaming=ren, check_timing=True)
        structural = check(ABSTRACT, machine, renaming=ren, check_timing=False)
        rows.append({
            "machine": name,
            "kind": kinds[name],
            "structural_violations": len(structural.violations),
            "structural_clean": structural.refines,
            "timed_violations": len(timed.violations),
            "timing_only": len(timed.by_kind(TIMING)),
            "certified_by_structural_but_wrong": structural.refines and not timed.refines,
            "timing_details": [v.detail for v in timed.by_kind(TIMING)],
        })

    hidden = [r for r in rows if r["certified_by_structural_but_wrong"]]

    def verdict(machine) -> dict:
        timed = check(ABSTRACT, machine, check_timing=True)
        structural = check(ABSTRACT, machine, check_timing=False)
        return {"structural_clean": structural.refines,
                "refines": timed.refines,
                "availability": len(timed.by_kind(AVAILABILITY)),
                "timing": len(timed.by_kind(TIMING)),
                "hidden_from_structural_check": structural.refines and not timed.refines,
                "availability_details": [v.detail for v in timed.by_kind(AVAILABILITY)]}

    as_modelled = verdict(everything[SENSITIVE])
    without_cancel = verdict(counterfactual_machine(SENSITIVE, void_after_partial=False))

    write("e3_timing.json", {
        "config": {"machines": len(rows),
                   "count_by_kind": {k: sum(1 for r in rows if r["kind"] == k)
                                     for k in KINDS}},
        "sensitivity": {
            "machine": SENSITIVE,
            "parameter": "void_after_partial",
            "status": "assumed",
            "as_modelled": {"void_after_partial": True, **as_modelled},
            "without_cancel_after_partial_capture": {"void_after_partial": False,
                                                     **without_cancel},
            "hidden_failure_depends_on_assumption": (
                as_modelled["hidden_from_structural_check"]
                != without_cancel["hidden_from_structural_check"]),
        },
        "rows": rows,
        "headline": {
            "machines": len(rows),
            "structurally_clean": sum(1 for r in rows if r["structural_clean"]),
            "clean_structurally_but_wrong_on_the_clock": sorted(
                r["machine"] for r in hidden),
            "structurally_clean_machines": sorted(
                r["machine"] for r in rows if r["structural_clean"]),
            "structurally_clean_by_kind": {
                k: sorted(r["machine"] for r in rows
                          if r["structural_clean"] and r["kind"] == k)
                for k in KINDS},
            "n_hidden_if_no_cancel_after_partial": (
                len(hidden) - (1 if as_modelled["hidden_from_structural_check"]
                               and not without_cancel["hidden_from_structural_check"]
                               else 0)),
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
