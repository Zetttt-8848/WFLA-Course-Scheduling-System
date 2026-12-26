"""The lecture-room inventory is never a student or testing denominator."""
from collections import Counter
from datetime import date
import os

import pytest

from . import torrey_testing as t


def test_active_course_sites_and_separate_calendars():
    rows = list(t.lectures())
    assert len(rows) == len({r["id"] for r in rows}) == 7
    assert {r["group"] for r in rows if r["course"] == "MATH 010A"} == {"001", "002", "003", "005"}
    for r in rows:
        assert r["course_limit"] is None and r["mandatory_discussion_id"] is None
        assert len(r["projected_dates"]) == 29
        assert "2026-11-11" not in r["projected_dates"] and "2026-11-27" not in r["projected_dates"]
    assert t.summary()["nominal_seats_by_course"] == {"MATH 010A": 1000, "MATH 010B": 794}
    assert t.room_alias()["candidate"]["room"] == "2250"
    tasks = list(t.assessments())
    assert Counter(r["kind"] for r in tasks) == {"quiz": 12, "midterm": 4, "makeup": 2, "final": 2}
    assert all(date.fromisoformat(r["teaching_calendar_monday"]).weekday() == 0 for r in tasks)
    assert all(r["seat_reservation"] is None and r["specific_window"] is None for r in tasks)


def test_sharing_a_single_testing_resource():
    example = {"MATH 010A": 40, "MATH 010B": 36}
    data = t.demand(example)
    assert [r["bound"]["elapsed_lower_bound_minutes"] for r in data["weeks"][:8]] == [90]*8
    assert data["weeks"][-2]["bound"] is None
    assert data["weeks"][-1]["bound"]["elapsed_lower_bound_minutes"] == 220
    reduced = {"MATH 010A": 40, "MATH 010B": 35}
    assert t.demand(example, makeup=reduced)["weeks"][-2]["bound"]["elapsed_lower_bound_minutes"] == 45
    assert t.demand(reduced)["weeks"][-1]["bound"]["elapsed_lower_bound_minutes"] == 110
    assert t.demand(dict.fromkeys(example, 0))["weeks"][0]["bound"]["seat_minutes"] == 0
    for invalid in ({}, {"MATH 010A": 4}, dict.fromkeys(example, -1), dict.fromkeys(example, True)):
        with pytest.raises(ValueError):
            t.demand(invalid)
    with pytest.raises(ValueError):
        t.demand(reduced, makeup=example)


@pytest.mark.skipif(not os.environ.get("WFLA_UCSD_MATH_CSV"), reason="Local approved math projection")
def test_exact_timetable_join_without_double_booking_exam_notes():
    audit = t.check(os.environ["WFLA_UCSD_MATH_CSV"])
    assert audit["matched_lectures"] == 7 and audit["discussion_day_checks"] == 48
    assert audit["missing_discussion_ids"] == 2
    assert audit["active_mi_observations"] == 8
    assert audit["distinct_mi_dates"] == ["2026-10-23", "2026-11-20"]
    assert audit["leddn_alias_candidates"] == 6 and audit["components_with_nominal_room_if_alias"] == 305
    assert audit["matched_appointments"] is None and audit["verified_packages"] is None
