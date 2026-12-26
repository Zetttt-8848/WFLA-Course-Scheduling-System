from collections import Counter
from datetime import datetime

import pytest

from . import berkeley_machine_structures as p


def test_check_registration_dates_without_synthetic_classes():
    reg = {v["ccn"]:v for v in p.registration()}
    timed = {v["ccn"]:v for v in p.meetings()}
    assert len(reg)==46 and len(timed)==44 and set(reg)-set(timed)==set(p.UNTIMED)
    assert all(reg[k]["date_only"] and reg[k]["first"]=="2026-08-26" for k in p.UNTIMED)
    assert all(reg[k]["confirmed_placeholder"] is None for k in p.UNTIMED)
    assert sum(not v["section_limit"] for v in reg.values())==26
    assert sum(v["conflict_enrollment_notice"] for v in reg.values())==5
    assert Counter(r["component"] for r in timed.values() if r["course"]==p.CS)=={"LEC":1,"DIS":19,"LAB":16}
    assert sum(r["section_limit"] for r in timed.values() if r["course"]==p.CS and r["component"]=="LAB")==3
    assert timed["29121"]["section_limit"]==560 and timed["29121"]["nominal_ceiling"]==252
    assert timed["29877"]["standard_seats"]>timed["29877"]["maximum_seats"]
    assert timed["29877"]["nominal_ceiling"] is None
    assert len(list(p.enhanced()))==1286
    data = p.extra.load(p.FILE,p.DIGEST)
    row = next(r["row"] for r in data if r["row"]["class_number"]=="29607")
    row["meetings"][0]["start"] = 600
    with pytest.raises(ValueError,match="date-only"):
        p.checked(data)


def test_clocks_and_alternate_are_distinct():
    x = {r["ccn"]:r for r in p.finals()}
    assert x["29121"]["rooms"]==["The Gateway Building 1210","Wheeler 150","Barker 101"]
    assert x["29121"]["exam_seating_capacity"] is x["29121"]["room_split"] is None
    assert x["29195"]["room_nominal"]=={"Undergrad Academic Bldg 100":400}
    alt = p.alternate_final()
    assert alt["date"]==x["29121"]["date"] and alt["start"]==x["29121"]["end"]
    assert alt["automatic_approval"] is alt["end"] is None
    assert p.rules()[p.EE]["phase_1_2"]==("ECE","EECS","CS","other_COE")
    assert p.instruction()["full_regular_credit_sessions"]==10
    lectured = [x["date"] for x in p.dated_lectures()]
    r, = [v for v in p.meetings() if v["ccn"]=="29121"]
    assert len(lectured)==37 and lectured==[d for d in r["candidate_dates"] if d<="2026-11-23"]
    assert {e["date"] for e in p.no_lecture()}.isdisjoint(lectured)


def test_windows_preserve_openings_and_uncertainty():
    sessions = list(p.windows())
    assert len(sessions)==6 and sum(w["retake"] for w in sessions)==3
    for w in sessions:
        d = datetime.fromisoformat(w["self_reservation_opens"])
        assert d.date().isoformat()<w["first"]<w["last"]
        assert d.hour==8 and d.utcoffset().total_seconds()==(-7 if d.month<11 else -8)*3600
        assert w["appointment"] is w["capacity_for_course"] is None
    assert p.cbtf()["regular_seats"]==72 and p.cbtf()["reduced_distraction_seats"]==16
    assert p.regular_seat_bound(560)["minimum_full_room_equivalents_rounded_up"]==8
    with pytest.raises(ValueError):
        p.regular_seat_bound(-1)
    html = b"<h3>At a Glance [Fall 2026]</h3><table><tr><th>Hours</th></tr><tr><td>10 AM - 6 PM, Mon - Fri</td></tr></table>"
    assert p.verify_hours_local(html)=={"same_response":False,"same_hours":True}
    assert not p.verify_hours_local(html.replace(b"6 PM",b"4 PM"))["same_hours"]


def test_table45_does_not_treat_limits_as_attendance_or_duplicate_any_ccn():
    s = p.summary()
    assert s["known_nominal"]==39 and s["candidate_combinations"]==1020
    assert s["no_overlap_by_option"]=={"room_lab":429,"room_async":33,"video_lab":26,"video_async":2}
    assert s["no_weekly_overlap"]==490 and s["guaranteed_capacity"] is None
    assert all(len(x["keys"])==len(set(x["keys"])) and not set(x["keys"]).intersection(p.UNTIMED)
               for x in p.table45_candidates())
    assert [(r["keys"],len(r["common_scheduled_candidates"])) for r in p.cory_overlaps()]==[
        (("29766","29197"),13),(("29768","30090"),14)]
