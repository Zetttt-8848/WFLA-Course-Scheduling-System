import pytest

from . import ucsd_reviews as m
from .audit import read


def test_counts_differ_from_enrollments_and_sfr():
    a = m.references()["Mathematics"]
    assert a["includes_statistics"] and a["nonmajor_count"] is None
    assert a["majors_and_faculty"]["2016"] == [2395, 55]
    assert round(2395/55) == a["majors_per_faculty_reported_2016"]
    assert a["annual_service_ratio_reported"] == 360
    assert a["annual_service_enrollment_approx"] == 20000


def test_bioengineering_joint_track_appears_once():
    b = m.references()["Bioengineering"]
    assert sum(b["track_majors"].values()) == 629
    assert b["track_majors"][b["joint_track"]] == 133
    assert b["other_unit_attribution"] is b["student_census_term"] is None
    assert b["self_study_mean_courses_per_year_range"] == [3, 4]
    assert b["annual_standard_lecture_mean_approx"] == 3
    assert b["mean_teaching_course_mix_pct"] == {"undergraduate": 50, "graduate": 50}


def test_distinct_workloads_and_different_years():
    r = m.references()
    c, e = r["Biology"], r["Linguistics"]
    assert c["teaching_faculty_courses_per_year"] == 6
    assert c["ladder_rank_courses_per_year_approx"] == "1.5"
    assert e["review"] != e["enrollment_year"] and sum(e["annual_enrollments"].values()) == 5457
    assert e["typical_undergraduate_courses_range"] == [2, 3]
    rows = {p["term"]: p for p in m.progress_rows()}
    assert len(rows) == 6
    assert rows["2016-17"]["coverage"]["distinct_students"] is None
    assert rows["2016-17 review"]["coverage"]["actual_ug_load"] is None
    assert all(p["status"] == "reference_only" for p in rows.values())


def test_cannot_substitute_one_year_or_unit_for_another():
    for unit, key, value in [
        ("Linguistics", "enrollment_year", "2017-18"),
        ("Biology", "teaching_faculty_courses_per_year", 5),
        ("Bioengineering", "other_unit_attribution", 133),
        ("Mathematics", "majors_per_faculty_reported_2016", 360),
    ]:
        d = read(m.FILE)
        d["departments"][unit][key] = value
        d["sources"][unit]["selected_sha256"] = m.digest(d["departments"][unit])
        with pytest.raises(ValueError):
            m.validate(d)


def test_source_origin_required():
    d = read(m.FILE)
    d["sources"]["Biology"]["url"] = d["sources"]["Bioengineering"]["url"]
    with pytest.raises(ValueError):
        m.validate(d)
    with pytest.raises(ValueError):
        m._math("standard course loads only")
