from collections import Counter

import pytest

from . import berkeley_engineering as p


def test_enrollment_is_not_teaching():
    raw = p.extra.load(p.FILE,p.DIGEST)
    reg = {r["ccn"]:r for r in p.registration()}
    timed = {r["ccn"]:r for r in p.meetings()}
    assert len(reg)==30 and len(timed)==28
    assert set(reg)-set(timed)=={"33400","33401"}
    assert {k for k,r in reg.items() if r["initial_registration_key"]}=={"29725","33400","33401"}
    assert all(reg[k]["section_limit"]==288 and not reg[k]["teaching_clock"] for k in p.PLACEHOLDERS)
    assert [v["section"] for v in timed.values() if v["conflict_enrollment_notice"]]==[
        "101D","102D","103D","104D","105D","106D","107D"]
    assert all(v["teaching_conflict_waived"] is None for v in timed.values())
    assert sum(r["nominal_ceiling"] is not None for r in timed.values())==14
    assert timed["29779"]["nominal_ceiling"]==49
    assert timed["29776"]["nominal_ceiling"]==46<timed["29776"]["section_limit"]
    raw[0]["row"]["meetings"] = []
    with pytest.raises(ValueError,match="placeholder"):
        p.checked(raw,p.PLACEHOLDERS)


def test_refresh_does_not_duplicate_or_silently_change_match():
    before = next(r for r in p.prev.enhanced() if r["ccn"]=="29725")
    rows = list(p.enhanced())
    assert len(rows)==1286
    lec, = [r for r in rows if r["ccn"]=="29725"]
    assert lec["staff_keys"]==before["staff_keys"] and lec["source"]==before["source"]
    assert lec["pool"]=="eecs" and lec["section_limit"]==288 and lec["candidate_dates"]
    assert before.get("section_limit") is None
    assert {k for v in p.prev.project(rows) for k in v["projected_missing"]}=={"PHYSICS 12"}
    with pytest.raises(ValueError,match="changed department"):
        list(p.refresh([before],[dict(lec,days="MWF")]))


def test_teaching_intersections_and_conditional_bounds():
    options = list(p.attendance_candidates())
    assert Counter(r["course"] for r in options)=={p.EE:32,p.E7:48}
    assert all(r["explicit_dis_to_lab_link"] is r["authorized_pair"] is None for r in options)
    candidates = list(p.table45_candidates())
    assert len(candidates)==96
    ok = [v for v in candidates if v["clock_and_positive_limits_only"]]
    assert len(ok)==12 and {r["keys"][-1] for r in ok}=={"29764","29766"}
    assert all(set(p.PLACEHOLDERS).isdisjoint(r["keys"]) for r in candidates)
    assert {r["keys"] for r in p.cory_overlaps()}=={("29766","29197"),("29768","30090")}
    assert p.cory()["permission_for_co_use"] is p.cory()["nominal_seating"] is None
    a,b = p.lab_sensitivity()
    assert a["conditional_lab_limit"]==48 and b["conditional_lab_limit"]==24
    assert a["assignment_verified"] is b["room_permission"] is None


def test_exams_and_hours():
    assert {r["date"] for r in p.midterms()}=={"2026-09-29","2026-11-03"}
    assert all(r["start"]=="19:00" and r["end"]=="21:00" and r["room"] is None for r in p.midterms())
    assert {(r["course"],r["date"],r["start"]) for r in p.finals()}=={
        (p.EE,"2026-12-15","08:00"),(p.E7,"2026-12-18","19:00")}
    assert p.rules()[p.EE]["fall_2026_enforced_prior_any"]==("MATH 54","PHYSICS 89")
    assert p.rules()[p.E7]["weekly_hours"]["LEC"]==2
    assert all(sum(v["weekly_hours"].values())==12 for v in p.rules().values())
