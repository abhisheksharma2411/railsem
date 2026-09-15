"""The checker's three conditions, and the one we got wrong."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest

from railsem.documented import documented_machines, disagreements
from railsem.lts import Interval, Machine, Transition
from railsem.rails import ABSTRACT, DEFAULT_RENAMING, RAILS
from railsem.refine import AVAILABILITY, SAFETY, TIMING, check, check_all
from railsem.synthesis import synthesise

I = Interval


def tiny(name, transitions, initial="a"):
    states = frozenset([initial] + [t.source for t in transitions]
                       + [t.target for t in transitions])
    return Machine(name, initial, states, tuple(transitions))


@pytest.mark.parametrize("name,machine", sorted(RAILS.items()))
def test_every_rail_profile_is_well_formed(name, machine):
    assert machine.validate() == []


def test_the_interface_is_well_formed():
    assert ABSTRACT.validate() == []


def test_a_machine_refines_itself():
    for name, m in {**RAILS, "abstract": ABSTRACT}.items():
        assert check(m, m).refines, name


def test_an_unofferable_operation_is_an_availability_failure():
    abstract = tiny("i", [Transition("a", "op", "b", I(0, 0))])
    rail = tiny("r", [Transition("a", "other", "b", I(0, 0), client_initiated=False)])
    kinds = {v.kind for v in check(abstract, rail).violations}
    assert AVAILABILITY in kinds


def test_a_spontaneous_event_the_interface_cannot_name_is_a_safety_failure():
    abstract = tiny("i", [Transition("a", "op", "b", I(0, 0))])
    rail = tiny("r", [Transition("a", "op", "b", I(0, 0)),
                      Transition("b", "surprise", "c", I(0, 5), client_initiated=False)])
    kinds = {v.kind for v in check(abstract, rail).violations}
    assert SAFETY in kinds


def test_a_client_capability_the_interface_hides_is_not_a_failure():
    """The condition we had wrong.

    The adapter is the restriction: an operation the client cannot name is one
    the adapter never invokes, so a rail that supports more than the interface
    exposes is not thereby unsound.
    """
    abstract = tiny("i", [Transition("a", "op", "b", I(0, 0))])
    rail = tiny("r", [Transition("a", "op", "b", I(0, 0)),
                      Transition("b", "extra", "c", I(0, 0), client_initiated=True)])
    assert not [v for v in check(abstract, rail).violations if v.kind == SAFETY]


def test_a_wider_rail_window_is_a_timing_failure():
    abstract = tiny("i", [Transition("a", "settle", "b", I(0, 2), client_initiated=False)])
    rail = tiny("r", [Transition("a", "settle", "b", I(2, 3), client_initiated=False)])
    timed = check(abstract, rail)
    assert [v.kind for v in timed.violations] == [TIMING]
    assert check(abstract, rail, check_timing=False).refines


def test_only_the_card_archetype_refines_a_card_shaped_interface():
    results = check_all(ABSTRACT, RAILS, DEFAULT_RENAMING)
    assert [n for n, r in results.items() if r.refines] == ["card"]


def test_an_irrevocable_rail_cannot_offer_refund():
    r = check(ABSTRACT, RAILS["instant"])
    assert any(v.kind == AVAILABILITY and v.op == "refund" for v in r.violations)


def test_documented_configurations_disagree_with_each_other():
    d = disagreements()
    assert "max_captures" in d and "validity_days" in d


def test_synthesis_produces_something_every_rail_refines():
    s = synthesise(ABSTRACT, RAILS, DEFAULT_RENAMING)
    assert s.verified, s.failures
    ops = {t.op for t in s.interface.transitions if t.client_initiated}
    assert ops == {"authorize", "capture"}


def test_synthesis_over_documented_configurations_still_loses_partial_capture():
    s = synthesise(ABSTRACT, documented_machines())
    assert s.verified, s.failures
    ops = {t.op for t in s.interface.transitions if t.client_initiated}
    assert "capture_partial" not in ops
    assert "capture" in ops


def test_the_checker_terminates_on_every_pair():
    """Finite machines and a visited set: the search cannot run away."""
    for name, m in {**RAILS, **documented_machines()}.items():
        r = check(ABSTRACT, m, renaming=DEFAULT_RENAMING.get(name))
        assert r.pairs_explored <= len(ABSTRACT.states) * len(m.states), name


def test_every_machine_is_deterministic_on_labels():
    """The property the single-pass product walk depends on."""
    for name, m in {**RAILS, "abstract": ABSTRACT, **documented_machines()}.items():
        assert m.deterministic_on_labels() == [], name


def test_the_checker_refuses_a_non_deterministic_machine():
    """The shortcut is unsound there, and saying so beats a wrong answer."""
    nd = tiny("nd", [Transition("a", "op", "b", I(0, 0)),
                     Transition("a", "op", "c", I(0, 5))])
    with pytest.raises(ValueError, match="deterministic"):
        check(ABSTRACT, nd)
