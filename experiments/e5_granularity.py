"""E5 -- which verdicts survive a day of doubt.

Section III says the day-granular model over-approximates the fast end of a
settlement window and under-approximates the slow one. That is an honest
caveat and an unmeasured one: it says the numbers might be wrong without
saying by how much, which is the least useful form of a limitation.

So measure it. Move every bounded rail interval by one, two and three days, in
both directions, and re-run the whole corpus. A violation that is still there
after widening by three days is not an artefact of transcription. A clean
timing check with no slack is one reading error away from being a violation,
and counting those says how much the other half of the verdict rests on the
same transcription.

Four perturbations, because they model different mistakes. Widening says the
rail may be both faster and slower than written; narrowing says it is tighter.
Neither moves a point interval, and a ten-day expiry squeezed by three days is
still ten days, so the sweep also shifts whole windows earlier and later --
which is what reading ten where the profile said seven actually does.

Availability and safety are untouched by any of this -- they are questions
about which operations exist -- so the interesting column is timing, and the
headline is the share of timing violations that survive each perturbation.
"""

from __future__ import annotations

from _common import write

from railsem.documented import corpus, machine_kinds, validate
from railsem.perturb import excess, perturbed, slack
from railsem.documented import KINDS
from railsem.rails import ABSTRACT, DEFAULT_RENAMING
from railsem.refine import TIMING, check

DAYS = (1, 2, 3)


def _margins(everything: dict, renamings: dict) -> tuple[list[dict], list[dict]]:
    """Per-transition margins, for violations and for satisfied checks alike."""
    violations, satisfied = [], []
    for name, machine in sorted(everything.items()):
        ren = renamings.get(name, {})
        reverse_seen = set()
        for state_pair in check(ABSTRACT, machine, renaming=ren).relation:
            a_state, c_state = state_pair
            if (a_state, c_state) in reverse_seen:
                continue
            reverse_seen.add((a_state, c_state))
            for t in machine.out(c_state):
                op = ren.get(t.op, t.op)
                match = ABSTRACT.step(a_state, op)
                if not match:
                    continue
                allowed = match[0].when
                e = excess(allowed, t.when)
                row = {"machine": name, "op": op, "state": c_state,
                       "interface": str(allowed), "rail": str(t.when)}
                if e:
                    violations.append({**row, "excess_days": e})
                else:
                    violations_slack = slack(allowed, t.when)
                    satisfied.append({**row, "slack_days": violations_slack})
    return violations, satisfied


def main() -> None:
    validate()
    everything = corpus()
    kinds = machine_kinds()
    renamings = {**DEFAULT_RENAMING}

    base = {n: check(ABSTRACT, m, renaming=renamings.get(n))
            for n, m in sorted(everything.items())}
    base_timing = sum(len(r.by_kind(TIMING)) for r in base.values())
    base_refining = sorted(n for n, r in base.items() if r.refines)

    sweep = []
    for how in ("widen", "narrow", "earlier", "later"):
        for d in DAYS:
            results = {n: check(ABSTRACT, perturbed(m, d, how=how),
                                renaming=renamings.get(n))
                       for n, m in sorted(everything.items())}
            timing = sum(len(r.by_kind(TIMING)) for r in results.values())
            refining = sorted(n for n, r in results.items() if r.refines)
            sweep.append({
                "how": how, "days": d,
                "timing_violations": timing,
                "delta_vs_base": timing - base_timing,
                "machines_refining": len(refining),
                "refining": refining,
                "verdict_changed_for": sorted(
                    set(refining) ^ set(base_refining)),
            })

    violations, satisfied = _margins(everything, renamings)
    robust = {d: sum(1 for v in violations if v["excess_days"] > d) for d in DAYS}
    # Slack is zero almost everywhere, and that is a fact about the corpus's
    # construction rather than a discovery: the interface's windows *are* the
    # card rail's windows, one relaxation aside, so a check the card rail
    # satisfies it satisfies exactly. Report the distribution and say so.
    slack_hist: dict[str, int] = {}
    for s in satisfied:
        key = "inf" if s["slack_days"] >= 10_000 else str(s["slack_days"])
        slack_hist[key] = slack_hist.get(key, 0) + 1

    write("e5_granularity.json", {
        "config": {"machines": len(everything), "days": list(DAYS),
                   "count_by_kind": {k: sum(1 for n in everything if kinds[n] == k)
                                     for k in KINDS}},
        "sweep": sweep,
        "violation_margins": sorted(violations, key=lambda v: -v["excess_days"]),
        # All of them: v1.0.0 kept the first 40 of 87 under a name that did not
        # say so, and re-deriving the zero-slack count from it gave 40, not 86.
        "satisfied_margins": sorted(satisfied, key=lambda s: s["slack_days"]),
        "headline": {
            "base_timing_violations": base_timing,
            "base_machines_refining": len(base_refining),
            "timing_checks_satisfied": len(satisfied),
            "violations_surviving_n_day_error": robust,
            "share_surviving_1_day": robust[1] / max(1, len(violations)),
            "share_surviving_3_days": robust[3] / max(1, len(violations)),
            "satisfied_slack_distribution_days": slack_hist,
            "satisfied_checks_with_zero_slack": sum(
                1 for s in satisfied if s["slack_days"] == 0),
            "any_machine_changed_verdict": sorted(
                {m for row in sweep for m in row["verdict_changed_for"]}),
            "smallest_violation_margin_days": min(
                (v["excess_days"] for v in violations), default=0),
        },
    })


if __name__ == "__main__":
    main()
