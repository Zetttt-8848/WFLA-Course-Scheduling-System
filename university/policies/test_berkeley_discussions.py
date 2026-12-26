from collections import Counter
import re

import pytest

from . import berkeley_discussions as data
from . import berkeley_discussions_source as source


def test_panels_are_exclusive_and_children_do_not_multiply_units_or_dates():
    rows = list(data.meetings())
    assert len({r["ccn"] for r in rows}) == len(rows) == 64
    assert len({r["physical_room"] for r in rows}) == 23
    assert all(r["nominal_ceiling"] and r["room_source"].startswith("https://") for r in rows)
    assert all(r["approved_room_capacity"] is r["actual_seats"] is r["student_eligibility"] is None for r in rows)
    opts = list(data.options())
    assert len(opts) == 60
    assert Counter(r["lecture_ccn"] for r in opts) == {"22301":11,"26344":17,"22384":20,"22385":12}
    assert len(list(data.options("MATH 53"))) == 28
    assert all(len(r["keys"]) == 2 and r["units"] == 4 and
               "/sections/associated/" in r["source"] for r in opts)
    assert {r["discussion_ccn"] for r in opts} == {r["ccn"] for r in rows if r["parent_ccn"]}
    assert {r["keys"] for r in opts if r["discussion_ccn"] in {"22360","22394"}} == {
        ("26344","22360"),("22384","22394")}
    assert all(r["first"] is r["last"] is None and r["days"] == "MWF" and r["room_end"].endswith(":00")
               for r in rows if r["parent_ccn"])
    with pytest.raises(ValueError):
        list(data.options("MATH 55"))


def test_snapshot_and_margins():
    rows = list(data.meetings())
    assert {r["ccn"]:(r["historical_limit"],r["section_limit"]) for r in rows
            if r["historical_limit"] not in (None,r["section_limit"])} == {
                "22384":(640,835),"22385":(480,479),"23485":(40,45),"25447":(40,45)}
    assert [(r["child_minus_parent"],r["if_all_in_person_bound"]) for r in data.balances()] == [
        (0,440),(12,668),(1,744),(1,479)]
    assert data.summary()["over_nominal"] == {"22384":91}
    assert data.summary()["panel_child_with_old_index"] == 12
    raw = data._load()
    for group in raw["parents"]:
        assert source.project(group["main"]) == group["main"]
        assert all(source.project(c) == c for c in group["children"])
        assert all(re.fullmatch("[a-f0-9]{64}",group[k]) for k in ("main_sha","panel_sha"))
    raw["parents"][1]["children"].append(raw["parents"][0]["children"][0])
    with pytest.raises(ValueError):
        list(data._panels(raw))


def test_finals_separate_from_lecture_and_changed_text_is_rejected():
    f = {r["ccn"]:r for r in data.finals()}
    assert len(list(data.fixed_exams())) == 8
    assert [f[k]["date"] for k in ("22301","26344")] == ["2026-12-16","2026-12-18"]
    assert f["22384"]["room_nominal"] == {"Wheeler 150":744,"Pimentel 1":527}
    assert f["22385"]["room_nominal"] == {"Dwinelle 155":481,"Birge 50":159}
    assert f["22385"]["room"] is f["22385"]["room_split"] is None
    assert f["22384"]["corroboration"] and f["22385"]["corroboration"]
    assert all(x["duration_minutes"] == 180 and x["exam_seating_capacity"] is None for x in f.values())
    with pytest.raises(ValueError):
        data._exam("MON, DECEMBER 18TH 07:00 pm - 10:00 pm Wheeler 150")
    with pytest.raises(ValueError):
        data._exam("FRI, DECEMBER 18TH 07:00 pm - 06:00 pm Wheeler 150")


def test_join_keeps_previous_rooms_and_does_not_copy_lecture_staff_to_discussions():
    r = list(data.enhanced())
    assert len(r) == 1240 and len({x["ccn"] for x in r if x["ccn"]}) == 1226
    sub = [x for x in r if x["course"] in data.COURSES]
    assert len(sub) == 64
    assert all(x["staff_keys"] and x["prior_source"] for x in sub if x["component"] == "LEC")
    assert all(not x["staff_keys"] and x["parent_ccn"] for x in sub if x["component"] == "DIS")
    assert next(data.progress_rows())["coverage"]["allocation"] is None
