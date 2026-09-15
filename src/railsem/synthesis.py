"""What a one-size interface can honestly promise.

Checking a given interface tells you it is wrong. The more useful question is
what a correct one would look like, and for a finite set of rails that has a
constructive answer: the largest machine every rail refines.

The construction is the obvious one and is sound for that reason. A transition
survives only if every rail can perform it from the corresponding state, so no
client operation is offered that some rail cannot honour. A surviving
transition's window is widened to cover every rail's, so no promise is made
about timing that some rail would break. What comes out is the greatest common
interface, and it is checked rather than asserted: :func:`synthesise` verifies
that every rail refines its own output, which would fail if the construction
were wrong.

Reading the result is the point of the exercise. An interface that every rail
implements over a set including an irrevocable rail cannot offer a refund, and
one including a rail that settles in a week cannot promise settlement in two
days. Teams write the card-shaped interface instead and discover the gap one
provider integration at a time.

The construction assumes rails share state names, which these do because they
share a lifecycle. Rails with genuinely different shapes need a state
correspondence supplied, and that is stated as a limitation rather than
inferred.
"""

from __future__ import annotations

from dataclasses import dataclass

from .lts import Interval, Machine, Transition
from .refine import check


@dataclass
class Synthesis:
    """The greatest common interface, and what it cost to get there."""

    interface: Machine
    dropped: list[tuple[str, str, str, list[str]]]
    widened: list[tuple[str, str, str, str]]
    verified: bool
    failures: dict[str, list[str]]

    def as_dict(self) -> dict:
        return {
            "interface": self.interface.stats(),
            "n_dropped": len(self.dropped),
            "dropped": [{"from": s, "op": op, "to": t, "rails_lacking": r}
                        for s, op, t, r in self.dropped],
            "n_widened": len(self.widened),
            "widened": [{"from": s, "op": op, "was": a, "now": b}
                        for s, op, a, b in self.widened],
            "verified": self.verified,
            "failures": dict(self.failures),
            "client_ops_offered": sorted({
                t.op for t in self.interface.transitions if t.client_initiated}),
        }


def synthesise(candidate: Machine, rails: dict[str, Machine],
               renamings: dict[str, dict[str, str]] | None = None) -> Synthesis:
    """Cut ``candidate`` down until every rail refines it.

    Starting from a proposed interface rather than from nothing, because what a
    team wants to know is which of their promises survive.
    """
    renamings = renamings or {}
    kept: list[Transition] = []
    dropped: list[tuple[str, str, str, list[str]]] = []
    widened: list[tuple[str, str, str, str]] = []

    for t in candidate.transitions:
        lacking: list[str] = []
        windows: list[Interval] = []
        for name, rail in rails.items():
            reverse = {v: k for k, v in renamings.get(name, {}).items()}
            rail_op = reverse.get(t.op, t.op)
            steps = rail.step(t.source, rail_op)
            if not steps:
                lacking.append(name)
            else:
                windows.append(steps[0].when)

        if lacking and t.client_initiated:
            # A client operation some rail cannot perform is a promise that
            # would be broken, so it does not survive.
            dropped.append((t.source, t.op, t.target, lacking))
            continue
        if not windows:
            dropped.append((t.source, t.op, t.target, lacking or ["all"]))
            continue

        widest = Interval(min(w.lo for w in windows), max(w.hi for w in windows))
        if (widest.lo, widest.hi) != (t.when.lo, t.when.hi):
            widened.append((t.source, t.op, str(t.when), str(widest)))
        kept.append(Transition(t.source, t.op, t.target, widest, t.client_initiated))

    states = frozenset([candidate.initial]
                       + [t.source for t in kept] + [t.target for t in kept])
    interface = Machine(
        name="synthesised", initial=candidate.initial, states=states,
        transitions=tuple(kept),
        terminal=frozenset(s for s in states if not any(t.source == s for t in kept)),
    )

    # The construction is only worth anything if its output holds up.
    failures: dict[str, list[str]] = {}
    for name, rail in rails.items():
        r = check(interface, rail, renaming=renamings.get(name))
        if not r.refines:
            failures[name] = [v.detail for v in r.violations[:5]]

    return Synthesis(interface=interface, dropped=dropped, widened=widened,
                     verified=not failures, failures=failures)
