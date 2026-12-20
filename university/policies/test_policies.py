from copy import deepcopy

import pytest

from university.baseline.replay import population
from university.policies import (coverage, load_profiles, progress_rows, review_pattern,
                                 teaching_dates, validate)
from university.policies.__main__ import tables


@pytest.fixture(scope="module")
def profiles():
    return load_profiles()


def test_domain_inventory(profiles):
    schools = {s["domain"]: s for s in population()}
    assert set(profiles) == set(schools) == {r["school_id"] for r in progress_rows()}
    for key, p in profiles.items():
        assert p["term"] == "2026-fall"
        assert p["system"] == schools[key]["system"]
        summary = coverage(p)
        assert summary["official_all_sections"] is None
        assert summary["sections_evaluated"] is None
        assert summary["observed_rows"] >= 1
        assert p["calendar"]["first"] == schools[key]["calendar"]["first"]
        assert not any(x["status"] == "observed" for x in p["templates"])
        if not p["templates"]:
            assert summary["observed_template_matches"] is None


def test_substitution_replaces_instead_of_duplicating(profiles):
    p = profiles["upenn.edu"]
    assert teaching_dates(p, "R", "2026-11-23", "2026-11-29") == ("2026-11-24",)
    assert teaching_dates(p, "F", "2026-11-23", "2026-11-29") == ("2026-11-25",)
    assert not teaching_dates(p, "TW", "2026-11-23", "2026-11-29")
    for key, day in (("harvard.edu", "2026-09-02"), ("mit.edu", "2026-10-13"),
                     ("yale.edu", "2026-09-04"), ("georgetown.edu", "2026-09-08"),
                     ("nyu.edu", "2026-10-14")):
        assert teaching_dates(profiles[key], "M", day, day) == (day,)
        assert not teaching_dates(profiles[key], "TWRF", day, day)
        assert not teaching_dates(profiles[key], "M", day, day, exclude=[day])


def test_holidays_are_local_and_not_national_defaults(profiles):
    d = "2026-09-07"
    assert not teaching_dates(profiles["umich.edu"], "M", d, d)
    for key in ["nd.edu", "virginia.edu"]:
        assert teaching_dates(profiles[key], "M", d, d) == (d,)
    assert "2026-11-11" in teaching_dates(profiles["harvard.edu"], "W")
    assert "2026-11-11" not in teaching_dates(profiles["berkeley.edu"], "W")


def test_partial_day_and_independent_calendar_totals(profiles):
    p = profiles["cmu.edu"]
    assert [len(teaching_dates(p, day, start="09:00", end="09:50")) for day in "MTWRF"] == [13] * 5
    assert len(teaching_dates(p, "MTWRF", start="09:00", end="10:00", session="Mini-1")) == 34
    assert len(teaching_dates(p, "MTWRF", start="09:00", end="10:00", session="Mini-2")) == 31
    assert "2026-11-03" in teaching_dates(p, "T", start="17:30", end="18:30")
    assert "2026-11-03" not in teaching_dates(p, "T", start="16:30", end="18:30")
    for end, allowed in [("18:00", True), ("18:01", False)]:
        dates = teaching_dates(profiles["northwestern.edu"], "W", start="17:00", end=end)
        assert ("2026-11-25" in dates) == allowed
    assert len(teaching_dates(profiles["ucsd.edu"], "MTWRF")) == 49
    assert len(teaching_dates(profiles["unc.edu"], "MWF")) == 42
    assert len(teaching_dates(profiles["unc.edu"], "TR")) == 28


def test_missing_and_partial_ranges_do_not_auto_expand(profiles):
    with pytest.raises(ValueError):
        teaching_dates(profiles["uchicago.edu"], "MWF")
    with pytest.raises(ValueError):
        teaching_dates(profiles["jhu.edu"], "MWF", session="8-Week Fall Term 2")
    with pytest.raises(ValueError):
        teaching_dates(profiles["illinois.edu"], "TR", session="POT B")
    with pytest.raises(ValueError):
        teaching_dates(profiles["cornell.edu"], "TR", session="7 week 2", last="2026-12-04")
    assert set(teaching_dates(profiles["cornell.edu"], "MWF", session="7 week 1")).isdisjoint(
        teaching_dates(profiles["cornell.edu"], "MWF", session="7 week 2"))
    for kwargs in ({"days": "TT"}, {"days": "Th"}, {"days": ""}, {"days": "W", "start": "09:00"},
                   {"days": "M", "first": "2026-07-04"}, {"days": "F", "last": "2026-12-31"}):
        with pytest.raises(ValueError):
            teaching_dates(profiles["mit.edu"], **kwargs)


def test_provenance_and_calendar_tampering(profiles):
    for obj, key, value in [("windows", "start", "25:00"), ("breaks", "source", "missing"),
                            ("overrides", "date", "2026-09-07"), ("overrides", "follows", "MF")]:
        p = deepcopy(profiles["yale.edu"])
        p["calendar"][obj][0][key] = value
        with pytest.raises(ValueError):
            validate(p)
    for name in ("templates", "observed"):
        p = deepcopy(profiles["mit.edu"])
        p[name][0]["status"] = "confirmed"
        with pytest.raises(ValueError):
            validate(p)


def test_summary_export_shapes(profiles):
    sheets = dict(tables(profiles))
    assert len(sheets["逐校覆盖"]) == len(profiles) + 1
    assert len(sheets["每周时段"]) == 1 + sum(
        len(p["templates"]) + len(p["observed"]) for p in profiles.values())
    assert all(len(row) == len(rows[0]) for rows in sheets.values() for row in rows)


def test_workbook_round_trip(tmp_path, profiles):
    from university.reports import export_book
    export_book(tmp_path / "calendars.xlsx", tables(profiles))


def test_policy_windows_have_scoped_endpoints(profiles):
    p = profiles["cmu.edu"]
    assert not review_pattern(p, "RT", "15:30", "16:50")["weekly_overlaps"]
    assert not review_pattern(p, "M", "18:50", "19:40")["weekly_overlaps"]
    hit = review_pattern(p, "SF", "16:45", "18:00")["weekly_overlaps"]
    assert [(x["kind"], x["days"], x["start"], x["end"]) for x in hit] == [
        ("reserved", "F", "16:50", "18:00")]
    assert hit[0]["source"] in p["sources"]
    rice = review_pattern(profiles["rice.edu"], "MR", "11:48", "12:30")
    assert [(x["days"], x["end"]) for x in rice["weekly_overlaps"]] == [
        ("M", "11:50"), ("R", "12:05")]
    assert review_pattern(profiles["cornell.edu"], "U", "07:50", "08:00")["weekly_overlaps"]


def test_examples_do_not_imply_permission_or_completeness(profiles):
    p = profiles["yale.edu"]
    exact = review_pattern(p, "WM", "09:25", "10:15")
    assert exact["template_comparison"] == "exact"
    assert "1HTBA" in exact["matched_templates"][0]["label"]
    assert exact["permitted"] is None
    assert review_pattern(p, "WM", "09:25", "10:14")["template_comparison"] == "different"
    decoupled = deepcopy(p)
    decoupled["templates"] = []
    assert review_pattern(decoupled, "WM", "09:25", "10:15")["template_comparison"] == "unknown"
    assert not review_pattern(profiles["nd.edu"], "TR", "08:00", "09:15")["matched_templates"]
    assert review_pattern(profiles["nd.edu"], "MW", "08:00", "09:15")["matched_templates"]
    assert review_pattern(profiles["harvard.edu"], "TR", "09:45", "11:00")[
        "matched_templates"][0]["campus"] == "Allston"
    for e in ("23:61", "09:25", "09:24"):
        with pytest.raises(ValueError):
            review_pattern(p, "MW", "09:25", e)


def test_integrity_of_clock_evidence(profiles):
    assert all(p["rules"] for p in profiles.values())
    assert all(len(p["templates"]) == coverage(p)["template_slots"] for p in profiles.values())
    assert sum(r.get("conditional", False) for r in profiles["dartmouth.edu"]["observed"]) == 2
    p = deepcopy(profiles["usc.edu"])
    p["templates"].append(p["templates"][0])
    with pytest.raises(ValueError):
        validate(p)
    p = deepcopy(profiles["nd.edu"])
    next(r for r in p["rules"] if r.get("windows"))["windows"][0]["days"] = "XX"
    with pytest.raises(ValueError):
        validate(p)
    p = deepcopy(profiles["ufl.edu"])
    next(r for r in p["rules"] if r.get("paired_periods"))["paired_periods"][0]["T"] = [0]
    with pytest.raises(ValueError):
        validate(p)
