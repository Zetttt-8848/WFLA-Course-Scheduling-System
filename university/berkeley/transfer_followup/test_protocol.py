"""Finite examples only. No optimization of a Berkeley roster in this module."""
from __future__ import annotations

from collections import Counter
from dataclasses import replace
from itertools import product

import pytest

from ..econ_check import distribution
from . import certificate, matching, planner
from .evidence import EVANS
from .panel import CFG, MEASURES, Arm, Origin, arms, metadata, role
from .review import weighted
from .review_calendar import guards, measurements


def enumerate_by_person(counts, caps, menus):
    available = [options for count, options in zip(counts, menus, strict=True) for _ in range(count)]
    best = 0, 0
    for picks in product(*[(*entry, "") for entry in available]):
        seats = Counter(picks)
        if all(seats[k] <= n for k, n in caps.items()):
            cost = sum(row[k] for k, row in zip(picks, available, strict=True) if k)
            best = max(best, (len(picks)-seats[""], -cost))
    return best[0], -best[1]


def test_all_binary_choices_on_three_buckets_and_two_sections():
    n, prior = [2, 1, 1], ["a", "b", "a"]
    for choices in product((False, True), repeat=6):
        costs = [{k: int(prior[i] != k) + 5*((i+j) % 2)
                  for j, k in enumerate("ab") if choices[2*i+j]} for i in range(3)]
        for sizes in ((0, 1), (1, 1), (2, 2), (4, 0)):
            rooms = dict(zip("ab", sizes, strict=True))
            graph = n, rooms, costs, prior
            result = matching.solve(*graph)
            _, proof = certificate.check(*graph, result)
            target, price = enumerate_by_person(n, rooms, costs)
            assert (proof["cut"], result["cost"]) == (target, price)
            assert proof["deficit"] == proof["demand"]-proof["capacity"] == sum(n)-target


def test_cut_includes_competition_not_only_empty_menus():
    graph = [2, 2], {"a": 3, "b": 2}, [{"a": 0}, {"a": 1}], ["a", "b"]
    result = matching.solve(*graph)
    _, proof = certificate.check(*graph, result)
    assert proof == dict(cut=3, demand=4, capacity=3, deficit=1, reachable=["a"], empty_menus=0)


def test_alternate_placement_frees_a_unique_match():
    graph = [1, 1], {"a": 1, "b": 1}, [{"a": 0, "b": 1}, {"a": 1}], ["a", "b"]
    result = matching.solve(*graph)
    assert certificate.check(*graph, result)[0] == [{"b": 1}, {"a": 1}]
    assert result["cost"] == 2
    with pytest.raises(ValueError, match="Graph"):
        certificate.check([1, 1], {"a": 2, "b": 1}, *graph[2:], result)


def test_residual_cycle_detects_more_harm_at_same_service():
    graph = [1, 1], {"a": 1, "b": 1}, [{"a": 3, "b": 1}, {"a": 1, "b": 0}], ["a", "b"]
    result = matching.solve(*graph)
    assert result["cost"] == 2
    with pytest.raises(ValueError, match="Negative-cost"):
        certificate.check(*graph, dict(result, cost=3, changes=[]))
    with pytest.raises(ValueError, match="Augmenting"):
        certificate.check(*graph, dict(result, cardinality=1, cost=0, changes=[[0, "", 1]]))


@pytest.mark.parametrize("changed", [[[0, "", 3]], [[False, "b", 1]], [[0, "b", True]],
                                     [[0, "b", 1], [0, "b", 1]], [[0, "a", 1]]])
def test_malformed_rewrites(changed):
    with pytest.raises(ValueError):
        certificate.decode([2], ["a"], changed)


def test_all_tiny_travel_transitions():
    for place, stop, pause, minutes in product(("Evans", "Wheeler"), (660, 780, 1020),
                                               (-5, 0, 10, 14, 15, 19, 20, 90, 100), (50, 80)):
        rows = [("d", stop-110, stop, "Evans", "first", "x"),
                ("d", stop+pause, stop+pause+minutes, place, "second", "a")]
        result, issues = planner.burden(rows)
        assert bool(issues) == (pause < 0 or (place != "Evans" and pause < 15))
        independent = measurements([s[:5] for s in reversed(rows)])
        assert (independent is None) == bool(issues)
        if independent:
            assert tuple(independent[k] for k in MEASURES) == result


def test_thirteen_wednesdays_longer_break_and_later_finish():
    def attendance(after):
        return [row for day in range(13)
                for row in [(day, 910, 1020, "Evans", "ext", "x"),
                            (day, after, after+80, "Wheeler", "A", "a")]]
    old, issues = planner.burden(attendance(1030))
    new, faults = planner.burden(attendance(1120))
    assert issues == {"x>a": 13} and not faults
    before, after = (dict(zip(MEASURES, r, strict=True)) for r in (old, new))
    assert before["long_gaps"] == 0 and after["long_gaps"] == 13
    assert before["adjacent"] == 13 and after["adjacent"] == 0
    assert before["outside_9_17"] == after["outside_9_17"] and before["latest_finish"] < after["latest_finish"]


def test_exact_transfer_is_not_a_split_or_a_new_booking():
    blank = Origin("demo", "isolate", 0, "edge_guard", "posted__MW1830", (), (), 101, 91)
    choices = list(arms(blank))
    assert len({a.code for a in choices}) == len(choices) == 19
    assert sum(role(blank, a) == "double_booking" for a in choices) == 6
    assert [metadata(blank, a)["former_veto"] for a in choices if metadata(blank, a)["former_veto"]] == [91]
    assert role(blank, Arm("MW", 1110, 1020)) == "posted_exchange"
    assert role(blank, Arm("W", 1110, 1020)) == "split_exchange"
    assert role(blank, Arm("MW", 1200, 1110)) == "move_100a"
    second = replace(blank, pair="posted__MW2000", reopened=None)
    assert role(second, Arm("MW", 1200, 1020)) == "conditional_exchange"
    assert all(guards(mode) == MEASURES[:n] for mode, n in (("personal", 2), ("fixed", 4), ("edge_guard", 4)))
    assert all(metadata(blank, a)["permissions"] is metadata(blank, a)["K"] is None for a in choices)
    assert CFG["origins"] * len(choices) == 1026


def test_conservative_cap_and_quantiles():
    assert "648" not in EVANS and len(EVANS) == 26 and max(EVANS.values()) == 237 < 510
    for data in ([1], [0, 1], [0, 1, 20], [0]*95+[1]*4+[5], list(range(-100, 101))):
        assert weighted(Counter(data)) == distribution(data)
