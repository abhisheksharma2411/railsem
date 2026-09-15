"""The perturbation has to mean what the robustness claim says it means."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from railsem.lts import UNBOUNDED, Interval
from railsem.perturb import excess, narrow, perturbed, shift, slack, widen
from railsem.rails import ABSTRACT, CARD


def test_widening_keeps_an_unbounded_right_unbounded():
    """A right that does not expire does not expire three days sooner."""
    iv = Interval(0, UNBOUNDED)
    assert widen(iv, 3).hi == UNBOUNDED
    assert narrow(iv, 3).hi == UNBOUNDED


def test_narrowing_never_inverts_an_interval():
    """[0,1] tightened by five days is still a legal interval."""
    out = narrow(Interval(0, 1), 5)
    assert out.lo <= out.hi


def test_widening_a_machine_touches_every_bounded_transition():
    wide = perturbed(CARD, 2, how="widen")
    for before, after in zip(CARD.transitions, wide.transitions):
        assert after.key() == before.key()
        if before.when.hi < UNBOUNDED:
            assert after.when.hi == before.when.hi + 2
        assert after.client_initiated == before.client_initiated


def test_excess_is_the_days_a_window_escapes_by():
    """Ten-day authorisation against a seven-day promise is three days out."""
    assert excess(Interval(7, 7), Interval(10, 10)) == 3
    assert excess(Interval(0, 2), Interval(2, 3)) == 1
    assert excess(Interval(0, 120), Interval(0, 30)) == 0


def test_slack_is_negative_exactly_when_there_is_an_excess():
    assert slack(Interval(7, 7), Interval(10, 10)) == -1
    assert slack(Interval(0, 5), Interval(1, 3)) == 1
    assert slack(Interval(0, 2), Interval(0, 2)) == 0


def test_a_violation_margin_bounds_the_error_that_would_remove_it():
    """The property the robustness claim rests on, stated as a test.

    If a rail's window escapes the interface's by n days, then moving the
    window earlier by fewer than n days leaves it escaping, and moving it by n
    removes the violation exactly. Anything else and the margin does not mean
    what the paper says it means.
    """
    for allowed, actual in ((Interval(7, 7), Interval(10, 10)),
                            (Interval(0, 2), Interval(2, 3)),
                            (Interval(0, 120), Interval(0, 180))):
        n = excess(allowed, actual)
        for d in range(1, n):
            assert excess(allowed, shift(actual, -d)) > 0, (allowed, actual, d)
        assert excess(allowed, shift(actual, -n)) == 0, (allowed, actual, n)


def test_shifting_moves_a_point_interval_where_narrowing_cannot():
    """The reason a third perturbation exists at all."""
    assert narrow(Interval(10, 10), 3) == Interval(10, 10)
    assert shift(Interval(10, 10), -3) == Interval(7, 7)


def test_shifting_earlier_stops_at_zero_rather_than_going_negative():
    assert shift(Interval(1, 2), -5) == Interval(0, 0)


def test_the_card_rail_stops_refining_once_it_may_be_slower():
    """Zero slack, so a single day of doubt is enough -- by construction."""
    from railsem.refine import check
    assert check(ABSTRACT, CARD).refines
    assert not check(ABSTRACT, perturbed(CARD, 1, how="widen")).refines
