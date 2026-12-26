from . import berkeley_booking as b
import pytest


def test_sis_and_exception():
    assert len(list(b.patterns("TR")))==45
    assert len(list(b.patterns("MWF")))==38
    assert b.slot("TR","09:30","10:59")["weekly_reserved_minutes"]==180
    assert b.slot("W","09:30","10:59")["standard"] is False
    assert b.slot("T","09:30","10:59")["standard"] is None
    assert b.slot("F","17:00","18:29")["standard"]
    assert b.slot("MW","17:00","18:29",sis=False)["room_end"]=="18:29"
    assert b.slot("MW","18:30","20:29")["standard"]
    assert b.slot("MWF","09:00","10:59")["priority_prime"] is None
    with pytest.raises(ValueError):
        b.slot("MM","09:00","10:00")
    assert b.transfer("09:59","10:00")["room_gap_minutes"]==0
    assert b.transfer("09:59","10:00")["scenario_slack_minutes"] is None
    assert b.transfer("09:59","10:00",walk_minutes=8,setup_minutes=3)["scenario_slack_minutes"]==-1


def test_priority_phase():
    rows = [dict(key=i,prime=i<6,role="primary" if i<6 else "secondary",weekly_minutes=90) for i in range(10)]
    result = b.priority(rows,prior_enrolled_minutes=800)
    assert result["groups"]["primary"]["prime_state"]=="exceeds"
    assert result["groups"]["secondary"]["prime_state"]=="within"
    assert result["exceeds_weekly_limit"]
    assert b.priority(rows[:5])["prime_exempt"]
    with pytest.raises(ValueError):
        b.priority(rows+rows[:1])
    req = dict(days="MW",start="10:00",end="11:59",room="Wheeler 212",approved_weekly_minutes=180)
    a = b.request(number="198",decal=True,**req)
    assert set(a["flags"])=={"above_approved_contact_minutes","decal_in_active_learning","priority_excludes_98_and_198"}
    assert b.request(number="198BC",**req)["flags"]==["above_approved_contact_minutes"]


def test_transfer_and_exam_limits():
    assert b.deadlines()["regular"]=="2026-09-04" and b.deadlines()["swap"]=="2026-09-11"
    given = dict(days="TR",start="09:30",end="11:00",room="Example 301")
    assert b.transfer_request(old=given,new=given,same_department_or_cluster=True)["swap_candidate"]
    assert not b.transfer_request(old=given,new=dict(given,days="MW"),same_department_or_cluster=True)["swap_candidate"]
    out = b.room_exception(66,55)
    assert out["physical_attendance_ceiling"]==55 and out["above_ordinary_limit"] and out["approved"] is None
    assert b.exam_change()["instructor_decision_required"] and b.exam_change()["individual_approval"] is None
