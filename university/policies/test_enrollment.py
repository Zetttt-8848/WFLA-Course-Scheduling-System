from datetime import datetime

import pytest

from .enrollment import review, sections, summarize
from .enrollment_sources import _prereqs, _times


def test_program_exceptions_and_academic_standing():
    outside = review("ucsd.edu", "CSE-103", "001-000-LE", programs=["MATH-BS-003"],
                     completed=["MATH-020B"])
    assert "major_exception_review" in outside["checks"]
    assert len(outside["missing_clauses"]) == 1
    assert "CSE-021" in outside["missing_clauses"][0]
    inside = review("ucsd.edu", "CSE-105", "001-000-LE", programs=["MATH-BS-003"])
    assert "major_exception_review" not in inside["checks"]
    wrong_year = review("ucsd.edu", "CSE-087", "001-000-SE", standing="sophomore")
    assert "standing_mismatch" in wrong_year["checks"]
    wrong_version = review("ucsd.edu", "CSE-120", "001-000-LE", level="G")
    assert "wrong_version" in wrong_version["checks"]
    assert inside["eligibility_verified"] is outside["seat_available"] is None


def test_priority_expiry_and_release_label():
    row = review("ucsd.edu", "CSE-011", "001-000-LE", programs=["ECE-BS-001"],
                 waitlisted_at=datetime(2026, 9, 13, 20), booked_at=datetime(2026, 9, 17))
    assert row["record"]["release_state"] == "initial_allotment"
    assert "priority_booking_expired" in row["checks"]
    assert "late_priority_waitlist" not in row["checks"]
    ordinary = review("ucsd.edu", "CSE-101", "001-000-LE", programs=[])
    assert ordinary["record"]["reservation"] == "no_major_reservation"
    assert not ordinary["record"]["priority_programs"]
    doubtful = review("ucsd.edu", "CSE-191", "001-000-SE")
    assert doubtful["record"]["section_max"] is None and "capacity_review" in doubtful["checks"]
    assert summarize("ucsd.edu")["lines"] == 46


def test_department_preassignment_and_preference_are_different():
    blocked = review("northwestern.edu", "STAT 301-1", "20", programs=["Statistics major"])
    assert "requires_department_plan" in blocked["checks"]
    recommended = review("northwestern.edu", "STAT 320-1", "20", programs=[])
    assert not recommended["record"]["declared_programs"]
    assert "program_not_listed" not in recommended["checks"]
    slots = review("northwestern.edu", "STAT 228-0")["record"]["slots"]
    assert slots == [["MWF", "11:00", "11:50"], ["T", "11:00", "11:50"]]
    assert "incomplete_meeting_times" in review("northwestern.edu", "STAT 210-0")["checks"]


def test_inconsistent_links_and_unknown_times():
    rows = {r["ref"]: r for r in sections("nyu.edu")}
    assert len(rows) == 91
    assert rows["8927"]["link_status"] == rows["8943"]["link_status"] == "unresolved_target"
    assert rows["8953"]["link_status"] == rows["8954"]["link_status"] == "contradictory_role"
    assert rows["8947"]["link_status"] == rows["8948"]["link_status"] == "reciprocal"
    assert rows["8947"]["target_ref"] == "8948"
    assert rows["8924"]["slots"] == []
    assert _times("TTh 11:00-12:20pm") == ["TR", "11:00", "12:20"]
    assert _prereqs("ABC-020 or XYZ-203") == [["ABC-020", "XYZ-203"]]
    assert _prereqs("ABC-020 and Other Conditions") is None
    with pytest.raises(ValueError):
        _times("MW 9-10")
