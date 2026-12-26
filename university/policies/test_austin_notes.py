"""Offline tests for the Austin note-to-component join."""
import os
import pytest

from . import austin_notes as notes


def test_course_clauses_without_permission_inference():
    raw = "C- meets with ABC 123, D E 303A (TOP- IC 42). Same as DEF 304. Concurrent enrollment."
    item = notes.annotation("00001", raw)
    assert item["links"] == [dict(kind="meets_with", course="ABC 123", topic=None),
                             dict(kind="meets_with", course="D E 303A", topic=42),
                             dict(kind="same_as", course="DEF 304", topic=None)]
    assert item["concurrent_notice"] and item["calendar"] is None
    assert notes.annotation("00001", "Course number. Prerequisite.") is None
    with pytest.raises(ValueError):
        notes.annotation("00001", "Same as OTHER TITLE.")


def test_date_parser():
    assert notes._date_list("August 23-25, September 4 and 5") == [
        "2026-08-23", "2026-08-24", "2026-08-25", "2026-09-04", "2026-09-05"]
    assert notes._calendar("00001", "Class meets Septem- ber 4- October 6.") == {
        "kind": "range", "first": "2026-09-04", "last": "2026-10-06"}
    assert notes._calendar("00002", "Class meets August 18-21 in Austin, Texas.")["last"] == "2026-08-21"
    assert notes._calendar("00003", "Exam October 1.") is None
    for item in ("August 31-29", "September 31", "8, 13", "October 3, 2"):
        with pytest.raises(ValueError):
            notes._date_list(item)


def test_pairs_require_reciprocity_and_overlap():
    def section(code, number, target):
        meeting = dict(days="M", start="08:00", end="09:00", room="1.001", building="ABC",
                       teachers=[], candidate_dates=["2026-08-24"], index=1)
        return dict(course=code, unique=number, meetings=[meeting],
                    note_links=[dict(course=target, kind="meets_with", topic=None)])
    first = section("ABC 301", "00001", "Z 314")
    second = section("Z 314", "00002", "ABC 301")
    assert list(notes.pairs([first, second])) == [
        dict(left="00001", right="00002", left_index=1, right_index=1, same_staff_label=False,
             same_candidate_dates=True, shared_capacity=None)]
    for field, value in (("candidate_dates", []), ("room", None), ("building", "DEF"), ("end", "10:00")):
        copy = dict(second, meetings=[{**second["meetings"][0], field: value}])
        assert not list(notes.pairs([first, copy]))
    second["note_links"] = []
    assert not list(notes.pairs([first, second]))


def test_note_manifest():
    s = notes.summary()
    assert s["mentions"] == {"same_as": 816, "meets_with": 1922}
    assert s["co_meetings_recovered"] == 5
    assert s["calendar_notes"] == dict(range=439, explicit_list=16, two_phases=4, date_only_hint=1)
    assert s["candidate_component_pairs"] == 4104
    assert s["matching_staff_labels"] == 3131
    assert next(notes.progress_rows())["evidence_type"] == "real_partial"


def test_full_join_if_local():
    pdf = os.environ.get("WFLA_AUSTIN_PRINT")
    path = os.environ.get("WFLA_AUSTIN_NOTES")
    if not (pdf and path):
        pytest.skip("Set WFLA_AUSTIN_PRINT and WFLA_AUSTIN_NOTES for approved local data")
    rows = notes.sections(pdf, path)
    assert len(rows) == 11659 and notes.statistics(rows) == notes.summary()
    by_id = {r["unique"]: r for r in rows}
    weekly = by_id["44180"]["meetings"][0]
    assert len(weekly["dates"]) == 14 and len(weekly["candidate_dates"]) == 10
    assert weekly["candidate_dates"][-1] == "2026-11-30"
    first, second = by_id["02595"]["extra_meetings"]
    assert first["days"] == "T" and first["room"] is None and first["teachers"] == []
    assert second["dates"] == ["2026-08-21", "2026-09-04"]
    assert by_id["02820"]["extra_meetings"][0]["start"] is None
    assert by_id["19105"]["meetings"][0]["note_start"] == "13:00"
    assert by_id["34420"]["meetings"][0]["candidate_dates"] is None
    assert by_id["08810"]["meets_with"] is False
    assert any(t["course"] == "P R 377K" for t in by_id["08810"]["note_links"])
