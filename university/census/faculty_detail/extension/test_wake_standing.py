from collections import Counter
from fractions import Fraction

import pytest

from . import wake_standing as m
from .audit import read


def test_standing_is_not_entry_and_rows_include_every_group():
    rows = m.rows()
    assert len(rows) == len({v[:3] for v in rows}) == 20
    levels, entrants, basis = Counter(), Counter(), Counter()
    for level, entry, time, n in rows:
        levels[level] += n
        entrants[entry] += n
        basis[time] += n
    assert list(levels.values()) == [1610, 1484, 1416, 1303, 3]
    assert entrants == {"New": 1587, "Transfers": 67, "Continuing/Readmits": 4159, None: 3}
    assert ("Sophomores", "New", "Full Time", 47) in rows
    assert ("First Year", "Transfers", "Full Time", 18) in rows
    assert ("Post Baccalaureate", None, "Part Time", 3) in rows
    assert not any(l == "Seniors" and k == "Transfers" for l, k, _, _ in rows)
    assert basis == {"Full Time": 5776, "Part Time": 40}


def test_totals_review_keep_extra_and_ipeds_differences():
    progress = list(m.progress_rows())
    assert [r["coverage"]["ug_report_total"] for r in progress] == [5490, 5381, 5595, 5546, 5816]
    assert [r["coverage"]["extra_count"] for r in progress] == [5, 4, 3, 0, 3]
    assert [r["coverage"]["registrar_minus_ipeds_or_cds_ft_pt_all"] for r in progress] == [
        [-1, 1, 0], None, [0, 0, 0], None, None]
    assert [r["coverage"]["ug_report_fte"] for r in progress] == [
        "5458.75", "5273.75", "5577.75", "5457.5", "5800.25"]
    for p in progress:
        assert p["status"] == "reference_only" and p["coverage"]["local_course_demand"] is None
        assert sum(r[-1] for r in m.rows(p["term"])) == p["coverage"]["ug_report_total"]
    assert len(m.rows("Spring 2026")) == 18
    assert m.details("Fall 2024")["class_and_fte"]["Unclassified"][2] == 5


def test_study_abroad_and_bulletin_are_independent():
    r = m.details()
    assert r["included_abroad"] == {"WFU Study Abroad": 249, "Affiliate Study Abroad": 680}
    assert r["abroad_by_standing"] is None
    assert r["separate_bulletin"]["earned_hours_minima"] == {"Sophomores": 25, "Juniors": 55, "Seniors": 87}
    assert r["separate_bulletin"]["semester_credit_hours"]["normal"] == 15
    assert r["separate_bulletin"]["edition"] is None


def test_distance_includes_unobserved_groups():
    v = m.rows()
    exact = m.compare(v)
    assert exact["total_variation"] == "0" and exact["outside_four_levels"] == 3
    dropped = m.compare([r for r in v if r[0] in m.LEVELS])
    assert dropped["observed"] == 5813 and Fraction(dropped["total_variation"]) == Fraction(3, 5816)
    unknown = m.compare([(None, None, None, 10)])
    assert unknown["missing_standing"] == 10 and unknown["mass_on_unlisted_combinations"] == 10
    assert unknown["total_variation"] == "1" and unknown["course_feasibility"] is None
    for invalid in [[], v + v, [("Seniors", None, None, True)], [(None, "admitted", None, 1)]]:
        with pytest.raises(ValueError):
            m.compare(invalid)


def test_corrupt_fte_and_status_and_inconsistent_aggregates():
    with pytest.raises(ValueError):
        m._triplet("12 0 12 0 3 3 12 3 14")
    for label in ("class_and_fte", "entry_subrows", "p2_class"):
        d = read(m.FILE)
        f = d["facts"][m.DEFAULT]
        if label == "class_and_fte":
            f[label]["First Year"][5] = "1609"
        elif label == "entry_subrows":
            f[label]["First Year"]["New"] = [1550, 0, 1550]
        else:
            f[label]["First Year"][0] = 1609
        d["sources"][m.DEFAULT]["selected_sha256"] = m.digest(f)
        with pytest.raises(ValueError):
            m.validate(d)


def test_unclassified_and_missing_demographic_counts_stay_separate():
    f = read(m.FILE)["facts"]["Fall 2024"]
    assert f["p2_ug_total_minus_two_subcolumns"] == [1, 1, 2]
    assert f["p2_class"]["Unclassified"] == [2, 3, 5]
