from collections import Counter

import pytest

from . import berkeley_room_audit as p


def test_current_room_evidence():
    rows = list(p.meetings())
    assert len(rows)==len({r["ccn"] for r in rows})==18
    assert Counter(r["room"] for r in rows)=={p.ROOMS[0]:3,p.ROOMS[1]:15}
    assert {r["ccn"] for r in rows if r["new_to_previous_weekly_ledger"]}==p.NEW
    assert all(r["candidate_dates"] and r["source"] and r["approved_occupancy"] is None for r in rows)
    assert sum(v["target_room"] for v in p.target_checks())==8
    assert sum(v["found"] for v in p.snapshot()["panels"])==74
    lab = p.math51_lab()
    assert lab["panel_parent"]=="27289" and lab["optional_attendance"] and lab["room_released"] is None
    assert not list(p.conflicts("Wheeler 150","TR",660,750,rows=rows))
    assert [m["ccn"] for m in p.conflicts("Wheeler 150","TR",750,840,rows=rows)]==["20882"]
    with pytest.raises(ValueError):
        list(p.conflicts("Wheeler 150","TU",660,750,rows=rows))


def test_public_staff_cells_are_not_availability():
    a,b = p.staff()
    assert a["lecture_ccn"]=="21868" and b["lecture_ccn"]=="21852"
    assert len(a["unknown_discussions"])==4 and len(b["unknown_discussions"])==17
    assert a["matched_other_scheduled"]==b["matched_other_scheduled"]==[]
    assert {r["ccn"] for r in b["matched_other_untimed"]}=={"13615","18347"}
    assert all(r["staff_available"] is r["unique_person_confirmed"] is None for r in (a,b))
    with pytest.raises(ValueError):
        p.verify_staff_local([])


def test_all_historical_moves_and_exam_guidance():
    moves = {(r["course"],r["days"],r["start"]):r for r in p.moves()}
    assert len(moves)==11
    a,b = "ECON 101A","ECON 140"
    for day,start,group in (("M",900,8),("M",960,13),("F",840,15)):
        assert moves[a,day,start]["fall_2026_guideline"]["group"]==group
    assert moves[a,"F",840]["room_conflicts"][0]["ccn"]=="32398"
    assert not moves[a,"M",900]["room_conflicts"] and not moves[a,"M",960]["room_conflicts"]
    for start,block in ((570,"27288"),(840,"22302"),(930,"26344"),(1020,"27459")):
        assert [c["ccn"] for c in moves[b,"TR",start]["room_conflicts"]]==[block]
    assert not moves[b,"TR",660]["room_conflicts"] and moves[b,"TR",660]["overlapping_own_discussions"]==["26200"]
    assert all(v["fall_2026_guideline"]["group"]==3 for v in moves.values() if v["course"]==b)
    assert all(v["authorized_move"] is v["room_available"] is v["staff_available"] is None for v in moves.values())
