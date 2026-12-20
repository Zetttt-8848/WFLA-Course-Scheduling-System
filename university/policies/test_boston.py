import pytest

from .boston import calendar_check, candidates, meetings, metadata, progress_rows, review


def test_raw_rows_exams_and_channel_notes():
    info = next(progress_rows())["coverage"]
    assert (info["courses"], info["source_rows"], info["regular_intervals"]) == (13, 89, 86)
    assert info["section_codes_within_course"] == 86 and info["explicit_component_requirements"] == 10
    assert info["roles"] == {"lecture": 6, "lab_candidate": 24, "unassigned": 56, "exam_window": 3}
    assert info["lecture_sections_with_dates"] == 5
    rows = list(meetings(include_exam_windows=True))
    exams = [r for r in rows if r["role"] == "exam_window"]
    assert len(exams) == 3 and all(r["planned_dates"] == ["2026-10-14", "2026-11-11"] for r in exams)
    assert all(r["seat_available"] is None and r["section_max"] is None for r in rows)
    change, = [r for r in rows if r.get("room_alert")]
    assert change["room_alert"]["effective"] == "2025-09-18" and change["verified_room"] is None


def test_syllabus_days_match_after_switch():
    checked = list(calendar_check())
    assert [c["plan"] for c in checked] == [40, 27, 13]
    assert all(not c["plan_only"] and not c["calendar_only"] for c in checked)
    courses = metadata()["courses"]
    assert "2026-10-13" in courses["CAS CS 111"]["lecture_dates"]
    assert "2026-10-13" not in courses["CAS CS 112"]["lecture_dates"]
    assert len(courses["CAS CS 112"]["exam_dates"]) == 3


def test_no_claim_of_lab_authorization():
    rows = list(candidates())
    assert len(rows) == 55 and all(r["pair_authorized"] is None for r in rows)
    assert [(r["course"], r["lecture"], r["candidate"]) for r in rows if r["overlap_weekly"]] == [
        ("CAS CS 111", "A4", "B1"), ("CAS CS 111", "A4", "B2")]


def test_disagreement_and_reserved_seats():
    assert review("CAS CS 542", completed=["CAS MA 225"], school="CAS", before_term=True)["checks"] == [
        "prerequisite_sources_disagree"]
    assert review("CAS CS 542", completed=["CAS CS 365"], school="Other", before_term=True)["checks"] == [
        "outside_listed_group"]
    assert review("CAS CS 542", completed=["CAS CS 365"], school="Other", before_term=False)["checks"] == []
    assert review("CAS CS 365", completed=[], permission=True)["checks"] == []
    assert review("CAS CS 365", completed=[], permission=True)["eligibility_verified"] is None
    with pytest.raises(KeyError):
        review("CAS CS 777")
