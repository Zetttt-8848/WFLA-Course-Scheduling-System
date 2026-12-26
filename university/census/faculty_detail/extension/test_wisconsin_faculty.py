import pytest

from . import wisconsin_faculty as m
from .audit import read


def test_instructional_means_are_not_caps():
    x = m.references()["observed"]
    f = x["faculty_means"]
    assert f["term"] == "Fall 2025" and f["faculty_denominator"] is None
    assert f["group_instruction_sections"] == "1.8" and f["student_credit_hours"] == 158
    assert f["one_on_one_directed_study_or_research_students"] == "4.0"
    assert f["undergraduate_only_share"] is None
    info, = m.progress_rows()
    assert info["status"] == "reference_only" and info["term"] == f["term"]
    assert info["coverage"]["ug_staff_load"] is None


def test_transfer_credit_is_not_transfer_student_status():
    x = m.references()["observed"]
    assert x["fall_entry"]["new_freshmen_transfer_credits"] == 201884
    assert x["fall_entry"]["new_freshmen_with_transfer_credits_pct"] == "91.1"
    assert x["transfer_students"]["new_transfers"] == 1756
    assert x["transfer_students"]["percent_of_all_new_undergraduates"] == 17
    assert x["degrees"]["mean_bachelor_credits_earned_here"] == 114


def test_annual_rule_later_and_distinct_from_student_credit_hours():
    p = m.references()["separate_policy"]
    assert p["effective"] == "2026-09-01" and p["issued"] == "2026-04-13"
    assert p["annual_credit_minimum_standard_full_time"] == {"9": 12, "12": 15}
    assert p["section_v_group_credits_minimum"] == 3 and p["adjustments_and_exclusions"]
    assert p["individual_hours_available"] is None


def test_degrees_verified_across_two_pages():
    d = read(m.FILE)
    x = d["observed"]["degrees"]
    assert x["total"] == x["bachelors"] + x["specialist"] + x["masters"] + 850 + 749 == 13733
    x["masters"] += 1
    d["sources"]["observed"]["selected_sha256"] = m.digest(d["observed"])
    with pytest.raises(ValueError, match="Degrees"):
        m.validate(d)


def test_do_not_derive_faculty_or_misdate_counts():
    for section, key, new in [
        ("faculty_means", "faculty_denominator", 3000),
        ("faculty_means", "undergraduate_only", True),
        ("transfer_students", "year", 2026),
        ("fall_entry", "new_freshmen_transfer_credits", 1756),
    ]:
        d = read(m.FILE)
        d["observed"][section][key] = new
        d["sources"]["observed"]["selected_sha256"] = m.digest(d["observed"])
        with pytest.raises(ValueError):
            m.validate(d)
    d = read(m.FILE)
    d["sources"]["policy"]["url"] = m.REPORT
    with pytest.raises(ValueError):
        m.validate(d)
