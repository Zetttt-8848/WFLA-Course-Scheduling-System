import pytest

from . import berkeley_data as m


def test_shared_lab_is_counted_once_on_both_lists():
    d = m.read(m.FILE)
    stats = m.validate(d)
    assert [r["lecture_registrations"] for r in stats] == [1408, 1443, 572]
    assert d["controls"]["unique_class_numbers"] == 11
    options = list(m.registration_options())
    assert len(options) == 6 and len({v["shared_registration"]["class_number"] for v in options}) == 3
    assert all(not v["schedule_complete"] and v["actual_lab"] is None for v in options)
    assert len({(p["term"], p["scenario_id"]) for p in m.progress_rows()}) == 3


def test_crosslisted_zero_and_overlimit_are_preserved():
    d = m.read(m.FILE)
    assert d["facts"]["fall-stat-c8"]["class"]["enrolled"] == 0
    assert d["facts"]["fall-data-c8-001"]["class"]["open"] == -51
    assert d["controls"]["by_group"]["fall-data-c8"]["lecture_sum_minus_shared"]["limit"] == -50
    assert d["controls"]["by_group"]["fall-data-c8"]["lecture_sum_minus_shared"]["enrolled"] == 0
    assert d["facts"]["fall-data-c8-002"]["class"]["open_reserved"] == 1
    assert d["facts"]["fall-data-c88c-001"]["class"]["mode"] == "In-Person Instruction"


def test_rules_do_not_generalize_across_term_or_course():
    assert m.review("31550", initial_request=True, first_year=True, attendance_terms=3)["blocked_by_examined_rules"]
    assert not m.review("34468", initial_request=True, first_year=False)["blocked_by_examined_rules"]
    assert not m.review("20817", initial_request=True, new_fall_2026=True, attendance_terms=6)["blocked_by_examined_rules"]
    assert m.review("33485", time_conflict=True)["blocked_by_examined_rules"] == ["time_conflict_not_allowed"]
    info = m.review("21050", time_conflict=True, program="EECS")
    assert not info["blocked_by_examined_rules"] and info["registration_authorized"] is None
    assert info["advisory"] == ["permitted_at_registration_only", "CS_61A_recommended_instead"]
    assert info["snapshot_closed_except"] == "took_CS_61A_midterm_1"
    with pytest.raises(ValueError):
        m.review("21060")
    with pytest.raises(ValueError):
        m.review("20817", attendance_terms=True)


def test_reverse_panel_and_arithmetic_are_checked():
    f = m.read(m.FILE)["facts"]
    f["fall-data-c8-999L panel"][0]["enrolled"] += 1
    with pytest.raises(ValueError, match="disagree"):
        m.controls(f)
    d = m.read(m.FILE)
    d["facts"]["spring-data-c8-002"]["class"]["limit"] += 1
    with pytest.raises(ValueError, match="Source"):
        m.validate(d)
