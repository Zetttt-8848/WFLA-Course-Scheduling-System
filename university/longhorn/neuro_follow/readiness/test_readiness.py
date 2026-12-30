"""Boundary, overlapping-cause and previous denominator protection checks."""

from collections import Counter

import pytest

from . import BASE, SCREENS, progress_rows
from .__main__ import rows, table
from .screen import at_least_95, check, event_floor, interval, screen


@pytest.fixture(scope="module")
def cases():
    return check()


def point(start, end, day="2026-12-10"):
    return dict(start=start, end=end, date=day)


@pytest.mark.parametrize("begin,actual,spacing", [
    ("10:59", "conflict", "conflict"), ("11:00", "clear", "conflict"),
    ("11:30", "clear", "conflict"), ("11:31", "clear", "clear")])
def test_gap_endpoints(begin, actual, spacing):
    v = screen([point("09:00", "11:00"), point(begin, "13:00"), point("09:00", "11:00", "2026-12-12")],
               point("09:00", "11:00", "2026-12-14"), "heading")
    assert v["principal"] == actual and v["spacing"] == spacing
    assert v["all_duties"] == ("conflict" if actual == "conflict" else "pending")


def test_uncertainty_cannot_erase_a_known_conflict():
    v = screen([point("09:00", "11:00"), point("08:00", "10:00", "2026-12-14"), None],
               point("09:00", "11:00", "2026-12-14"), "recording_note")
    assert v["principal"] == "pending" and v["retake"] == v["combined"] == "conflict"
    assert v["all_duties"] == "pending" and v["in_person_explicit"] == "conflict" and event_floor() == 60


def test_exact_threshold_and_bad_limits():
    assert at_least_95(interval(19, 0, 20), 20) == "clear"
    assert at_least_95(interval(18, 1, 20), 20) == "pending"
    assert at_least_95(interval(18, 2, 20), 20) == "below"
    assert at_least_95(interval(0, 0, 0), 12) == "below"
    with pytest.raises(ValueError):
        interval(10, 1, 10)


def test_all_conditions(cases):
    assert len(cases) == 216 and len(list(rows(cases))) == 1728
    assert table(cases) in (BASE/"README.md").read_text("utf8")
    assert sum(v["K"] for v in cases) == 2884 and sum(v["N"] for v in cases) == 12960
    assert sum(v["K"] == 0 for v in cases) == 42
    assert [sum(c["missing"][k] for c in cases) for k in (
        "complete", "neither_clock", "calculus_only_missing", "biology_only_missing")] == [784, 670, 624, 806]
    assert [sum(c["bounds"][k]["upper"] for c in cases) for k in SCREENS] == [
        2884, 2642, 2100, 1858, 2884, 990, 880, 0]
    assert Counter(row["interval_status"] for row in rows(cases)) == {"pending": 20, "below": 1708}
    assert [sum(c["bounds"][k]["clear"] for c in cases) for k in SCREENS] == [784, 784, 0, 0, 0, 0, 0, 0]


def test_progress_is_never_a_new_solve():
    published = list(progress_rows())
    assert len({v["scenario_id"] for v in published}) == 216
    assert all(v["pass_95"] is v["K"] is v["hard_violations"] is None and
               v["coverage"]["actual_event_seats"] is None and v["status"] == "reference_only" for v in published)
