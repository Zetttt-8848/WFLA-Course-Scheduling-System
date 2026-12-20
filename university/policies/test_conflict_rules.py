import pytest

from . import load_profiles
from .conflict_rules import records, review, summarize


def flags(school, overlap, **kwargs):
    return {flag for card in review(school, overlap, **kwargs)["cards"]
            for flag in card["checks"]}


def test_coverage_and_boundaries():
    assert {r["school_id"] for r in records()} == set(load_profiles())
    summary = summarize()
    assert summary["schools_with_conflict_evidence"] == 40
    assert summary["cards"] == 49
    for school in load_profiles():
        positive = review(school, 1)
        assert positive["hard_conflict"] and positive["cards"]
        assert positive["eligibility_verified"] is positive["seat_available"] is None
        zero = review(school, 0)
        assert not zero["hard_conflict"] and not zero["cards"]
    assert records("georgetown.edu")[0]["effect"] == "unknown"


def test_degree_routes_keep_partial_evidence():
    assert set(flags("harvard.edu", 20, senior=False)) == {
        "outside_senior_degree_route", "verify_course_waiver"}
    assert "short_nonstandard_example" in flags(
        "cmu.edu", 9, class_code="5", nonstandard=True)
    assert "outside_short_example" in flags(
        "cmu.edu", 10, class_code="4", nonstandard=True)
    late = flags("cmu.edu", 5, class_code="3", business_days=4)
    assert {"outside_ug_request_standing", "below_required_lead"} <= late
    assert "below_required_lead" not in flags("cmu.edu", 4, business_days=5)


def test_precise_thresholds_and_qualifications():
    assert "usually_rejected" in flags("brown.edu", 11)
    assert "petition_still_required" in flags("brown.edu", 10)
    assert "within_short_request_threshold" in flags("upenn.edu", 15)
    assert "outside_listed_routes" in flags("upenn.edu", 16, flexible_lab=False)
    assert "check_flexible_lab_or_studio_exception" in flags(
        "upenn.edu", 16, flexible_lab=True)
    assert "below_recommended_lead" in flags("upenn.edu", 5, business_days=1)
    assert "below_recommended_lead" not in flags("upenn.edu", 5, business_days=2)


def test_admission_system_policy_and_waitlist_are_not_interchangeable():
    assert {r["effect"] for r in records("stanford.edu")} == {"permits", "blocks_promotion"}
    assert {r["effect"] for r in records("umich.edu")} == {"permits", "petition", "prohibited"}
    assert "no_irregular_component" in flags("umich.edu", 1, irregular=False)
    assert "verify_irregular_component" in flags("umich.edu", 1)
    result = review("berkeley.edu", 7, either_allows=True)
    assert result["hard_conflict"] and result["eligibility_verified"] is None
    assert "confirmation_required" in flags("berkeley.edu", 7, either_allows=True)
    assert "neither_section_allows" in flags("berkeley.edu", 7, either_allows=False)
    assert "verify_overlap_settings" in flags("berkeley.edu", 7)
    assert records("ucsd.edu")[0]["includes_exams"]


def test_bad_keys_and_durations():
    for value in (None, -1, 0.5, True, 1441):
        with pytest.raises(ValueError):
            review("mit.edu", value)
    for data in (dict(senior=1), dict(class_code=4), dict(nonstandard="false"),
                 dict(business_days=-1)):
        with pytest.raises(ValueError):
            review("cmu.edu", 7, **data)
    for key in (None, "example.org"):
        with pytest.raises(KeyError):
            review(key, 0)
