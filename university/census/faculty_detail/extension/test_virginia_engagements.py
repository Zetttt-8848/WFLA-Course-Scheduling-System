import pytest

from . import virginia_engagements as v


def test_two_ways_to_cover_annual_categories_without_offering_claim():
    a, b, c, d = v.CODES
    pair = v.annual_pattern([b, d], [a, c], paired_semesters=["fall"])
    assert pair["annual_credits"] == 8 and not pair["actual_offerings_verified"]
    assert pair["semesters"][0]["requires_official_pair"]
    assert pair["semesters"][0]["requires_shared_faculty_and_theme"]
    assert pair["semesters"][0]["confirmed_section_numbers"] is None
    assert not pair["semesters"][1]["requires_shared_faculty_and_theme"]
    with pytest.raises(ValueError, match="each"):
        v.annual_pattern([b, d], [a, d])
    with pytest.raises(ValueError, match="Two"):
        v.annual_pattern([b], [a, c, d])
    with pytest.raises(ValueError):
        v.annual_pattern([b, d], [a, c], paired_semesters=["winter"])


def test_deadline_and_form_dates_are_distinct():
    q1, q2 = map(v.deadlines, ("Q1", "Q2"))
    assert q1["add_drop_date"] == "2026-08-31" and q1["swap_form_deadline"] == "2026-09-09T23:59"
    assert q2["add_drop_date"] == "2026-10-21" and q2["swap_form_deadline"] == "2026-10-28T23:59"
    assert not q1["withdraw_for_W"] and q2["permission"] is None
    assert "Q1_after_Aug31" not in q2["listed_scenarios"]
    with pytest.raises(ValueError):
        v.deadlines("Q3")


def test_indexed_loads_do_not_create_teachers_or_extra_courses():
    loads = list(v.indexed_annual_budgets())
    assert len(loads) == 4
    for case in loads:
        assert case["nominal"] == int(case["advising"]) + case["department_semester"] + case["seven_week_EGMT"]
        assert case["general_section_cap"] is None and case["actual_faculty"] is None
        assert case["evidence_type"] == "public_simulation"
    ref = next(v.progress_rows())
    assert ref["coverage"]["primary_pages"] == 6 and ref["coverage"]["available_teaching_load"] is None


def test_index_references_and_primary_statements_are_validated_separately():
    d = v.read(v.FILE)
    d["facts"]["calendar"]["add_drop_date"]["Q1"] = "2026-09-09"
    with pytest.raises(ValueError, match="Source"):
        v.validate(d)
    d = v.read(v.FILE)
    d["provisional_index"]["teaching_examples"]["limited_engagement"]["seat_cap"] = 21
    with pytest.raises(ValueError, match="indexed"):
        v.validate(d)
