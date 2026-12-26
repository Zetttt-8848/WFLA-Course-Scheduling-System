from collections import Counter

import pytest

from . import berkeley_table44 as data


def test_public_pages_have_distinct_ids_but_sunday_records_have_no_teaching_slot():
    all_pages = dict(data._compare(data._load()))
    assert len(all_pages)==67
    assert all(r["term"]=="Fall 2026" for r in all_pages.values())
    placeholders = {r["ccn"]:r for r in data.registration_only()}
    assert {k:r["raw"]["start"] for k,r in placeholders.items()} == {"29605":"00:04","29606":"00:06"}
    assert all(r["usable_clock"] is r["physical_seats"] is None for r in placeholders.values())
    assert all(r["registration_total"]==621 and r["registration_limit"]==800 for r in placeholders.values())
    margin = {(r["component"],r["kind"]):(r["sections"],r["listed_limit"],r["registered"])
              for r in data.margins()}
    assert margin == {("LEC","timed"):(1,800,621),("DIS","timed"):(32,234,0),
                      ("LAB","timed"):(32,324,0),("DIS","registration"):(1,800,621),
                      ("LAB","registration"):(1,800,621)}


def test_mapped_periods_units_and_calendars():
    rows = list(data.meetings())
    assert len(rows) == len({r["ccn"] for r in rows}) == 161
    assert Counter(r["course"] for r in rows) == {data.CS:65,data.PHYS:32,"MATH 53":30,"MATH 54":34}
    assert {r["fixed_units"] for r in rows} == {4}
    assert {(r["first"],r["last"]) for r in rows} == {("2026-08-26","2026-12-11")}
    assert all(r["candidate_dates"] and "U" not in r["days"] and r["room_end"]>r["end"] for r in rows)
    assert sum(r["physical_room"] is None for r in rows) == 15
    for r in rows:
        assert not ({"2026-11-11","2026-11-27","2026-09-07"} & set(r["candidate_dates"]))
        if r["course"] == data.CS and r["component"]=="DIS":
            assert not any(data._week(d) in {"2026-08-24","2026-09-07","2026-11-23"}
                           for d in r["candidate_dates"])
        if r["course"] == data.CS and r["component"]=="LAB":
            assert max(r["candidate_dates"])<"2026-11-16"
    assert max(r["candidate_dates"][-1] for r in rows if r["ccn"]=="29179")=="2026-12-04"


def test_optional_grading_is_not_permission_and_checkoff_remains_unresolved():
    p = data.participation()
    assert not p["lecture_attendance_required"] and p["other_department_override"] is None
    assert p["full_mark_attendances_if_selected"] == {"DIS":10,"LAB":10}
    event = data.checkoff()
    assert event["first"]=="2026-11-30" and event["last"]=="2026-12-04"
    assert event["start"] is event["end"] is event["assigned_room"] is None
    assert event["assignment_required"] and not event["usual_ten_minute_delay"]
    completion = data.related()["completion_course"]
    assert (completion["ccn"],completion["units"])==("29974",1)
    assert not completion["exam_required"] and len(completion["engineering_substitution_permissions"])==2
    assert data.related()["laboratory_variant"]["in_eecs_fall_table"] is False
    assert next(data.progress_rows())["coverage"]["certified_registration"] is None


@pytest.mark.parametrize("field",["room","clock","limit","omit"])
def test_independent_snapshot_comparison(field):
    rows = data._load()
    r = rows[0]["row"]
    if field=="omit":
        rows.pop()
    elif field=="limit":
        r["limit"] += 1
    elif field=="clock":
        r["meetings"][0]["start"] += 5
    else:
        r["meetings"][0]["room"] = "unknown"
    with pytest.raises(ValueError):
        list(data._compare(rows))
