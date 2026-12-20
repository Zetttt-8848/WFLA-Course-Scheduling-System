from copy import deepcopy
import pytest
from .metrics import measure,distribution,comparison
from .runner import execute
from .schema import validate,Invalid
from .fixtures import concentration,joint_demo,slot,capacity_demo,building,option,person
from .witness import compact,replay


@pytest.mark.parametrize("side",["both","student","teacher"])
def test_concentration_daily_and_paired(side):
    doc=concentration(side=side)
    a,b=[execute(doc,mode=x)["audit"] for x in ("published","balanced")]
    x,y=[measure(doc,t,daily=True) for t in (a,b)]
    result=comparison(a,b,x,y)
    assert result["both_primary_improved"] is (side=="both")
    assert result["K_before"]==result["K_after"]==12
    for role in ("student","instructor"):
        if (role=="instructor" and side=="student") or (role=="student" and side=="teacher"):
            continue
        assert x[role]["all"]["peak"]["p95"]==900
        assert y[role]["all"]["peak"]["p95"]==300
        assert result[role]["paired"]["adjacent_high"]["difference"]["mean"]==-4
        assert result[role]["paired"]["days"]["difference"]["mean"]==4
        assert result[role]["paired"]["peak"]["worse"]==0
        assert next(iter(x[role]["people"].values()))["daily"]["2026-09-07"]["longest_run"]==180


def test_work_separation_only_allocate_dated_work_with_source():
    d=concentration()
    for s in d["sections"]:
        s.update(homework_minutes=240,grading_minutes=50,prep_minutes=30,workload_source="test assumptions")
    d["sections"][0]["dated_work"]=[dict(date="2026-09-08",homework_minutes=90)]
    with pytest.raises(Invalid):
        validate(d)
    d["sections"][0]["dated_work"][0]["source"]="fixture: dated assignment"
    d["teachers"][0]["available"]=[slot("MTWRF","09:00","17:00")]
    d["teachers"][0]["preferences"]={"avoid_days":["M"]}
    m=measure(d,execute(d,mode="published")["audit"],daily=True)
    p=m["student"]["people"]["S00000"]
    assert p["dated_work"]=={"2026-09-08":{"homework_minutes":90}}
    assert p["homework_minutes"]==720 and p["grading_minutes"] is None and p["peak"]==900
    t=m["instructor"]["people"]["T"]
    assert t["prep_minutes"]==90 and t["grading_minutes"]==150
    assert t["homework_minutes"] is None and t["prep_window_min"]==300
    assert t["preference_rate"]==0 and t["prep_variety"]==3


def test_minutes_cross_campus_meal_and_transfer():
    d=joint_demo()
    d["rooms"][1]=building("L",4,"Annex","East")
    d["travel"]={"Centre":{"Annex":20}}
    d["patterns"].update(M1=[slot("M","11:00","12:30")],M2=[slot("M","12:50","14:30")])
    a=execute(d,mode="published")["audit"]
    p=measure(d,a,daily=True)["student"]["people"]["S00000"]
    assert p["campus_changes"]==2 and p["travel_minutes"]==40
    assert p["missed_meals"]==2 and p["longest_run"]==190
    assert p["preference_rate"] is None
    assert distribution([])["p95"] is None
    assert distribution(range(1,101))["p95"]==95


def test_lost_students_cannot_rescue_load_comparisons():
    d=concentration()
    a,b=[execute(d,mode=x)["audit"] for x in ("published","balanced")]
    b["outcomes"]["S00000"]["complete"]=False
    b["K"]-=1
    x,y=[measure(d,t) for t in (a,b)]
    result=comparison(a,b,x,y)
    assert result["student"]["common"]==11
    assert not result["both_primary_improved"]
    assert result["lost"]==["S00000"]


def test_certificate_roundtrip_detects_tampering_and_denies_real_data():
    d=capacity_demo()
    b=execute(d)
    r=compact(b)
    plan,a=replay(d,b["manifest"],r)
    assert plan==b["solver"]["plan"] and a["K"]==90
    r["table"]["runs"][0][0]-=1
    with pytest.raises(Invalid):
        replay(d,b["manifest"],r)
    b["manifest"]["evidence_type"]="real_partial"
    with pytest.raises(Invalid):
        compact(b)
