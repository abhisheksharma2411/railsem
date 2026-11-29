"""E2 -- what an honest interface over these rails can promise, and what each
rail costs.

E1 says the usual interface is wrong. This asks what a correct one looks like,
by cutting the proposed interface down until every rail refines it, and then
checking that it does.

The second half is the part a platform team would act on. Rails are added one
at a time and the surviving interface recorded after each, so the cost of
supporting a given rail is expressed in the promises it takes away rather than
in integration weeks. An order is arbitrary, so every order is run.

v1.0.0 ran the first 24 permutations in lexicographic order. All of them begin
with ACH then BNPL, so ACH was always the first rail to lack partial capture and
void, and "lost to ACH in every order" was an artefact of the sample. Every one
of the 720 orders is now run, and each lost operation is reported with the set
of rails that can take it away: an operation has a sole cause only if exactly
one rail lacks it.
"""

from __future__ import annotations

import itertools

from _common import write

from railsem.documented import (corpus, documented_machines,
                                holdspec_rails, validate)
from railsem.rails import ABSTRACT, DEFAULT_RENAMING, RAILS
from railsem.synthesis import synthesise



def client_ops(machine) -> set[str]:
    return {t.op for t in machine.transitions if t.client_initiated}


def main() -> None:
    validate()
    everything = corpus()
    documented = documented_machines()
    holdspec_derived = {n: d.machine for n, d in holdspec_rails().items()}

    over_archetypes = synthesise(ABSTRACT, RAILS, DEFAULT_RENAMING)
    # Over the five documented configurations only. v1.0.0 synthesised over all
    # six HoldSpec profiles, the synthetic one included, and reported the
    # result as "over the documented configurations".
    over_documented = synthesise(ABSTRACT, documented)
    # Recomputed, not assumed: whether adding the synthetic profile back moves
    # anything is a fact about the result, recorded rather than argued.
    over_holdspec_derived = synthesise(ABSTRACT, holdspec_derived)
    over_all = synthesise(ABSTRACT, everything, DEFAULT_RENAMING)

    # Onboarding: add rails one at a time and watch the promises go.
    names = sorted(RAILS)
    rng_orders = list(itertools.permutations(names))
    assert len(rng_orders) == 720, len(rng_orders)
    blame: dict[str, dict[str, int]] = {}
    curves = []
    for order in rng_orders:
        have: dict = {}
        surviving = client_ops(ABSTRACT)
        curve = []
        for name in order:
            have[name] = RAILS[name]
            s = synthesise(ABSTRACT, have, DEFAULT_RENAMING)
            now = client_ops(s.interface)
            lost = surviving - now
            for op in lost:
                blame.setdefault(op, {})
                blame[op][name] = blame[op].get(name, 0) + 1
            surviving = now
            curve.append({"after": name, "operations": sorted(now)})
        curves.append({"order": list(order), "curve": curve})

    write("e2_synthesis.json", {
        "config": {"orders_tried": len(rng_orders), "rails": names,
                   "documented": sorted(documented),
                   "holdspec_derived": sorted(holdspec_derived),
                   "everything": sorted(everything)},
        "over_archetypes": over_archetypes.as_dict(),
        "over_documented": over_documented.as_dict(),
        "over_holdspec_derived": over_holdspec_derived.as_dict(),
        "over_everything": over_all.as_dict(),
        "onboarding": {
            "blame": {op: dict(sorted(v.items(), key=lambda kv: -kv[1]))
                      for op, v in blame.items()},
            "sole_cause": {
                op: sorted(v)[0] if len(v) == 1 else None
                for op, v in blame.items()
            },
            "causes": {op: sorted(v) for op, v in blame.items()},
            "example_curve": curves[0],
        },
        "headline": {
            "interface_operations": sorted(client_ops(ABSTRACT)),
            "surviving_over_archetypes": sorted(client_ops(over_archetypes.interface)),
            "surviving_over_documented": sorted(client_ops(over_documented.interface)),
            "n_documented": len(documented),
            "surviving_over_holdspec_derived": sorted(
                client_ops(over_holdspec_derived.interface)),
            "n_everything": len(everything),
            "surviving_over_everything": sorted(client_ops(over_all.interface)),
            "all_verified": all([over_archetypes.verified, over_documented.verified,
                                 over_holdspec_derived.verified, over_all.verified]),
        },
    })


if __name__ == "__main__":
    main()
