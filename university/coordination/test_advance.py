"""Exhaustive independent pre-event and continuation checks."""
from copy import deepcopy

import pytest

from ..campus.schema import Invalid
from . import advance, advance_cases as tiny


@pytest.fixture(scope="module")
def grid():
    return {x["name"]: x for x in tiny.exhaustive()}


def test_complete_prior_grid_and_post_response(grid):
    assert list(grid) == list(tiny.MICRO)
    assert all(x["pass_95"] is None for x in grid.values())
    assert grid["unrelated"]["upper"]["load"]["U"] == grid["finished"]["upper"]["load"]["U"] == 0
    assert grid["shared_room"]["upper"]["load"]["U"] == 3
    assert grid["absence"]["upper"]["load"]["U"] == grid["alias"]["upper"]["load"]["U"] == 2
    assert grid["optional"]["upper"]["load"]["U"] == 3
    assert grid["absence"]["upper"]["load"]["fraction_upper"] == [0, 2]
    assert {x["affected"] for x in grid["exchangeable"]["controls"]} == {0, 2}


def test_protection_can_be_impossible_even_with_a_response(grid):
    trial, = grid["sacrifice"]["controls"]
    assert trial["affected"] > 0 and trial["valid"] > 0 and trial["intact"] == 0
    assert trial["best_recovered"] is None


def test_exact_integer_boundaries():
    assert advance.ceiling(30, 20, 1)["excludes_95"] is False
    assert advance.ceiling(30, 19, 1)["excludes_95"] is True
    assert advance.ceiling(30, 20, 0)["fraction_upper"] == [20, 20]
    for u in range(42):
        for loss in range(42):
            proof = advance.ceiling(41, u, loss)
            assert proof["intact_excluded"] == (u < loss)
            if u < loss or not u:
                assert proof["fraction_upper"] is proof["excludes_95"] is None
            if not u:
                assert proof["minimum_intact_loss_for_95"] is None
                continue
            possible = [(a, a-loss) for a in range(1, u+1) if a >= loss]
            assert proof["intact_excluded"] == (not possible)
            if possible:
                num, den = proof["fraction_upper"]
                assert all(den * r <= num * a for a, r in possible)
                assert proof["excludes_95"] == all(100 * r < 95 * a for a, r in possible)
            needed = [max(0, loss - a + (95*a + 99)//100) for a in range(1, u+1)]
            assert proof["minimum_intact_loss_for_95"] == min(needed)


def test_invalid_outage_and_deadline():
    doc, event = tiny.miniature("mixed")
    for change in (dict(minutes=1), dict(sections=["S-X"]), dict(new_students=[{}]),
                   dict(buildings=["Centre"]), dict(event="demand_surge")):
        with pytest.raises(Invalid):
            advance.Withdrawal.from_event(dict(event, **change))
    fault = advance.Withdrawal.from_event(event)
    with pytest.raises(TimeoutError):
        advance.derive(doc, fault, seconds=0)
    with pytest.raises(Invalid):
        advance.reach(doc, advance.Withdrawal("2026-09-10", ("missing",), ()))
    invalid = deepcopy(doc)
    invalid["sections"][0]["history_finished"] = True
    with pytest.raises(Invalid):
        advance.reach(invalid, fault)
    for triple in ((-1, 0, 0), (1, 2, 0), (2, 1, 3), (10, False, 1)):
        with pytest.raises(Invalid):
            advance.ceiling(*triple)
