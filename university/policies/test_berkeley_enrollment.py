from collections import Counter
from datetime import date

import pytest

from . import berkeley_enrollment as e


def test_exam_permission_and_priority_are_separate():
    rules = {r["course"]: r["conditions"] for r in e.rules()}
    assert len(rules) == 42
    assert rules["COMPSCI 161"]["conflicts"] == "other_course_must_offer_alternate_final"
    assert rules["COMPSCI 170"]["conflict_rule_from"] == "2026-07-07"
    assert rules["COMPSCI 170"]["conflicts"] == "forbid" and rules["COMPSCI 170"]["recorded"]
    assert rules["COMPSCI 180"]["concurrent_any"] == ["COMPSCI C182", "COMPSCI 189"]
    assert rules["COMPSCI 188"]["alternate_final"] == "undecided"
    assert rules["EECS 151"]["needs_confirmed_lab"]
    assert "ECE" not in rules["EECS 151LA"]["phase12_open"]
    assert rules["EECS 151LB"]["recommended"] == ["ELENG 105"]
    assert rules["EECS 151LA"]["catalog_prerequisites"][-1] == ["ELENG 105"]
    assert rules["ELENG 143"]["mandatory_training_first_weeks"] == 2
    assert rules["EECS 183"]["required_any_as_printed"][0] == "CS 182"


def test_placeholders_and_nominal_sums():
    markers = {r["marker"]: r for r in e.markers()}
    assert len(markers) == 16
    assert all(m["time"] is None and m["actual_assignment"] is None for m in markers.values())
    assert markers["30414"]["action"] == "waitlist"
    assert markers["30404"]["component"] == "LAB"
    assert len(markers["30404"]["candidates"]) == 4
    observations = {(r["course"], r["kind"]): r for r in e.nominal_limits()}
    assert len(observations) == 19
    assert sum(r["below_lecture_limit"] for r in observations.values()) == 14
    assert observations["ELENG 66", "DIS"]["sum_timed_limits"] == 337
    assert observations["ELENG 66", "LAB"]["sum_timed_limits"] == 120
    assert observations["ELENG 66", "LAB"]["lecture_limit"] == 325
    assert observations["ELENG 117B", "LAB"]["sum_timed_limits"] == 6
    assert observations["ELENG 117B", "LAB"]["distinct_timed"] == 3
    assert all(r["teaching_capacity"] is None for r in observations.values())


def test_branchwise_weekly_screen_does_not_admit_students():
    choices = list(e.weekly_choices("EECS 151"))
    assert Counter(r["branch"] for r in choices) == {"EECS 151LA": 18, "EECS 151LB": 12}
    assert [r["weekly_intersections"] for r in choices if r["weekly_intersections"]] == [
        [["30128", "29815", "F"]]]
    assert all("30414" not in r["ccns"] for r in choices)
    paths = list(e.weekly_choices("COMPSCI 180"))
    assert len(paths) == 192
    assert sum(not r["weekly_intersections"] for r in paths) == 150
    assert sum(bool(r["reported_zero_limit"]) for r in paths) == 8
    assert all(r["authorized_combination"] is None and r["guaranteed_places"] is None for r in paths)
    with pytest.raises(ValueError):
        list(e.weekly_choices("EECS 251A"))
    report = e.summary()
    assert (report["total"], report["weekly_disjoint"]) == (331, 278)
    assert report["root_menus"]["ELENG 66"]["weekly_disjoint"] == 26


def test_irregular_components_are_not_added_to_the_weekly_timetable():
    info = e.supplements()
    assert info["ccns"] == ["19263", "19270"]
    assert info["lecture_schedule"] == [["F", "14:00", "15:59", "Off Campus"]]
    assert info["lab_note"] == ["F", "16:00", "17:00", "BWRC"]
    assert info["lab_ccn"] is None and info["confirmed_room"] is None
    rows = list(e.tentative())
    assert len(rows) == len({r["date"] for r in rows}) == 7
    for r in rows:
        assert r["day"] == "MTWRFSU"[date.fromisoformat(r["date"]).weekday()]
        assert not r["usable_by_default"] and r["confirmed_time"] is None
    assert rows[-1]["date"] == "2026-11-17" and rows[-1]["end"] == "19:00"
