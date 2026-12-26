import pytest

from . import berkeley_math_dates as data


def test_panel_join_and_date_exclusions():
    rows = list(data.meetings())
    assert len(rows) == 64
    assert {(r["first"],r["last"]) for r in rows} == {("2026-08-26","2026-12-11")}
    assert {len(r["candidate_dates"]) for r in rows} == {28,37,40}
    v = next(r for r in rows if r["ccn"] == "22394")
    assert v["candidate_dates"][0] == "2026-08-28"
    assert v["candidate_dates"][-1] == "2026-12-04"
    assert "2026-11-11" not in v["regular_dates"]
    assert set(v["regular_dates"]) - set(v["candidate_dates"]) == {
        "2026-08-26","2026-09-30","2026-11-04"}
    assert v["date_source"] != v["panel_url"]
    assert v["observed_attendance"] is v["room_bookings_verified"] is None
    assert len([r for r in data.enhanced() if r.get("date_source")]) == 64


def test_quiz_windows_not_new_classes():
    report = next(data.progress_rows())["coverage"]
    assert report["candidates_by_course"] == {"MATH 53":1176,"MATH 54":1264}
    assert report["candidate_dates_before_exclusions"] == 2536
    assert report["candidate_dates_after_exclusions"] == 2440
    assert report["discussion_quiz_dates"] == 10 and report["quiz_placements"] == 320
    q = list(data.quizzes())
    assert len({(r["ccn"],r["date"]) for r in q}) == len(q)
    assert all(r["start"] is r["end"] is None and r["nominal_minutes"] == 15 and
               not r["additional_slot"] and r["window_start"] < r["window_end"] for r in q)


@pytest.mark.parametrize("kind",["limit","day","incomplete"])
def test_fail_closed(kind):
    records = data._load()
    if kind == "limit":
        records[0]["row"]["limit"] += 1
    elif kind == "day":
        records[0]["row"]["meetings"][0]["days"] = "M"
    else:
        records.pop()
    with pytest.raises(ValueError):
        list(data._compare(records))
