from fractions import Fraction as F

import pytest

from . import berkeley_load as p


def test_literal_piecewise_formula_keeps_omitted_endpoints_unknown():
    w = p.weight
    assert [w("undergraduate", n) for n in [0, 5, 6, 9, 10, 11, 30, 31]] == [
        0, 0, F(3, 5), F(9, 10), None, 1, 1, F(201, 200)]
    assert [w("graduate", n) for n in [0, 1, 4, 5, 6, 30, 130]] == [None, F(1, 5), F(4, 5), None, 1, 1, F(3, 2)]
    with pytest.raises(ValueError):
        w("graduate", True)


def test_lab_credit_extra_sections_and_quota_relief():
    args = dict(level="undergraduate", enrollment=30, lecture_hours=3, has_lab=True)
    assert F(p.course_points(**args)["points"]) == F("3.35")
    assert F(p.course_points(**args, extra_sections=1)["points"]) == F("5.15")
    args.update(lecture_hours=0, has_lab=False)
    assert F(p.course_points(**args)["points"]) == F(3, 4)
    assert p.annual_quota("faculty", approved_research_or_industry_leave="1/4") == 6
    assert p.annual_quota("lecturer") == 18
    assert p.annual_quota("lecturer", full_year_sabbatical=True) == 0
    with pytest.raises(ValueError):
        p.annual_quota("faculty", approved_research_or_industry_leave=-0.2)


def test_shared_credit_uncertainty_and_exceptions():
    args = dict(level="undergraduate", enrollment=130, lecture_hours=3, has_lab=False, instructors=2)
    assert p.course_points(**args)["points"] is None
    common = p.course_points(**args, all_present=True)
    assert common["points"] == "6" and common["shares"] == ["3", "3"]
    divided = p.course_points(**args, all_present=False, shares=["2/3", "1/3"])
    assert divided["shares"] == ["3", "3/2"]
    assert p.course_points(**args, cross_list_total_confirmed=False)["points"] is None
    with pytest.raises(ValueError, match="equally"):
        p.course_points(**args, all_present=True, shares=["3/4", "1/4"])
    with pytest.raises(ValueError):
        p.course_points(**args, shares=["1/2", "1/3"])
    args.update(enrollment=720)
    assert p.course_points(**args, all_present=True)["reason"] == "team_multiplier_and_cap_order_unspecified"
    assert p.course_points(**args, all_present=False)["points"] == "8"


def test_snapshot_sensitivity_keeps_unknown_grade_list():
    rows = list(p.enrollment_proxies())
    assert len(rows) == 15 and all(r["assumed_weekly_lecture_hours"] == "3" for r in rows)
    assert all(r["verified_instructional_credit"] is None for r in rows)
    excluded = [r["ccn"] for r in rows if r["single_no_lab"]["points"] is None]
    assert set(excluded) == {"28976", "29078", "29182"}
    assert sum(r["single_no_lab"]["points"] == "8" for r in rows) == 5
    assert next(p.progress_rows())["status"] == "reference_only"
