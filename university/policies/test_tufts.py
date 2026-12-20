import pytest

from .tufts import calendar_check, coincident, meetings, metadata, progress_rows, review, sections


def test_tufts_sections_and_non_private_evidence():
    rows = list(sections())
    summary = next(progress_rows())["coverage"]
    assert len(rows) == len({r["key"] for r in rows}) == 80
    assert summary["intervals_with_clock"] == 82 and summary["timed_sections"] == 79
    assert summary["labeled_requirements"] == 53 and summary["evaluable_paths"] == 50
    assert len(metadata()[1]["requirements"]) == 37
    assert sum(r["code_in_ug_history"] for r in rows) == 72
    assert all(r["eligibility_verified"] is None and r["seat_available"] is None for r in rows)
    assert all("@" not in str(r) and "instructor_name" not in str(r) for r in rows)


def test_online_restrictions_require_evidence_even_with_catalog_match():
    r = [s for s in sections() if s["key"].endswith("-M1")]
    assert len(r) == 12 and all(x["intervals"][0]["modality"] == "online" for x in r)
    assert review("CS 11-M1", ["CS10", "soe_undergraduate"])["state"] == "needs_evidence"
    assert review("CS 11-M1", ["online_ds_ms"])["state"] == "one_path_supported"
    assert review("CS 11-02", ["CS10", "soe_undergraduate"])["state"] == "one_path_supported"
    assert review("CS 11-02", ["CS10"])["state"] == "needs_evidence"
    assert review("CS 14-01", ["first_year"])["eligibility_verified"] is None
    assert review("CS 123-01")["state"] == "manual_review"
    assert review("CS 61-01")["state"] == "no_labeled_requirement"


def test_priority_grade_and_additional_lab_checks():
    assert review("CS 15-01", ["cs_postbac"])["state"] == "one_path_supported"
    assert "check_lab_selection" in review("CS 15-01", ["cs_postbac"])["review"]
    assert review("CS 15-01", ["as_hfp_major_or_minor", "CS11:B+"])["state"] == "needs_evidence"
    low = ["first_year", "cs_major", "CS15:C-", "MATH61:C-"]
    assert review("CS 160-01", low)["state"] == "needs_evidence"
    assert review("CS 160-01", low[:2]+["CS15:B+", "MATH61:B+"])["state"] == "one_path_supported"
    assert review("CS 160-01", ["upper_year", *low[1:]])["state"] == "one_path_supported"
    assert review("CS 40-01", ["CS15:B+"])["state"] == "one_path_supported"
    assert review("EN 1-18", ["first_year"])["state"] == "needs_evidence"
    assert review("EN 1-18", ["first_year", "concurrent_EN3"])["state"] == "one_path_supported"
    with pytest.raises(KeyError):
        review("CS 118-99")
    with pytest.raises(ValueError):
        review("CS 11-01", "CS10")


def test_day_and_component_ambiguity():
    rows = {r["key"]: r for r in sections()}
    assert len(rows["EN 1-18"]["intervals"]) == 2
    assert rows["EN 1-18"]["lab_evidence"]["engineering"]["aliases_verified"] is None
    assert rows["CS 14-01"]["intervals"][0]["days"] == "F"
    assert rows["CS 14-01"]["intervals"][0]["start"] is None
    assert len(coincident()) == 4
    assert len(coincident()[("Eaton Hall 201", "MW", "18:00", "19:15")]) == 6
    assert len({r["deadlines"]["add"] for r in rows.values() if r["deadlines"]}) == 3
    assert all(r["first"] is None for r in meetings() if r["key"] != "CS 118-01")


def test_counting_scheduled_lectures_and_registration_channel():
    c = calendar_check()
    assert (c["baseline_calendar"], c["reported_sessions"], c["lecture_count"]) == (27, 25, 26)
    assert c["missing_vs_baseline"] == ["2026-10-12", "2026-11-11"]
    assert c["extra_vs_baseline"] == ["2026-11-10"]
    assert "2026-11-25" in c["course_schedule"]["no_class"]
    assert c["verified_attendance"] is None
