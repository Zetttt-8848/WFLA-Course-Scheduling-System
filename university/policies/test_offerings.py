from collections import Counter
import shutil
from xml.etree import ElementTree as ET

import pytest

from university.baseline.replay import payload
from university.policies import offerings as api
from university.policies.extract_public import illinois_rows, reduce_xml

IL = "illinois.edu"
CAL = "caltech.edu"


def test_top_level_scope_and_integrity():
    meta = api.metadata(IL)
    assert meta["missing_subjects"] == []
    assert sum(k.startswith("api-") for k in meta["sources"]) == meta["published_subjects"] == 186
    stats = api.summarize(IL)
    assert stats["room_records"] == stats["with_capacity"] == 309
    assert stats["courses"] == 4441
    assert stats["section_keys"] == 12826
    assert stats["meeting_rows"] == 13627
    assert stats["timed_rows"] == 10450
    assert stats["dated_timed_rows"] == 10298
    assert stats["complete_dated_room_sections"] == 3904
    assert stats["explicit_ug_credit_courses"] == 1090
    assert stats["official_total_ug_sections"] is stats["availability_verified"] is None
    for school in api.school_ids():
        assert all(f.stat().st_size <= 800 * 1024 for f in (api.DATA / school).glob("*"))
        assert all(s["url"].startswith("https://") and s["scope"] and s["edition"]
                   for s in api.metadata(school)["sources"].values())


def test_match_all_825_previous_illinois_rows():
    baseline = [r for r in payload()["detail"] if r["id"] == 39]
    current = {(r["subject"], r["ref"], r["index"]): r for r in api.meetings(IL)}
    assert len(baseline) == 825
    for row in baseline:
        entry = current[row["subject"], row["ref"], row["index"]]
        for field in ("course", "section", "days", "start", "end", "first", "last"):
            assert (row[field] or None) == entry[field]


def test_evidence_at_each_level():
    rooms = {r["room_id"]: r for r in api.rooms(IL)}
    course = {r["course"]: r for r in api.course_facts(IL)}
    rows = list(api.meetings(IL))
    assert Counter(r["clock_status"] for r in rows) == {"fixed": 10450, "arranged": 3176, "unknown": 1}
    assert len({r["ref"] for r in rows}) == 12826
    assert all("instructor" not in r for r in rows)
    assert sum(r["date_basis"] == "meeting" for r in rows) == 607
    assert course["CS 411"]["undergraduate_hours"] == ["3"]
    assert course["CS 411"]["graduate_hours"] == ["3 or 4"]
    assert course["CS 107"]["undergraduate_hours"] is None
    assert course["CS 107"]["cross_list"] == ["IS 107", "STAT 107"]
    assert course["CS 101"]["components"] == [["lab-discussion", "lecture"]]
    r = next(r for r in rows if r["ref"] == "30094")
    assert r["room_id"] == api.room_key("CAMPUS    Instructional Facility", "3039")
    assert rooms[r["room_id"]]["capacity"] == 300
    linked = next(r for r in rows if r["ref"] == "34509")
    assert linked["co_requests"] == [{"course": "MATH 199", "ref": "22231"}]
    assert api.room_key(None, "3039") is None
    assert api.room_key("Armory", "001") != api.room_key("Armory", "1")
    assert any(r["room_id"] is None and r["location_id"] is not None for r in rows)


def test_pdf_deduplication_and_split_pages():
    stats = api.summarize(CAL)
    assert (stats["courses"], stats["section_keys"], stats["meeting_rows"]) == (459, 2621, 2748)
    assert sum(api.metadata(CAL)["omitted"].values()) + stats["meeting_rows"] == 2908
    assert stats["dated_timed_rows"] == 0
    assert stats["explicit_ug_credit_courses"] is None
    rows = list(api.meetings(CAL))
    assert Counter(r["clock_status"] for r in rows) == {
        "fixed": 481, "arranged": 2223, "organizational": 44}
    assert [r["days"] for r in rows if r["ref"] == "Ma 001A-01"] == ["MWF", "R", "T"]
    assert [r["source_key"] for r in rows if r["ref"] == "CS 001-03"] == ["p48", "p49"]
    assert [r["clock_status"] for r in rows if r["ref"] == "Ph 003-02"] == ["organizational", "fixed"]
    assert all(r["first"] is r["last"] is None for r in rows)


def test_reducer_drops_prose_and_keeps_meeting_date_override():
    blob = b"""<subject id="TEST"><contactName>OMIT</contactName><cascadingCourses>
    <cascadingCourse id="TEST 101"><description>OMIT</description>
    <courseSectionInformation>Same as DEMO 111. 3 undergraduate hours. No graduate credit.</courseSectionInformation>
    <detailedSections><detailedSection id="12345"><sectionText>OMIT</sectionText>
    <sectionNotes>Restricted to Undergraduate - Urbana-Champaign.</sectionNotes>
    <startDate>08-24-26Z</startDate><endDate>12-09-26Z</endDate>
    <meetings><meeting id="0"><instructors>OMIT</instructors><type code="LEC">Lecture</type>
    <daysOfTheWeek> W </daysOfTheWeek><start>12:00PM</start><end>12:50PM</end>
    <meetingDateRange>09/09/26</meetingDateRange></meeting></meetings>
    </detailedSection></detailedSections></cascadingCourse></cascadingCourses></subject>"""
    stripped = reduce_xml(blob)
    assert b"OMIT" not in stripped
    raw = dict(illinois_rows(ET.fromstring(stripped)))
    assert raw["courses"]["undergraduate_hours"] == ["3"]
    assert raw["courses"]["graduate_hours"] is None
    assert "no_graduate_credit" in raw["courses"]["course_flags"]
    assert "ug_restricted" in raw["meetings"]["section_flags"]
    assert raw["meetings"]["start"] == "12:00"
    assert raw["meetings"]["first"] == raw["meetings"]["last"] == "2026-09-09"


def test_hash_checked_across_windows_checkouts(tmp_path, monkeypatch):
    folder = tmp_path / CAL
    shutil.copytree(api.DATA / CAL, folder)
    monkeypatch.setattr(api, "DATA", tmp_path)
    filename = folder / "rooms-001.jsonl"
    original = filename.read_bytes().replace(b"\r\n", b"\n")
    filename.write_bytes(original.replace(b"\n", b"\r\n"))
    assert len(list(api.rooms(CAL))) == 20
    filename.write_bytes(original + b"\n")
    with pytest.raises(ValueError, match="Changed snapshot"):
        list(api.rooms(CAL))
