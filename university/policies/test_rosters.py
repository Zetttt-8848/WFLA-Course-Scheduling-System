"""Offline checks. Never invoke a solver or consult enrollment outcomes to tune a model."""
from collections import Counter, defaultdict
from hashlib import sha256
import json

import pytest

from . import columbia, cornell, rosters
from .extract_rosters import _bulletin, _roster


def test_cornell_scope_and_split():
    info = rosters.metadata("cornell.edu")
    assert len(info["sources"]) == 176
    rows = list(rosters.meetings("cornell.edu"))
    assert {r["source_key"] for r in rows} == set(info["sources"])
    assert all(r["room_id"] is r["location_id"] is r["enrollment_denominator"] is None for r in rows)
    assert any(r["campus"] == "MAIN" and r["location"] != "ITH" for r in rows)
    assert all((r["career"] == "UG") == (r["ug_target"] == "undergraduate") for r in rows)
    sections = [r for r in rows if r["course"] == "CS 1110" and r["ref"] == "17236"]
    assert len(sections) == 1
    s = sections[0]
    assert (s["days"], s["start"], s["end"]) == ("TR", "09:05", "09:55")
    assert s["first"] == "2026-08-24" and s["last"] == "2026-12-07"
    assert s["section_last"] == s["session_last"] == "2026-12-19"
    assert s["required"] == ["LEC", "DIS"]
    assert any(r["group_id"] == s["group_id"] and r["type"] == "DIS" for r in rows)
    assert any(r["clock_status"] == "unknown" and r["days"] for r in rows)
    assert any("U" in (r["days"] or "") for r in rows)


def test_columbia_preserves_meetings_and_aggregate_scope():
    info = rosters.metadata("columbia.edu")
    assert len(info["sources"]) == 59 and "search" not in info["sources"]
    families, seen = defaultdict(list), set()
    max_n = Counter()
    for r in rosters.meetings("columbia.edu"):
        assert not (r["first"] or r["last"] or r["date_basis"] or r["campus"])
        assert "numerator" not in r
        assert bool(r["ug_target"]) == (r["prefix"] in ("UN", "GU"))
        assert all(k in info["sources"] for k in r["alternate_sources"])
        families[r["ref"]].append(r)
        if r["ref"] not in seen:
            max_n[r["source_key"]] += 1
        seen.add(r["ref"])
    assert {r["days"] for r in families["10501"]} == {"W", "M"}
    assert {r["enrollment_denominator"] for r in families["10501"]} == {14}
    assert any(r["alternate_sources"] for rows in families.values() for r in rows)
    assert any(r["room_id"] == "pupin | 428" for rows in families.values() for r in rows)
    assert not any("Flr" in (r["building"] or "") for rows in families.values() for r in rows)
    totals = list(rosters.page_totals())
    assert totals and all(t["numerator"] >= 10 and 10 <= t["calls"] <= max_n[t["source_key"]]
                          for t in totals)


def test_cornell_redaction_and_sunday():
    meeting = dict(classMtgNbr=1, pattern="SSu", timeStart="12:00PM", timeEnd="01:00PM",
                   startDt="09/05/2026", endDt="09/06/2026", instructors=["PRIVATE"])
    section = dict(ssrComponent="LAB", section="001", classNbr=10, campus="MAIN",
                   location="ITH", startDt="09/01/2026", endDt="09/10/2026", addConsent="D",
                   isComponentGraded=False, instructionMode="P", openStatus="C", notes=["PRIVATE"],
                   meetings=[meeting])
    group = dict(unitsMinimum=1.0, unitsMaximum=2.0, componentsOptional=[],
                 componentsRequired=["LAB"], sessionCode="1", sessionBeginDt="08/24/2026",
                 sessionEndDt="12/19/2026", simpleCombinations=[], classSections=[section])
    course = dict(subject="XX", catalogNbr="101", crseId=1, crseOfferNbr=2,
                  acadCareer="GR", acadGroup="X", catalogPrereq="PRIVATE", enrollGroups=[group])
    data = cornell.strip_records([course])
    assert "PRIVATE" not in json.dumps(data)
    r, = list(_roster("XX", data))
    assert r["days"] == "SU" and r["career"] == "GR" and r["section_credits"] is None
    assert r["course_flags"] == ["catalogPrereq"] and r["section_flags"] == ["notes"]


def test_columbia_disclosure_floor_and_non_fall_guard():
    bs4 = pytest.importorskip("bs4")
    heading = "<tr>" + "".join(f"<th>{k}</th>" for k in
                               ("Course Number", "Section/Call Number", "Times/Location",
                                "Instructor", "Points", "Enrollment")) + "</tr>"

    def page(n):
        rows = "".join(f"<tr><td>TEST 1000</td><td>001/{i:05d}</td><td>T Th 1:10pm "
                       "- 2:25pm<br>Room TBA</td><td>PRIVATE</td><td>1</td><td>3/5</td></tr>"
                       for i in range(n))
        table = ("<table class=scheduletbl><tr><td class=unifyTerm>Fall 2026: TEST UN1000</td></tr>"
                 + heading + rows + "<tr><td class=unifyTerm>Spring 2027: TEST UN1000</td></tr>"
                 + heading + rows + "</table>")
        return bs4.BeautifulSoup(table, "html.parser")

    facts, agg = columbia.sections(page(10))
    assert agg == {"calls": 10, "numerator": 30, "denominator": 50}
    assert len(facts) == 10 and "PRIVATE" not in json.dumps(facts)
    assert columbia.sections(page(10), {"00000"})[1] is None
    assert columbia.sections(page(9))[1] is None
    rows = list(_bulletin({"A": facts, "B": facts}))
    assert len(rows) == 10 and all(r["alternate_sources"] == ["B"] for r in rows)
    assert all(r["room"] is r["building"] is None and r["days"] == "TR" for r in rows)


def test_source_integrity_and_total_consistency():
    for school in ("cornell.edu", "columbia.edu"):
        info = rosters.metadata(school)
        stats = rosters.summarize(school)
        assert stats["official_total_ug_sections"] is stats["availability_verified"] is None
        assert stats["meeting_rows"] == sum(p["records"] for p in info["parts"])
        assert stats["dated_timed_rows"] <= stats["timed_rows"] <= stats["meeting_rows"]
        assert 0 < stats["complete_timed_sections"] < stats["section_keys"]
        for p in info["parts"]:
            raw = (rosters.DATA / school / p["name"]).read_bytes()
            assert len(raw) < 800 * 1024
            assert sha256(raw.replace(b"\r\n", b"\n")).hexdigest() == p["sha256"]
            assert b"@" not in raw
        assert all(len(src["sha256"]) == 64 and src["retrieved"].endswith("+00:00")
                   for src in info["sources"].values())
