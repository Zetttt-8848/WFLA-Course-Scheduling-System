from itertools import combinations

import pytest

from . import berkeley_capacity as data


def test_registration_exception_does_not_expand_physical_room():
    assert data.controls()["exception_for_attendance"] is False
    assert data.check(50)["attendance_within_seats"] is None
    assert data.check(47,requested=50)["requested_le_seats"] is None
    assert data.check(47,seats=47,requested=47,occupants=47)["attendance_within_seats"]
    assert data.check(835,seats=744)["seat_comparison"] == "review_exception"
    assert data.check(835,seats=744,approved_exception=False)["seat_comparison"] == "exception_not_granted"
    result = data.check(835,seats=744,requested=835,occupants=745,approved_exception=True)
    assert result["seat_comparison"]=="exception_documented" and result["limit_le_requested"]
    assert not result["requested_le_seats"] and not result["attendance_within_seats"]
    assert result["confirmed_registration"] is result["room_available"] is None
    with pytest.raises(ValueError):
        data.check(10,seats=True)
    with pytest.raises(ValueError):
        data.check(10,occupants=-1)


def test_room_gaps_and_nominal_exceptions():
    summary = next(data.progress_rows())["coverage"]
    assert summary["status_counts"] == {"review_exception":4,"listed_limit_within_nominal":130,
                                        "room_unpublished":15,"seat_count_unconfirmed":12}
    assert summary["exception_review"] == {"29179":56,"29410":5,"29404":5,"22384":91}
    assert len(list(data.gaps())) == 27
    rooms = {r["room"]:r for r in data.room_checks()}
    assert {k:len(v["table_ccns"]) for k,v in rooms.items()} == {
        "Physics Building 215":4,"Physics Building 351":6,"Campbell Hall 131":1,"Wheeler 120":1}
    for key,count in (("Physics Building 215",16),("Physics Building 351",15)):
        assert len(rooms[key]["observed_ccns"])==count
        assert set(rooms[key]["prior_limits_by_ccn"].values())=={47}
        assert rooms[key]["approved_capacity"] is None
    w = rooms["Wheeler 120"]
    assert w["standard"] > w["rtl_seats"] == w["posted_maximum"] == 40
    assert rooms["Campbell Hall 131"]["departmental_support"]=="Astronomy"


@pytest.mark.parametrize("extra,setup,minimum",[(False,0,1),(False,5,2),(True,0,2),(True,5,4)])
def test_ordinal_lanes_honor_half_open_intervals(extra,setup,minimum):
    r = data.lab_bound(setup,include_8b=extra)
    slots = {v["ccn"]:v for v in data.unlocated(include_8b=extra)}
    assert len(slots)==(24 if extra else 15) and r["offered_weekly_room_minutes"]==120*len(slots)
    assert r["actual_rooms"] is r["actual_setup_minutes"] is r["approval"] is None
    assert r["identical_resources_needed"]==minimum
    lanes = r["hypothetical_lane_by_ccn"]
    assert set(slots)==set(lanes) and set(lanes.values())==set(range(1,minimum+1))
    for a,b in combinations(slots,2):
        if lanes[a]==lanes[b] and slots[a]["day"]==slots[b]["day"]:
            first,last = sorted((slots[a],slots[b]),key=lambda v:v["start"])
            assert data._minute(first["room_end"])+setup <= data._minute(last["start"])
    proof = r["overlap_proof"]
    instant = data._minute(proof["start"])
    assert len(set(proof["active_including_setup"]))==minimum
    for key in proof["active_including_setup"]:
        s = slots[key]
        assert s["day"]==proof["day"] and data._minute(s["start"])<=instant<data._minute(s["room_end"])+setup


def test_mixed_term_and_negative_turnover_rejected():
    with pytest.raises(ValueError):
        data.lab_bound(-1)
    rows = list(data.unlocated())
    rows[0]["last"] = "2026-10-01"
    with pytest.raises(ValueError):
        data._partition(rows,0)
