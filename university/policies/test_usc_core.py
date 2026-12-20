"""Second batch, 63 date panels. An EE 109 reservation is not a weekly test."""
from . import usc_dialogs, usc_cases


def test_core_session_coverage():
    summary = next(usc_dialogs.progress_rows("core"))["coverage"]
    assert summary["courses"] == {"ENGR 102": 20, "MATH 125": 35, "EE 109": 8}
    assert summary["sessions"] == {"001": 63} and summary["reference_checks"] == {"match": 63}
    assert summary["syllabus_panels"] == {"not_observed": 2, "fetch_error": 61}
    entries = {r["section"]: r for r in usc_dialogs.meetings("core")}
    assert len(entries) == 63
    assert sum(bool(v["calendar_dates"]) for v in entries.values()) == 62
    assert entries["28645"]["schedule"] == "" and entries["28645"]["calendar_dates"] is None
    assert all(r["course_links"] == ["MATH 108"] and r["link_logic"] is None for r in entries.values()
               if r["course"] == "MATH 125")


def test_reserved_versus_dated():
    quiz, = (r for r in usc_dialogs.meetings("core") if r["section"] == "30997")
    source, = (r for r in usc_cases.quiz_review() if r["section"] == "30997")
    assert len(quiz["calendar_dates"]) == source["registration_dates"] == 15
    assert source["use_confirmed_limited"] and source["evening_tests_found"] == 2
    assert source["documented_test_minutes"] == 175 and source["limited_reserved_minutes"] == 220
    assert source["actual_focus_minutes"] is quiz["actual_focus_minutes"] is None
