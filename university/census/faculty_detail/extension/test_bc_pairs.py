import pytest

from . import bc_pairs as p


def test_same_group_does_not_include_cotaught_courses():
    d = p.read(p.FILE)
    assert len(p.validate(d)) == len(list(p.progress_rows())) == 4
    pairs = list(p.pair_rows())
    assert len(pairs) == 17 and [r["shared_students"] for r in pairs[:6]] == [16, 18, 19, 15, 17, 15]
    assert all(row["shared_students"] is None for row in pairs[6:])
    assert all(row["course1"] != "SOCY150101" for row in pairs)
    assert d["facts"]["2017"]["irregular_code_as_published"] == "HIST15050"
    assert d["facts"]["2017"]["fall_survey_freshman_sophomore_junior"] == [208, 16, 2]
    assert d["controls"]["survey2017_people_terms_minus_AY17"] == -3
    assert d["controls"]["terms"]["Fall 2015"]["enrolled_minus_nominal_lab_places"]["HIST1503/SOCY1503"] == 1


def test_overlaps_and_annual_followup_are_retained():
    d = p.read(p.FILE)
    c = d["controls"]
    assert c["pair_registrations"] == 100 and c["annual_packages"] == 327
    assert c["annual_unique_if_spring_survey_unique"] == 297
    assert c["annual_pairs_minus_followup_EQ"] == 0 and c["annual_packages_minus_followup_total"] == 1
    assert d["facts"]["2020"]["AY16"] == [226, 100, 326, 341, 95]
    assert c["annual_pct_recomputed"]["AY16"] == 95.6012
    d["facts"]["2016"]["rows"]["Fall 2015"][0]["enrolled"] -= 1
    with pytest.raises(ValueError):
        p.controls(d["facts"])
