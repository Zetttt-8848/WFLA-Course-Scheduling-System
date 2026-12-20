import json
from pathlib import Path

import pytest

from . import usc_dialogs as d, usc_sessions


def test_cs_calendar_panels():
    rows = list(d.observations())
    assert len(rows) == len({r["section"] for r in rows}) == 47
    assert {r["session"] for r in rows} == {"001"}
    assert all(len(r["reference_fields"]) == 9 and r["reference_status"] == "match" for r in rows)
    assert all(r["calendar"]["change_to_pnp"] == "2026-09-11" and r["syllabus_panel_status"] == "fetch_error"
               for r in rows)
    summary = next(d.progress_rows())["coverage"]
    assert summary["fixed"] == 45 and summary["reference_checks"] == {"match": 47}
    rows = {r["section"]: r for r in d.meetings()}
    assert all(r["resource_verified"] is None and r["actual_focus_minutes"] is None and
               r["attendance_dates"] is None and r["link_logic"] is None for r in rows.values())
    assert rows["30121"]["course_links"] == ["CSCI 102", "CSCI 113"]
    assert rows["29953"]["course_links"] == rows["30121"]["course_links"]
    assert rows["30027"]["quiz_use"] == "unverified" and len(rows["30027"]["calendar_dates"]) == 15
    assert "2026-11-11" not in rows["30121"]["calendar_dates"]
    assert "2026-10-08" not in rows["29953"]["calendar_dates"]
    assert all(rows[k]["schedule"] == "TBA" and rows[k]["calendar_dates"] is None for k in ["30028", "30029"])


def test_cs_panel_replay_rejects_unknown_keys(tmp_path):
    source = json.loads(Path(d.__file__).with_name("usc-dialogs-cs.json").read_text("utf8"))
    for item in source["rows"]:
        f = tmp_path / (item["section"] + ".json")
        f.write_text(json.dumps(item), "utf8")
    assert source == d.build(tmp_path)
    f.write_text(json.dumps(dict(item, arbitrary="no")), "utf8")
    with pytest.raises(ValueError):
        d.build(tmp_path)
    f.write_text(json.dumps(dict(item, row=112)), "utf8")
    with pytest.raises(ValueError):
        d.build(tmp_path)
    f.unlink()
    with pytest.raises(FileNotFoundError):
        d.build(tmp_path)


def test_date_comparison_is_explicit():
    ref = {r["session"]: r for r in usc_sessions.sessions()}
    assert d._agreement({"session": "999"}, ref) == ("missing_in_pdf", [], [])
    assert d._agreement({"session": "001", "dates": {"first": "2026-08-25"}}, ref) == (
        "disagree", ["first"], ["first"])
    assert d._agreement({"session": "001", "dates": {"first": "2026-08-24"}}, ref) == (
        "partial", ["first"], [])
