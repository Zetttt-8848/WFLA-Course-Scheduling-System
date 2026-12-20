from collections import Counter

from .usc_cases import components, deadlines, events, metadata, progress_rows, quiz_review


def test_course_set_is_same_registered_components_and_not_additive():
    facts = next(progress_rows())["coverage"]
    assert facts["component_types"] == {"Lecture": 6, "Lab": 26, "Quiz": 4}
    assert (facts["sections"], facts["room_references"], facts["room_with_nominal_capacity"]) == (36, 10, 5)
    rows = {r["section"]: r for r in components()}
    assert len(rows) == 36
    assert (rows["29918"]["room"], rows["30235"]["room"]) == ("GFS 106", "HAR 101")
    assert rows["29934"]["room"] == "SAL 101" and rows["29934"]["room_capacity"] == 263
    assert rows["29934"]["section_max"] == 220
    assert rows["31009"]["room"] == "THH 301" and rows["30777"]["room"] == "SOS B46"
    assert rows["30744"]["room"] == "VHE 205" and rows["30744"]["room_capacity"] is None
    assert rows["29903"]["room"] is None
    assert all(r["room_service"] is None and r["seat_available"] is None for r in rows.values())


def test_documented_dates_vs_calendar_candidates():
    rows = {r["section"]: r for r in components()}
    lab = rows["30103"]
    assert len(lab["dates"]) == 12 and lab["remote_dates"] == ["2026-08-28"]
    assert set(lab["calendar_dates"]) == set(lab["dates"] + lab["remote_dates"])
    assert lab["date_basis"] == "course_lab_dates" and lab["candidate_dates"] is None
    assert len(rows["29903"]["candidate_dates"]) == metadata()["courses"]["CSCI 104"]["lecture_count"]
    assert rows["29903"]["dates"] is None
    assert "2026-10-07" not in rows["30745"]["candidate_dates"]  # source week 7 blank, not verified
    assert "2026-10-07" in rows["30745"]["calendar_dates"]
    assert rows["30024"]["dates"] is rows["30024"]["candidate_dates"] is None
    assert rows["30997"]["dates"] == ["2026-09-29", "2026-10-27"]


def test_registration_window_not_examination_duration():
    quiz = {r["course"]: r for r in quiz_review()}
    assert quiz["EE 109"]["weekly_projection_minutes"] == 1650
    assert quiz["EE 109"]["limited_reserved_minutes"] == 220
    assert quiz["EE 109"]["documented_test_minutes"] == 175
    for k in ("CSCI 102", "CSCI 103", "CSCI 104"):
        assert quiz[k]["limited_reserved_minutes"] is None and quiz[k]["actual_focus_minutes"] is None
    assert quiz["CSCI 102"]["documented_test_minutes"] == 90
    assert quiz["CSCI 103"]["evening_tests_found"] == 0 and quiz["CSCI 103"]["documented_test_minutes"] is None
    assert quiz["CSCI 104"]["outside_window_count"] == 4
    all_tests = list(events())
    assert Counter(e["kind"] for e in all_tests) == {"lecture": 5, "quiz": 7, "final": 4}
    assert sum(e["in_class"] and e["course"] == "CSCI 103" for e in all_tests) == 4
    conflict, = [e for e in all_tests if e["warning"] == "duration_longer_than_lecture"]
    assert conflict["duration_minutes"] == 110 and conflict["date"] == "2026-10-15"
    assert all(e["attendance_verified"] is None for e in all_tests)
    assert sum(e["kind"] == "final" and e["date"] == "2026-12-12" and e["start"] == "11:00" for e in all_tests) == 3


def test_deadlines_unresolved_effort():
    due = list(deadlines())
    assert len(due) == 10 and all(d["time"] == "23:59" and d["work_minutes"] is None for d in due)
    assert {d["key"] for d in due if d["date"] == "2026-11-30"} == {"PR4", "HW5"}
