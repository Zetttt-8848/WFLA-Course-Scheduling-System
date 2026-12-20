from copy import deepcopy

import pytest

from university.baseline.replay import population
from university.policies import coverage, load_profiles, progress_rows, teaching_dates, validate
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
