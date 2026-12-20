import json
import pytest

from .brown import lecture_check, metadata, meetings, review, summarize, progress_rows


def test_brown_cs_grid_agreement_and_published_limits():
    rows = list(meetings())
    info = summarize()
    assert len(rows) == len({r["crn"] for r in rows}) == 57
    assert info["grid_occurrences"] == 116
    assert info["bands"] == {"undergraduate": 11, "both": 31, "graduate": 15}
    assert (info["capacity_fields"], info["marked_full"], info["ug_or_both_with_limit"]) == (48, 13, 33)
    assert next(r for r in rows if r["crn"] == "13667")["section_max"] == 40
    assert next(r for r in rows if r["course"] == "CSCI0170")["section_max"] is None
    assert all(r["first"] is None and r["last"] is None and r["seat_available"] is None for r in rows)
    assert next(progress_rows())["coverage"] == info
    assert "@" not in json.dumps(metadata())


def test_brown_course_specific_reading_period_and_labs():
    x = lecture_check()
    assert x["crn"] == "16127" and x["baseline_calendar"] == 38
    assert x["only_calendar"] == ["2026-12-07", "2026-12-09", "2026-12-11"]
    assert not x["only_lecture"] and len(x["lecture_dates"]) == 35
    assert x["labs"]["dates"]["13"] == ["2026-12-02"] and x["lab_clock"] is None
    assert "12" not in x["labs"]["dates"]
    assert "missing_invitation" in review("CSCI0111-E", invited=False)["checks"]
    assert "verify_lab_registration" in review("CSCI0111-E", invited=True)["checks"]
    assert review("CSCI0111")["conditions"]["asynchronous_s02"] is False


def test_brown_reciprocal_prerequisite_is_not_coregistration():
    assert review("CSCI1010", level="undergraduate", completed=[])["checks"] == [
        "missing_prerequisite_or_reciprocal_exception"]
    assert review("CSCI1010", level="undergraduate", completed=["CSCI1570"])["checks"] == []
    assert review("CSCI1570", level="undergraduate", completed=["CSCI0500"])["checks"] == []
    assert review("CSCI1570", level="graduate")["checks"] == ["standard_waiver_check"]
    assert review("CSCI0190", placement_passed=False)["checks"] == ["missing_summer_placement"]
    assert review("CSCI0190", placement_passed=True)["eligibility_verified"] is None
    with pytest.raises(KeyError):
        review("CSCI0000")
