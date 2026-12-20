"""Black-box, adversarial and exhaustive checks against the exported timetable."""
from copy import deepcopy
import inspect
from itertools import product
import json

import pytest
from .audit import audit
from .fixtures import (building, capacity_demo, concentration, course, cross_listed, joint_demo,
                       option, person, section, slot, staff)
from .protocol import at_least, digest, freeze
from .schema import Invalid, validate
from .solver import solve


def checked(d,mode="coverage",**kw):
    manifest=freeze(d)
    result=solve(d,mode=mode,**kw)
    assert result["status"]=="OPTIMAL",result
    plan=json.loads(json.dumps(result["plan"]))
    review=audit(d,plan,manifest)
    assert review["valid"], review["errors"]
    assert review["N"]==len(review["outcomes"])==manifest["N"]
    assert review["K"]==sum(x["complete"] for x in review["outcomes"].values())
    return plan,review


def detect(d,p,expected):
    review=audit(d,p)
    assert not review["valid"]
    assert expected in {x["code"] for x in review["errors"]},review["errors"]


def test_one_hall_has_a_tight_seat_bound():
    for seats in (90,94,95,96):
        d=capacity_demo(seats)
        _,review=checked(d)
        assert review["K"]==seats
        assert at_least(review["K"],review["N"]) is (seats>=95)
        assert review["occupancy"]["A1"]["assigned"]==seats
    d=capacity_demo()
    d["sections"][0]["occupied"]=8
    assert checked(d)[1]["K"]==82


def test_small_independent_cartesian_enumeration():
    """Enumerate all 4 open states for B × all 4^2 student tables. No compiled choices."""
    d=joint_demo(2)
    a={"R1":[{"course":"A","sections":["A1"]}]}
    b={"R2":[{"course":"B","sections":["B1"]}]}
    options=[{},a,b,{**a,**b}]
    counts=[]
    for opt,left,right in product([None,"same_teacher","same_room","move"],options,options):
        placed={"A1":"fixed"}
        if opt:
            placed["B1"]=opt
        out=audit(d,dict(input_hash=digest(d),open=placed,assignments={"S00000":left,"S00001":right}))
        if out["valid"]:
            counts.append((out["K"],opt))
    assert len(counts)==16
    assert max(counts)==(2,"move")
    for mode in ("coverage","decomposed","balanced","published"):
        p,res=checked(d,mode)
        assert (res["K"],p["open"]["B1"])==max(counts)


def test_collision_detected_without_solver_flags():
    d=joint_demo()
    p,_=checked(d)
    p.update(valid=True,K=4,hard_violations=0)
    for fake,code in [("same_teacher","teacher_overlap"),("same_room","room_overlap")]:
        altered=deepcopy(p)
        altered["open"]["B1"]=fake
        detect(d,altered,code)
    del p["assignments"]["S00000"]
    detect(d,p,"missing_student")
    assert "from .solver" not in inspect.getsource(inspect.getmodule(audit))


def test_breach_in_frozen_inputs_or_export():
    d=capacity_demo()
    m=freeze(d)
    p,_=checked(d)
    missed=next(k for k,v in p["assignments"].items() if not v)
    p["assignments"][missed]={"R1":[dict(course="A",sections=["A1"])]}
    detect(d,p,"over_capacity")
    d["rooms"][0]["unavailable"]=[dict(date="2026-09-07",start="09:59",end="10:30")]
    detect(d,p,"room_closed")
    detect(d,p,"input_hash")
    assert audit(d,p,m)["errors"][0]["code"]=="malformed"
    assert solve(d)["status"]=="INFEASIBLE"
    assert not audit(d,{})["valid"]


def test_required_lab_aggregate_room_and_reserved():
    d=cross_listed()
    p,out=checked(d)
    assert out["K"]==30
    assert [v["assigned"] for v in out["occupancy"].values()]==[30,30]
    assert all(p["assignments"][f"S{i:05}"] for i in range(5))
    p["assignments"]["S00000"]["R1"][0]["sections"].pop()
    detect(d,p,"missing_or_incompatible_component")
    d=cross_listed(0)
    p,out=checked(d)
    assert out["K"]==25
    missing=next(k for k,v in p["assignments"].items() if not v)
    p["assignments"][missing]={"R1":[dict(course=d["students"][int(missing[1:])]["requests"][0]["courses"][0],
                                             sections=["A1","L1"])]}
    detect(d,p,"reserved_seat")
    d["sections"][1]["link"]="blue"
    assert checked(d)[1]["K"]==0


def test_overlapping_quota_membership_is_not_multiple_seats():
    d=capacity_demo(4,5)
    d["sections"][0]["reserves"]={"red":1,"blue":2}
    d["students"][0]["tags"]=["red","blue"]
    d["students"][1]["tags"]=["red"]
    assert checked(d)[1]["K"]==3
    d["students"][2]["tags"]=["blue"]
    assert checked(d)[1]["K"]==4


def test_separated_weeks_travel_and_tba():
    d=joint_demo()
    a,b=d["sections"]
    b["options"]=[option("move","M2","R","T",4)]
    d["patterns"]["M1"][0]["last"]="2026-09-13"
    d["patterns"]["M2"]=[slot("M","09:00","10:00",first="2026-09-14")]
    p,out=checked(d)
    assert out["K"]==4
    d["patterns"]["M1"][0].pop("last")
    detect(d,p,"teacher_overlap")
    d=joint_demo()
    b=d["sections"][1]
    b["options"]=b["options"][2:]
    d["rooms"][1].update(building="Station",campus="East")
    assert checked(d)[1]["K"]==0
    d["travel"]={"Centre":{"Station":20},"Station":{"Centre":10}}
    assert checked(d)[1]["K"]==0
    d["patterns"]["M2"]=[slot("M","10:20","11:20")]
    p,res=checked(d)
    assert res["K"]==4
    d["travel"]["Centre"]["Station"]=21
    detect(d,p,"student_travel")
    b.update(status="tba",required=False)
    assert checked(d)[1]["K"]==0
    detect(d,p,"unschedulable")


def test_eligibility_credit_co_requisite_and_exclusion():
    d=joint_demo()
    d["courses"][0].update(corequisites=["B"],prerequisites=["Earlier"],requires_tags=["ok"])
    p0,p1,p2,p3=d["students"]
    p0.update(completed=["Earlier"],tags=["ok"])
    p1.update(tags=["ok"])
    p2.update(completed=["Earlier"])
    p3.update(completed=["Earlier"],tags=["ok"],max_credits=3,min_credits=3)
    _,out=checked(d)
    assert out["K"]==1
    d["courses"][1]["excludes"]=["A"]
    assert checked(d)[1]["K"]==0
    p0["protected"]=True
    assert solve(d)["status"]=="INFEASIBLE"


def test_approved_alternative_first_choice_and_multiselect():
    d=joint_demo(3)
    d["courses"][0]["prerequisites"]=["P"]
    d["students"][0]=person("S00000",["B"])
    d["students"][1]=person("S00001",["A"])
    d["students"][1]["requests"][0]["courses"]=["A","B"]
    d["students"][2]=person("S00002",["A","B"],completed=["P"])
    d["students"][2]["requests"]=[dict(id="both",courses=["A","B"],count=2,mandatory=False)]
    p,a=checked(d)
    assert (a["K"],a["choice_total"],a["first_choices"],a["approved_alternatives"])==(3,4,3,1)
    p["assignments"]["S00001"]["R1"][0]["course"]="C"
    detect(d,p,"unauthorized_substitute")


def test_instructional_calendar_actual_weekdays_and_load_contracts():
    d=capacity_demo()
    d["calendar"].update(breaks=[{"first":"2026-09-07","last":"2026-09-07"}],
                         overrides=[{"date":"2026-09-08","follows":"M"}])
    t=d["teachers"][0]
    t.update(max_daily=60,max_weekly=60,max_minutes=120)
    p,a=checked(d)
    assert [e[0] for e in a["events"]["A1"]]==["2026-09-08","2026-09-14"]
    t["unavailable"]=[slot("T","09:00","09:15")]
    detect(d,p,"teacher_unavailable")
    assert solve(d)["status"]=="INFEASIBLE"
    t.pop("unavailable")
    t["max_daily"]=59
    detect(d,p,"teacher_load")
    t["max_daily"]=60
    d["courses"][0]["contact_minutes"]={"LEC":121}
    assert solve(d)["status"]=="INFEASIBLE"
    detect(d,p,"insufficient_contact")


def test_full_roster_kept_including_incomplete_partial_and_locks():
    d=joint_demo(3)
    d["students"][0]["incomplete"]=True
    d["students"][1].update(unavailable=[slot("M","09:00","10:00")],locked_sections=["B1"])
    p,out=checked(d)
    assert out["N"]==3 and out["K"]==1
    assert out["outcomes"]["S00001"]["sections"]==["B1"]
    p["assignments"]["S00001"]={}
    detect(d,p,"lost_lock")
    d["students"][0]["protected"]=True
    assert solve(d)["status"]=="INFEASIBLE"


@pytest.mark.parametrize("side",["both","student","teacher"])
def test_high_load_spread(side):
    d=concentration(side=side)
    p,res=checked(d,"balanced")
    assert res["K"]==res["N"]==12
    assert p["open"]=={"A1":"block","B1":"spread","C1":"spread"}


def test_restricted_scope_and_no_false_proof_at_timeout():
    d=joint_demo()
    assert solve(d,seconds=0)["status"]=="UNKNOWN"
    assert solve(d,max_routes=1)["status"]=="UNKNOWN"
    p,a=checked(d)
    with pytest.raises(Invalid):
        solve(d,preserve=["absent"])
    assert checked(d,expand=True)[1]["K"]==a["K"]
    assert checked(d,before=p,locked_people={"S00000"})[0]==p
    d["teachers"].append(deepcopy(d["teachers"][0]))
    with pytest.raises(Invalid):
        validate(d)
