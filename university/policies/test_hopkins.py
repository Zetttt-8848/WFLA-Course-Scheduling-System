"""Offline tests, plus optional end-to-end checks against an operator's local projection."""
from copy import deepcopy
import json
import os

import pytest

from . import hopkins as h, hopkins_cs


def _fixture(folder):
    """Small invented records exercise shape and fail-closed behavior, not enrollment outcomes."""
    for key,level in h.LEVELS.items():
        sample = dict(course="AS.000.001" if key=="lower" else "AS.000.002", section="01",school=h.SCHOOLS[0],
                      departments=["AS Example","EN Example"],location="Homewood Campus",
                      method="In-person",credits="3.00",limit=20,status=None,
                      schedule=[dict(first="08-31-2026",last="12-11-2026",days=day,
                                     start="10:30 AM",end="11:45 AM",component=part,tba=False,extra=False)
                                for day,part in (("TTh","Lecture"),("F","Discussion Section"))],
                      flags=["restricted"],display_schedule=True,heading_clocks=2)
        page = dict(level=level,number=1,total=1,first=1,last=1,term="Fall 2026",rows=[sample],
                    retrieved="2026-12-26T00:00:00.000Z",source=h._source(level,1))
        (folder/f"{key}-001.json").write_text(json.dumps(page),"utf-8")


def test_local_replay_keeps_atomic_schedule_and_holidays(tmp_path):
    _fixture(tmp_path)
    rows = list(h.sections(tmp_path))
    assert len(rows) == 2
    assert all(r["fixed"] and r["dates_projected"] and not r["review_fields"] for r in rows)
    assert all(r["section_max"] == 20 and len(r["intervals"]) == 2 for r in rows)
    slots = list(h.meetings(tmp_path))
    assert len(slots) == 4 and all(r["interval_count"]==2 for r in slots)
    assert {r["days"] for r in slots} == {"TR","F"}
    for r in slots:
        assert not set(r["calendar_dates"]).intersection(["2026-10-22","2026-10-23","2026-11-24","2026-11-27"])
        assert r["room"] is r["seat_available"] is r["registration_verified"] is None
    audit = h.summary(tmp_path)
    assert audit["totals"]["multi_department"] == 2
    assert sum(item["sections"] for item in audit["breakdown"]["departments"].values()) == 4
    assert not any(audit["matches_earlier_facets"].values())


def test_reject_duplicate_unknown_fields_and_incomplete_pages(tmp_path):
    _fixture(tmp_path)
    f = tmp_path/"upper-001.json"
    original = json.loads(f.read_text("utf8"))
    for name,value in (("term","Fall 2025"),("level",h.LEVELS["lower"]),("total",2),("last",2),("number",2),
                       ("source","https://courses.jhu.edu/")):
        f.write_text(json.dumps(dict(original,**{name:value})),"utf8")
        with pytest.raises(ValueError):
            list(h.sections(tmp_path))
    for name,value in (("course","AS.000.001"),("unexpected","x"),("limit",-1),("flags",["unknown"])):
        obj = deepcopy(original)
        obj["rows"][0][name] = value
        f.write_text(json.dumps(obj),"utf8")
        with pytest.raises(ValueError):
            list(h.sections(tmp_path))


def test_peabody_windows_and_unknown_days(tmp_path):
    _fixture(tmp_path)
    f = tmp_path/"upper-001.json"
    obj = json.loads(f.read_text("utf8"))
    row = obj["rows"][0]
    row.update(school="The Peabody Institute",location="Peabody",subterm="PY Fall 2026")
    for m in row["schedule"]:
        m["last"] = "12-19-2026"
    row["schedule"][0]["days"] = "M"
    f.write_text(json.dumps(obj),"utf8")
    a = list(h.sections(tmp_path))[1]["intervals"][0]
    assert "2026-12-07" in a["calendar_dates"] and "2026-12-14" not in a["calendar_dates"]
    assert "2026-09-07" not in a["calendar_dates"] and a["makeup_to_check"] == ["2026-12-14"]
    row["schedule"][0]["days"] = "S"
    f.write_text(json.dumps(obj),"utf8")
    r = list(h.sections(tmp_path))[1]
    assert not r["fixed"] and not r["dates_projected"]
    assert r["intervals"][0]["published_days"]=="S" and r["intervals"][0]["days"] is None


def test_aggregate_balances_and_source_counts():
    report = h.summary()
    facets = report["prior_facet_observation"]
    assert sum(facets["counts"].values()) == facets["all_rows"] == 10150
    assert len(report["pages"]) == 86 and all(report["matches_earlier_facets"].values())
    for key,level in h.LEVELS.items():
        pages = [p for p in report["pages"] if p["level"] == key]
        rows = [i for p in pages for i in range(p["first"],p["last"]+1)]
        assert rows == list(range(1,facets["counts"][level]+1))
    counts = report["totals"]
    assert counts["sections"] == report["source_rows"] == 2529
    assert counts["courses"] == 1312 and counts["explicit_limits"] == 2522
    assert counts["fixed"] == 1903 and counts["projected"] == 1807
    assert counts["known_canceled"] == 8 and report["excluding_known_canceled"]["sections"] == 2521
    assert counts["schedule_lines"] == sum(report["components"].values()) == 3006
    for field in ("level","school","location","subterm","method"):
        assert sum(v["sections"] for v in report["breakdown"][field].values()) == 2529
    assert report["math_check"]["same_code_section"] == report["math_check"]["same_public_limit"] == 93
    assert report["math_check"]["both_timed"] == report["math_check"]["identical_weekly_sets"] == 70
    assert report["actual_availability"] is report["student_demand"] is None
    assert next(h.progress_rows())["coverage"] == counts


def test_checked_department_flags_and_operator_projection():
    cards = list(hopkins_cs.facts())
    sample = [dict(r, intervals=deepcopy(r["intervals"]),status=None,section_max=r["search_limit"],
                   dates_projected=True) for r in cards]
    h._reference(sample)
    assert sum(r["review_fields"] == ["struck_in_department"] for r in sample) == 1
    assert sum(r["review_fields"] == ["disputed_limit"] for r in sample) == 2
    folder = os.environ.get("WFLA_JHU_OBSERVATIONS")
    if folder:
        report = h.summary(folder)
        rows = list(h.sections(folder,include_canceled=True))
        assert report["totals"] == h.summary()["totals"]
        assert len(rows) == len({(r["course"],r["section"]) for r in rows}) == 2529
        assert hopkins_cs.compare(rows) == hopkins_cs.summary()
        assert all("reported_canceled" in r["review_fields"] for r in rows if r["known_canceled"])
        assert sum(r["known_canceled"] is True for r in rows) == 8
        assert sum(r["clock_count_mismatch"] for r in rows) == 2
        assert all(r["seat_available"] is r["authorized_links"] is r["room"] is None for r in rows)
