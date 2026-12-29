"""Protect scope, historical counts, sample boundaries and the public review."""

import pytest

from . import eligibility as e, eligibility_check as check, eligibility_report as report


def test_historical_samples_and_policy_coverage():
    x = e.load()
    rows = list(e.progress_rows())
    assert len(rows) == len(e.population())
    assert {v["school_id"] for v in rows} == {s["domain"] for s in e.population()}
    assert {v["school_id"] for v in rows if "transfer_routes" in v["coverage"]} == {"bu.edu", "bc.edu"}
    assert all(v["status"] == "reference_only" and v["evidence_type"] == "real_partial"
               and not v["coverage"]["person_level_eligibility"]
               and all(v[k] is None for k in e.NONE) for v in rows)
    assert report.report(x) == report.DOC.read_text("utf8")


def test_marginals_and_overlaps():
    p = e.load()["results"]["panels"]
    for year, totals, marks, offered in [
        ("2019", [9, 16, 17, 11, 16, 1], [8, 6, 11, 12, 8], [14, 14, 12, 13, 8]),
        ("2022", [32, 75, 1, 13, 4, 0], [3, 0, 7, 6, 2], [25, 25, 17, 23, 3]),
    ]:
        assert e.totals(p[year]["campuses"].values()) == totals
        assert [sum(v[2:]) for v in p[year]["fields"]] == marks
        assert [sum(v[1:]) for v in p[year]["fields"]] == offered
        s = e.summarize(p[year])
        assert s["marked"] == sum(marks) == s["grade"] + s["application"] - s["both"] + s["direct"]
        assert s["offered"] == sum(offered)


def test_uc_sample_is_separate_from_policy_tables():
    x = e.load()
    all_uc, *series = x["results"]["study"]
    assert e.totals(series) == all_uc == [25, 483044, 451664]
    assert e.study_subset(x) == [14, 290818, 268278]
    assert [a-b for a, b in zip(all_uc, e.study_subset(x))] == [11, 192226, 183386]
    assert all(start > 1946 for start, _ in x["cohorts"])


def test_parser_distinguishes_missing_grade_and_joint_rules():
    assert [check.classify(v) for v in ("*", "-", "2.5", "A", "3.75; A", "HS")] == list(range(6))
    with pytest.raises(ValueError):
        check.classify("unknown")
    with pytest.raises(ValueError):
        check.extract(b"substituted source")


@pytest.mark.parametrize("change", ["accept", "drop", "swap", "duplicate", "route", "obs", "year"])
def test_reject_bad_screen(change):
    x = e.load()
    p = x["results"]["panels"]
    if change == "accept":
        x["pass_95"] = True
    elif change == "drop":
        p["2019"]["campuses"].pop("uci.edu")
    elif change == "swap":
        p["2022"]["fields"][1][0:2] = [1, 24]
    elif change == "duplicate":
        p["2022"]["campuses"]["bu.edu"] = [1, 4, 0, 0, 0, 0]
    elif change == "route":
        x["policy_sources"]["bc.edu"]["cap_per_class"] = 11
    elif change == "obs":
        x["results"]["study"][0][0] = 26
    elif change == "year":
        x["cohorts"][0][0] = 1946
    with pytest.raises(ValueError):
        e.validate(x)
