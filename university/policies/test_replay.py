import pytest

from university.policies import load_profiles
from university.policies.replay import check_row, check_snapshot, tables


def test_baseline_replay(tmp_path):
    from university.reports import export_book
    summaries, rows = check_snapshot()
    assert len(rows) == sum(r["meeting_rows"] for r in summaries) == 1483
    assert sum(r["rows_with_calendar"] for r in summaries) == 1218
    assert sum(r["rows_missing_time"] for r in summaries) == 116
    assert sum(r["timed_missing_dates"] for r in summaries) == 149
    for r in summaries:
        assert r["meeting_rows"] == (r["rows_with_calendar"] + r["timed_missing_dates"] +
                                     r["rows_missing_time"] + r["bounds_not_verified"])
        if r["school_id"] in {"nyu.edu", "wfu.edu"}:
            assert r["removed"] is None and r["calendar_occurrences"] is None
        else:
            assert r["calendar_occurrences"] == r["plain_occurrences"] + r["added"] - r["removed"]
    cornell = next(x for x in rows if x["school_id"] == "cornell.edu" and x["ref"] == "17236")
    assert (cornell["plain"], cornell["calendar"]) == (30, 28)
    assert cornell["removed"] == ["2026-10-13", "2026-11-26"]
    illinois = next(x for x in rows if x["school_id"] == "illinois.edu" and x["ref"] == "71813")
    assert (illinois["plain"], illinois["calendar"]) == (47, 43)
    assert illinois["removed"] == ["2026-09-07", "2026-11-23", "2026-11-25", "2026-11-27"]
    sheets = tables(summaries, rows)
    assert all(len(row) == len(s[0]) for s in sheets.values() for row in s)
    export_book(tmp_path / "replay.xlsx", sheets)


def test_no_imputation_and_swapped_dates():
    p = load_profiles()["upenn.edu"]
    # Deliberate synthetic section for the two days following the Thanksgiving-week switch.
    row = {"subject": "TEST", "ref": "1", "index": 1, "complete": False,
           "course": "TEST 1", "section": "A", "type": "test", "days": "R",
           "start": "10:15", "end": "11:15", "first": "2026-11-23", "last": "2026-11-27",
           "url": None}
    checked = check_row(p, row)
    assert checked["added"] == ["2026-11-24"]
    assert checked["removed"] == ["2026-11-26"]
    assert check_row(p, dict(row, days="W"))["status"] == "empty"
    assert check_row(p, dict(row, first=None))["calendar"] is None
    assert check_row(p, dict(row, start=None))["plain"] is None
    assert check_row(p, dict(row, last="2026-12-31"))["status"] == "bounds_not_verified"
    with pytest.raises(ValueError):
        check_snapshot({"schools": [{"id": 1, "domain": "upenn.edu"}],
                        "detail": [dict(row, id=1), dict(row, id=1)]})
