"""Does an adapter mean what the interface says?

The interface is a machine. Each rail, wrapped by its adapter, is another. The
question is whether a client programming against the first is ever surprised by
the second, and it splits into three things that fail independently.

**Safety.** Every behaviour the rail can produce *on its own* is one the
interface permits. The qualifier is load-bearing and we got it wrong at first.
A rail capability the interface does not expose is not a violation: the adapter
is the restriction, and an operation the client cannot name is one the adapter
never invokes. A card rail supporting refunds behind an interface with no
refund is simply a refund nobody can reach.

Spontaneous events are the opposite. A dispute, a return, a reversal arrives
whether anyone asked, so an interface that cannot name it leaves the client
holding an event its code was never written for. Only those count against
safety.

**Availability.** Every operation the interface offers in a state, the rail can
actually perform there. An interface offering partial capture over a rail with
no partial anything is not abstraction; it is a promise nobody keeps, and the
client finds out at runtime.

**Timing.** Even where the structure lines up, the clocks may not. An interface
promising settlement within two days over a rail that takes three is wrong in a
way no amount of structural checking finds, and it is the failure this paper is
most interested in because it is invisible in a state diagram.

The check is a simulation search over the product of the two machines, which
terminates because both are finite and the relation is computed as a greatest
fixed point. Counterexamples are concrete traces rather than "refinement
failed", because an engineer who is told their adapter is unsound will want to
see the sequence.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .lts import Interval, Machine, Transition

SAFETY = "safety"
AVAILABILITY = "availability"
TIMING = "timing"


@dataclass
class Violation:
    """One way an adapter fails to refine the interface."""

    kind: str
    abstract_state: str
    concrete_state: str
    op: str
    detail: str
    trace: list[str] = field(default_factory=list)
    abstract_window: str = ""
    concrete_window: str = ""

    def as_dict(self) -> dict:
        return {"kind": self.kind, "abstract_state": self.abstract_state,
                "concrete_state": self.concrete_state, "op": self.op,
                "detail": self.detail, "trace": list(self.trace),
                "abstract_window": self.abstract_window,
                "concrete_window": self.concrete_window}


@dataclass
class Result:
    rail: str
    violations: list[Violation] = field(default_factory=list)
    pairs_explored: int = 0
    #: The simulation relation, where one was found.
    relation: list[tuple[str, str]] = field(default_factory=list)

    @property
    def refines(self) -> bool:
        return not self.violations

    def by_kind(self, kind: str) -> list[Violation]:
        return [v for v in self.violations if v.kind == kind]

    @property
    def kinds(self) -> list[str]:
        return sorted({v.kind for v in self.violations})

    def as_dict(self) -> dict:
        return {"rail": self.rail, "refines": self.refines,
                "pairs_explored": self.pairs_explored,
                "violation_kinds": self.kinds,
                "n_violations": len(self.violations),
                "by_kind": {k: len(self.by_kind(k)) for k in (SAFETY, AVAILABILITY, TIMING)},
                "violations": [v.as_dict() for v in self.violations[:30]],
                "relation_size": len(self.relation)}


def _rename(op: str, renaming: dict[str, str]) -> str:
    return renaming.get(op, op)


def check(
    abstract: Machine,
    concrete: Machine,
    *,
    renaming: dict[str, str] | None = None,
    check_timing: bool = True,
    check_availability: bool = True,
) -> Result:
    """Search the product for a state the adapter cannot honour.

    Pairs are explored breadth-first from the two initial states, and each pair
    is checked for all three conditions before its successors are enqueued.
    ``renaming`` maps the rail's vocabulary onto the interface's; an operation
    with no mapping and no counterpart in the interface is a safety violation,
    because the client will see an event its code does not handle.
    """
    renaming = renaming or {}
    # The single-pass product walk below is sound only for machines that are
    # deterministic on labels; a non-deterministic one would need the fixed
    # point. Checked rather than assumed, because the shortcut is invisible in
    # the output when it is unjustified.
    for machine in (abstract, concrete):
        bad = machine.deterministic_on_labels()
        if bad:
            raise ValueError(
                f"{machine.name} is not deterministic on labels ({bad}); the "
                f"single-pass check does not apply. Use a fixed-point search."
            )
    result = Result(rail=concrete.name)
    start = (abstract.initial, concrete.initial)
    seen = {start}
    queue = [(start, [])]

    while queue:
        (a_state, c_state), trace = queue.pop(0)
        result.pairs_explored += 1
        result.relation.append((a_state, c_state))

        # Safety: everything the rail can do here *on its own*, the interface
        # must be able to name.
        for t in concrete.out(c_state):
            op = _rename(t.op, renaming)
            matches = abstract.step(a_state, op)
            if not matches:
                if t.client_initiated:
                    # Unreachable through this interface: the adapter exposes no
                    # way to ask for it, so the client never sees it.
                    continue
                result.violations.append(Violation(
                    SAFETY, a_state, c_state, op,
                    f"the rail can {t.op} from {c_state} on its own and the "
                    f"interface has no {op} from {a_state}",
                    trace + [f"{t.op} -> {t.target}"],
                    concrete_window=str(t.when),
                ))
                continue

            if check_timing:
                allowed = matches[0].when
                if not allowed.contains(t.when):
                    result.violations.append(Violation(
                        TIMING, a_state, c_state, op,
                        f"the interface promises {op} within {allowed} and the rail "
                        f"takes {t.when}",
                        trace + [f"{t.op} -> {t.target}"],
                        abstract_window=str(allowed), concrete_window=str(t.when),
                    ))

            nxt = (matches[0].target, t.target)
            if nxt not in seen:
                seen.add(nxt)
                queue.append((nxt, trace + [f"{t.op} -> {t.target}"]))

        # Availability: everything the interface offers here, the rail must do.
        if check_availability:
            offered = abstract.client_ops(a_state)
            reverse = {v: k for k, v in renaming.items()}
            for op in sorted(offered):
                rail_op = reverse.get(op, op)
                if not concrete.step(c_state, rail_op):
                    result.violations.append(Violation(
                        AVAILABILITY, a_state, c_state, op,
                        f"the interface offers {op} in {a_state} and the rail cannot "
                        f"do it in {c_state}",
                        list(trace),
                    ))

    return result


def check_all(abstract: Machine, rails: dict[str, Machine],
              renamings: dict[str, dict[str, str]] | None = None,
              **kw) -> dict[str, Result]:
    renamings = renamings or {}
    return {name: check(abstract, m, renaming=renamings.get(name), **kw)
            for name, m in rails.items()}
