"""Payment lifecycles as timed labelled transition systems.

A payment on any rail is a small state machine: something is authorised, or
debited, or sent; later it settles; sometimes it is reversed. The machines look
similar enough across rails that one interface over them seems obviously right,
and different enough that the interface is usually lying somewhere.

Two things are modelled and the second is what makes this more than a diagram.

**Structure** is the usual transition relation: which operations are available
in which state, and where they lead. An adapter that offers an operation the
rail cannot perform is structurally wrong.

**Timing** is a bound on each transition, in days. Settlement on a card rail
takes a couple of days; on an instant rail it is immediate; on a direct-debit
rail it is longer and the reversal right lasts weeks. An interface that
promises settlement within a window some rail cannot meet is wrong in a way no
amount of structural checking finds, and Section 7 of the paper reports how
often that is the only thing wrong.

Timing is closed intervals of whole days. Real settlement calendars have
cut-offs, weekends and holidays; a day-granular interval is an over-
approximation of the fast end and an under-approximation of the slow one, and
the limitation is stated rather than papered over.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

Days = int
#: Stands for "no upper bound": a right that does not expire.
UNBOUNDED: Days = 10_000


@dataclass(frozen=True, slots=True)
class Interval:
    """Closed interval of days a transition may take."""

    lo: Days
    hi: Days

    def __post_init__(self) -> None:
        if self.lo < 0 or self.hi < self.lo:
            raise ValueError(f"bad interval [{self.lo}, {self.hi}]")

    def contains(self, other: "Interval") -> bool:
        """Does this interval permit everything ``other`` can do?"""
        return self.lo <= other.lo and other.hi <= self.hi

    def __str__(self) -> str:
        hi = "inf" if self.hi >= UNBOUNDED else str(self.hi)
        return f"[{self.lo},{hi}]d"


@dataclass(frozen=True, slots=True)
class Transition:
    """One labelled edge, with the time it may take."""

    source: str
    op: str
    target: str
    when: Interval = field(default_factory=lambda: Interval(0, 0))
    #: Operations the client invokes, as opposed to ones the rail performs on
    #: its own. The distinction matters for refinement: an interface must offer
    #: every client operation it promises, and may not surprise the client with
    #: a spontaneous transition the abstract machine does not allow.
    client_initiated: bool = True

    def key(self) -> tuple[str, str, str]:
        return (self.source, self.op, self.target)


@dataclass
class Machine:
    """A payment lifecycle."""

    name: str
    initial: str
    states: frozenset[str]
    transitions: tuple[Transition, ...]
    terminal: frozenset[str] = frozenset()

    def out(self, state: str) -> tuple[Transition, ...]:
        return tuple(t for t in self.transitions if t.source == state)

    def ops(self, state: str) -> frozenset[str]:
        return frozenset(t.op for t in self.out(state))

    def client_ops(self, state: str) -> frozenset[str]:
        return frozenset(t.op for t in self.out(state) if t.client_initiated)

    def step(self, state: str, op: str) -> tuple[Transition, ...]:
        return tuple(t for t in self.out(state) if t.op == op)

    def reachable(self) -> frozenset[str]:
        seen = {self.initial}
        stack = [self.initial]
        while stack:
            s = stack.pop()
            for t in self.out(s):
                if t.target not in seen:
                    seen.add(t.target)
                    stack.append(t.target)
        return frozenset(seen)

    def deterministic_on_labels(self) -> list[str]:
        """At most one transition per (state, operation).

        The refinement check walks the product once rather than iterating to a
        fixed point, and that shortcut is sound only if each pair has at most
        one successor per label. None of the machines here is non-deterministic,
        and asserting it is cheaper than discovering later that the shortcut was
        unjustified for one of them.
        """
        seen: dict[tuple[str, str], int] = {}
        for t in self.transitions:
            seen[(t.source, t.op)] = seen.get((t.source, t.op), 0) + 1
        return [f"{s} has {n} transitions labelled {op}"
                for (s, op), n in sorted(seen.items()) if n > 1]

    def validate(self) -> list[str]:
        """Structural sanity, checked rather than assumed."""
        problems = list(self.deterministic_on_labels())
        for t in self.transitions:
            if t.source not in self.states:
                problems.append(f"{t.op}: unknown source {t.source}")
            if t.target not in self.states:
                problems.append(f"{t.op}: unknown target {t.target}")
        if self.initial not in self.states:
            problems.append(f"initial state {self.initial} is not a state")
        unreachable = self.states - self.reachable()
        if unreachable:
            problems.append(f"unreachable: {sorted(unreachable)}")
        for s in self.terminal:
            if self.out(s):
                problems.append(f"terminal state {s} has outgoing transitions")
        return problems

    def stats(self) -> dict:
        return {"name": self.name, "states": len(self.states),
                "transitions": len(self.transitions),
                "client_ops": len({t.op for t in self.transitions if t.client_initiated}),
                "terminal": sorted(self.terminal)}
