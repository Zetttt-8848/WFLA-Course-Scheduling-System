import os

import pytest

from . import torrey_classes as tc


def test_roles_scope_and_component_discrepancy():
    rows = list(tc.components())
    assert len(rows) == len({r["id"] for r in rows}) == 16
    assert all(r["seat_available"] is r["registration_package"] is None for r in rows)
    lectures = {r["id"]:r for r in rows if r["component"] == "LE"}
    assert len(lectures) == 8
    for r in rows:
        if r["component"] == "DI":
            parent = lectures[r["parent_id"]]
            assert (parent["course"],parent["group"]) == (r["course"],r["group"])
    mismatch, = [r for r in rows if r["group_conflict"]]
    assert mismatch["id"] == "00001808"
    assert (mismatch["site_group_if_printed"],mismatch["group"]) == ("002","003")
    assert {r["id"] for r in rows if r["course_site_choice"]} == {"00001867","00001868"}
    assert lectures["00001866"]["clock_check"] == "meridiem_and_end_differ"


def test_assessments_preserve_sources_and_unknowns():
    events = list(tc.assessments())
    assert len(events) == len({(r["course"],r["date"]) for r in events}) == 19
    assert sum(r["role"] == "midterm" for r in events) == 13
    assert sum(r["use_existing_lecture_window"] for r in events) == 7
    assert sum(r["start"] is None for r in events) == 6
    mismatches = [r for r in events if r["p50_mi_end"]]
    assert len(mismatches) == 2 and sum(len(r["candidate_parents"]) for r in mismatches) == 6
    assert {(r["start"],r["end"],r["p50_mi_end"]) for r in mismatches} == {("20:00","21:00","21:20")}
    assert all(r["group_review"] for r in mismatches)
    assert {r["raw_clock"] for r in events if r["clock_basis"]=="meridiem_missing"} == {"11:30-2:30","8:00-11:00"}
    assert next(tc.progress_rows())["coverage"] == tc.summary()


def test_mode_change_and_shared_teaching_only():
    change, = tc.mode_changes()
    assert change["id"] == "00001866" and change["date"] == "2026-11-25"
    assert change["confirmed_time"] is change["physical_room_release"] is None
    shared = tc.shared_teaching()
    assert (shared["from_id"], shared["to_id"]) == ("00001778", "00001759")
    assert len(shared["dates"]) == 20 and shared["nominal_gap_minutes"] == 10
    assert shared["transfer_minutes"] is shared["availability"] is None
    assert "2026-11-26" not in shared["dates"]


@pytest.mark.skipif(not os.getenv("WFLA_UCSD_MATH_CSV"), reason="Optional approved P50 projection")
def test_p50_links():
    report = tc.check(os.environ["WFLA_UCSD_MATH_CSV"])
    assert report == dict(checked_component_ids=16,checked_parent_mi_end_discrepancies=6,
                          verified_booking_links=None,checked_mode_replacements=1)
