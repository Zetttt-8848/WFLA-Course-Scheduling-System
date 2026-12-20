from datetime import datetime

import pytest

from .quarter import component_candidates, meetings, review_chem, review_eng, summarize


def test_ucla_department_coverage_and_uncertainty():
    data = summarize("ucla.edu")
    assert data["rows"] == 92 and data["room_capacity"] == 84
    assert data["clock_basis"] == {"published": 82, "daytime_interpretation": 10}
    pairs = list(component_candidates())
    assert len(pairs) == 60 and all(r["verified_link"] is None for r in pairs)
    assert sum(r["lecture_options"] == 2 for r in pairs) == 10
    rows = list(meetings("ucla.edu"))
    assert all(r["first"] is r["last"] is r["section_max"] is None for r in rows)
    assert next(r for r in rows if r["room"] == "ENGR VI 180")["room_capacity"] == 250
    shared = [r["section"] for r in rows if r["course"] == "COM SCI 31"
              and r["room"] == "PUB AFF 2270" and r["start"] == "12:00"]
    assert sorted(shared) == ["1E", "2C"]


def test_chemistry_windows_do_not_merge():
    def check(number, when):
        return review_chem(number, datetime.fromisoformat("2026-" + when),
                           departmental=False, new_student=False, on_list=False)["checks"]

    assert check("153A", "06-24") == ["department_only"]
    assert check("153A", "06-25") == ["check_second_pass_start"]
    assert check("153A", "06-26") == []
    assert check("153A", "07-02") == ["check_start_hour"]
    assert check("153A", "09-15T07:59") == ["new_students_only"]
    assert check("153A", "09-15T08:00") == []
    assert check("14BL", "07-15") == ["check_release_hour"]
    assert check("14CL", "07-16") == []
    assert check("14AE", "07-18") == ["check_two_weeks_after_last_second_pass",
                                      "new_students_only"]
    with pytest.raises(KeyError):
        check("153", "07-18")


def test_engineering_coverage_and_x_hours():
    data = summarize("dartmouth.edu")
    assert (data["rows"], data["ug_catalog"], data["timed_ug_catalog"]) == (89, 39, 33)
    assert data["cross_listed"] == 4 and data["x_hour"] == 54
    rows = list(meetings("dartmouth.edu"))
    assert len({r["line"] for r in rows}) == 89
    assert all(r["section"] is r["section_max"] is r["first"] is None for r in rows)
    design = [r for r in rows if r["course"] == "ENGS 89"]
    assert [r["days"] for r in design] == ["TR", "TR"]
    assert [r["x_hour"] for r in design] == [["F", "15:30", "16:20"], ["W", "17:30", "18:20"]]
    assert next(r for r in rows if r["course"] == "ENGS 50")["cross_listed"] == "COSC 050"
    assert next(r for r in rows if r["course"] == "ENGS 86")["days"] is None


def test_engineering_standing_and_prereq_checks():
    assert review_eng("ENGS 20", completed=["MATH 3"])["checks"] == ["missing_prior_or_corequisite"]
    assert review_eng("ENGS 20", completed=["MATH 3"], concurrent=["MATH 8"])["checks"] == []
    assert review_eng("ENGS 22", completed=["PHYS 14"])["checks"] == ["missing_prerequisite"]
    assert "verify_consecutive_term" in review_eng("ENGS 89")["checks"]
    assert review_eng("ENGS 87", standing="be", permission=True,
                      proposal=True)["checks"] == ["outside_stated_standing"]
    for n in (1, 2, 9, 10):
        result = review_eng("ENGG 99", standing="be", permission=True, remaining_be=n)
        assert ("outside_remaining_range" in result["checks"]) == (n in (1, 10))
        assert result["eligibility_verified"] is None
    with pytest.raises(KeyError):
        review_eng("ENGS 101")
