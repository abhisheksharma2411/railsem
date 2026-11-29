"""The synthesised interface is the largest one, not merely a sound one.

``synthesise`` checks soundness itself: every machine refines its output. The
paper also calls the output the *largest* interface admitted by the model, and
that is a second claim. It is tested here directly, over each set the paper
reports: put back any client operation the construction dropped, or tighten
any kept window by one day at either end, and at least one machine in the set
must stop refining. Maximality is relative to the candidate's states, its
vocabulary and day granularity, which is how the paper states it.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest

from railsem.documented import corpus, documented_machines
from railsem.lts import Interval, Machine, Transition
from railsem.rails import ABSTRACT, DEFAULT_RENAMING, RAILS
from railsem.refine import check
from railsem.synthesis import synthesise

SETS = {
    "archetypes": (lambda: RAILS, DEFAULT_RENAMING),
    "documented": (documented_machines, {}),
    "everything": (corpus, DEFAULT_RENAMING),
}


def _with(machine: Machine, transitions) -> Machine:
    transitions = tuple(transitions)
    states = frozenset([machine.initial] + [t.source for t in transitions]
                       + [t.target for t in transitions])
    return Machine(machine.name, machine.initial, states, transitions,
                   terminal=frozenset(s for s in states
                                      if not any(t.source == s for t in transitions)))


def _all_refine(interface, rails, renamings) -> bool:
    return all(check(interface, m, renaming=renamings.get(n)).refines
               for n, m in rails.items())


@pytest.mark.parametrize("label", sorted(SETS))
def test_putting_back_any_dropped_client_operation_breaks_refinement(label):
    get, renamings = SETS[label]
    rails = get()
    s = synthesise(ABSTRACT, rails, renamings)
    assert s.verified
    kept = list(s.interface.transitions)
    dropped = [t for t in ABSTRACT.transitions
               if t.client_initiated
               and not any((k.source, k.op) == (t.source, t.op) for k in kept)]
    assert dropped, "nothing was dropped; the test would prove nothing"
    for t in dropped:
        trial = _with(s.interface, kept + [t])
        assert not _all_refine(trial, rails, renamings), (
            f"{label}: {t.source} --{t.op}--> could be offered and every machine "
            "would still refine; the synthesis is not maximal")


@pytest.mark.parametrize("label", sorted(SETS))
def test_tightening_any_kept_window_by_a_day_breaks_refinement(label):
    get, renamings = SETS[label]
    rails = get()
    s = synthesise(ABSTRACT, rails, renamings)
    kept = list(s.interface.transitions)
    tried = 0
    for i, t in enumerate(kept):
        for lo, hi in ((t.when.lo + 1, t.when.hi), (t.when.lo, t.when.hi - 1)):
            if lo > hi:
                continue
            tried += 1
            narrower = Transition(t.source, t.op, t.target, Interval(lo, hi),
                                  t.client_initiated)
            trial = _with(s.interface, kept[:i] + [narrower] + kept[i + 1:])
            assert not _all_refine(trial, rails, renamings), (
                f"{label}: {t.op} from {t.source} could promise [{lo},{hi}] "
                f"instead of {t.when} and every machine would still refine")
    assert tried, "no window could be tightened; the test would prove nothing"
