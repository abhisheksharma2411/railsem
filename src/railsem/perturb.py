"""How much of a verdict rests on reading a window to the exact day?

Every interval in the corpus is whole days, taken from a published profile or
from an archetype's ordinary behaviour. Both sources are approximate. A
profile says an authorisation is valid for seven days without saying from
which instant; an archetype says direct debit settles in three without
committing to a calendar. So a verdict that flips when one bound moves by a
day is a verdict about our transcription, and a verdict that survives a day in
either direction is a verdict about the rails.

This module widens and narrows every rail interval by a fixed number of days
and hands the result back to the ordinary checker. Widening is the pessimistic
reading -- the rail may be slower and faster than documented -- and narrowing
the optimistic one. Neither touches an unbounded window: a right that does not
expire does not expire a day sooner.
"""

from __future__ import annotations

from .lts import UNBOUNDED, Interval, Machine, Transition


def widen(iv: Interval, days: int) -> Interval:
    """The rail may take up to ``days`` longer, and start ``days`` sooner."""
    hi = iv.hi if iv.hi >= UNBOUNDED else iv.hi + days
    return Interval(max(0, iv.lo - days), hi)


def narrow(iv: Interval, days: int) -> Interval:
    """The rail is ``days`` tighter at both ends, never inverted."""
    hi = iv.hi if iv.hi >= UNBOUNDED else max(iv.lo, iv.hi - days)
    lo = min(iv.lo + days, hi)
    return Interval(lo, hi)


def shift(iv: Interval, days: int) -> Interval:
    """The whole window moves, which is what a misread date actually does.

    Widening and narrowing both keep the window centred where it was written,
    and for a point interval narrowing does nothing at all: a ten-day expiry
    squeezed by three days is still a ten-day expiry. The error this is meant
    to model is reading ten where the profile said seven, and that moves both
    ends together. Negative ``days`` moves the window earlier.
    """
    hi = iv.hi if iv.hi >= UNBOUNDED else max(0, iv.hi + days)
    return Interval(min(max(0, iv.lo + days), hi), hi)


def perturbed(machine: Machine, days: int, *, how: str) -> Machine:
    """A copy of ``machine`` with every bounded interval moved by ``days``."""
    f = {"widen": widen, "narrow": narrow,
         "earlier": lambda iv, d: shift(iv, -d),
         "later": shift}[how]
    return Machine(
        name=f"{machine.name}+{how}{days}",
        initial=machine.initial,
        states=machine.states,
        transitions=tuple(
            Transition(t.source, t.op, t.target, f(t.when, days), t.client_initiated)
            for t in machine.transitions
        ),
        terminal=machine.terminal,
    )


def excess(allowed: Interval, actual: Interval) -> int:
    """Days by which ``actual`` escapes ``allowed``; 0 if it does not.

    This is the margin of a timing violation. A violation with excess of 3 days
    needs a three-day transcription error to disappear; one with an excess of a
    single day needs only that the window was read off by one.
    """
    over_hi = 0 if actual.hi >= UNBOUNDED and allowed.hi >= UNBOUNDED else actual.hi - allowed.hi
    return max(0, allowed.lo - actual.lo, over_hi)


def slack(allowed: Interval, actual: Interval) -> int:
    """Days of room a satisfied timing check has left; 0 means it is on the edge.

    The mirror of :func:`excess`. A satisfied check with no slack is one day of
    misreading away from being a violation, so counting these says how much the
    clean half of the corpus depends on the transcription too.
    """
    if excess(allowed, actual):
        return -1
    room_hi = UNBOUNDED if allowed.hi >= UNBOUNDED else allowed.hi - actual.hi
    return min(actual.lo - allowed.lo, room_hi)
