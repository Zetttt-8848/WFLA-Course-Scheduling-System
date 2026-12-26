import pytest

from . import berkeley_additions as extra, berkeley_alternative as data


def test_observed_child_panel_and_dated_independent_labs():
    rows = {r["ccn"]:r for r in data.meetings()}
    assert len(rows)==7 and {k for k,r in rows.items() if r["parent_ccn"]=="23581"}=={"23587","23588"}
    assert all(r["candidate_dates"] and r["first"]=="2026-08-26" and r["last"]=="2026-12-11"
               for r in rows.values())
    assert all(r["parent_ccn"] is None and r["room"]=="Birge 31" and r["nominal_ceiling"] is None
               for r in rows.values() if r["course"]==data.BL)
    assert rows["29454"]["section_limit"]==rows["29454"]["nominal_ceiling"]==160
    assert len(list(data.enhanced()))==1247
    assert len(list(data.teaching()))==168
    raw = extra.load(data.FILE,data.DIGEST)
    next(r for r in raw if r.get("linked"))["linked"][0]["limit"] += 1
    with pytest.raises(ValueError):
        extra.index(raw)


def test_paths_keep_original_missing_flags_and_count_course_units_once():
    options = list(data.physics_options())
    assert len(options)==6
    assert [(r["discussion_ccn"],r["lab_ccn"]) for r in options if r["weekly_overlap"]]==[("23588","23584")]
    assert {r["lab_ccn"] for r in options if r["clashes_with_matsci_45"]}=={"23584"}
    assert all(r["units"]==5 and r["lab_compulsorily_linked_by_sis"] is None for r in options)
    assert [r["lab_limit_sum"] for r in data.lab_bounds()]==[48,72]
    paths = list(data.plans())
    assert [(r["table"],r["alternative"],r["projected_units"]) for r in paths]==[
        (40,1,15),(40,2,16),(44,1,16),(44,2,17)]
    assert paths[-1]["prior_missing"]==[data.B,data.BL] and paths[-1]["known_units"]==12
    assert all(not r["current_missing_course_codes"] and r["actual_units"] is None for r in paths)


def test_final_and_teaching_clock_separation():
    exams = {e["ccn"]:e for e in data.finals()}
    assert exams["29454"]["room"]=="Latimer 120"
    assert exams["23581"]["start"]=="19:00" and exams["23581"]["date"]=="2026-12-17"
    assert data.rules()[data.BL]["assessment"]=="alternative_final" and len(exams)==2
    flags = {r["keys"]:r for r in data.cross_checks()}
    assert flags["23588","22385"]["start"]=="10:00"
    assert flags["23587","26344"]["end"]=="17:00"
    assert next(data.progress_rows())["coverage"]["guaranteed_capacity"] is None
