"""Differential and constructive checks for factored physical-section columns."""
from copy import deepcopy
from itertools import product
from random import Random
import pytest

from .fixtures import (joint_demo,capacity_demo,cross_listed,concentration,
                       slot,system,course,option,section,building,staff,person)
from .audit import audit
from .solver import solve
from .disrupt import design
from .recovery import repair


def optimum(d,mode,**kwargs):
    raw=solve(d,mode=mode,retain=True,**kwargs)
    assert raw["status"]=="OPTIMAL"
    checked=audit(d,raw["plan"])
    assert checked["valid"]
    return checked,[x["value"] for x in raw["stages"]]


@pytest.mark.parametrize("create",[capacity_demo,joint_demo,cross_listed,concentration])
def test_existing_optima_match(create):
    d=create()
    a,v=optimum(d,"physical")
    b,w=optimum(d,"coverage")
    assert a["K"]==b["K"] and v==w


def test_one_placement_must_serve_the_entire_section():
    d=capacity_demo(10,10)
    s=d["sections"][0]
    s["options"].extend([option("another","W1","R","T",10),option("third","T1","R","T",10)])
    for i,p in enumerate(d["students"]):
        p.update(available=[d["patterns"][["M1","T1","W1"][i%3]][0]])
    a,_=optimum(d,"physical")
    assert a["K"]==4 and a["open_count"]==1


def test_prior_mandatory_units_are_checked_at_request_resolution():
    from .test_retention import case
    d,p=case(2,1,1,(1,2))
    result=solve(d,mode="physical",before=p,match_before=True,retain=True,carry_mandatory=True)
    assert result["status"]=="OPTIMAL" and result["plan"]==p and audit(d,p)["valid"]


def test_incompatible_placements_need_only_be_excluded_for_the_same_attendee():
    d=joint_demo(4)
    s=d["sections"][1]
    s["options"]=[option("clash","M1","L","U",4),option("other","M2","L","U",4)]
    del d["published"]
    for i,p in enumerate(d["students"]):
        p["requests"]=p["requests"][i%2:i%2+1]
        p["min_credits"]=p["max_credits"]=3
    assert optimum(d,"physical",fixed={"B1":"clash"})[0]["K"]==4
    d["students"][0]=person("S0",["A","B"])
    assert optimum(d,"physical",fixed={"B1":"clash"})[0]["K"]==3
    assert optimum(d,"physical")[0]["K"]==4


def test_legal_variants_only_and_one_physical_seat_ledger():
    d=capacity_demo()
    d["rooms"][0]["capacity"]=96
    d["seat_expansion"]=dict(budget=5,source="counterfactual")
    s=d["sections"][0]
    s["options"]+=[dict(s["options"][0],id="v"+str(i),capacity=90+i,increase_from="only") for i in range(1,7)]
    a,v=optimum(d,"physical")
    assert a["K"]==95 and a["seat_expansion"]["activated"]==5
    assert optimum(d,"coverage")[1]==v


def test_common_authorization_can_limit_openings_even_for_empty_sections():
    from ..exchange import export_xlsx,import_xlsx
    d=joint_demo()
    del d["sections"][1]["required"]
    d["seat_pools"]=[dict(id="shared",capacity=10,max_open=1,sections=["A1","B1"],source="policy")]
    assert import_xlsx(export_xlsx(d))==d
    for mode in ("coverage","physical","decomposed"):
        p=solve(d,mode=mode)["plan"]
        a=audit(d,p)
        assert a["valid"] and a["K"]==0 and a["seat_pools"]["shared"]["opened"]==1
        p["open"]["B1"]="move"
        assert "shared_opening_limit" in {r["code"] for r in audit(d,p)["errors"]}
    d["seat_pools"][0]["max_open"]=True
    with pytest.raises(ValueError):
        solve(d)


def test_dated_travel_availability_accessible_and_locked_combinations():
    rng=Random(32918)
    for iteration in range(14):
        d=joint_demo(5)
        del d["published"]
        d["rooms"][0].update(building="X",features=["step_free"])
        d["rooms"][1].update(building="Y",features=[])
        d["travel"]={"X":{"Y":rng.choice([0,15])},"Y":{"X":rng.choice([0,15])}}
        d["sections"][1]["options"]=[
            option("k"+str(i),key,room,"U",rng.randint(1,5))
            for i,(key,room) in enumerate(product(["M2","T1","W1"],["R","L"]))]
        for i,p in enumerate(d["students"]):
            if i%2:
                p["features"]=["step_free"]
            if i%3:
                p["unavailable"]=[deepcopy(d["patterns"][rng.choice(["T1","W1"])][0])]
            if i==0:
                p["locked_sections"]=["A1"]
        a,v=optimum(d,"physical")
        b,w=optimum(d,"coverage")
        assert a["K"]==b["K"] and v==w


def test_recovery_preserves_posted_section_choices_and_group_assignment_counts():
    d=joint_demo(7)
    p=solve(d,mode="physical")["plan"]
    e=design(d,p,"demand_surge","medium")
    args=dict(strategies=["global"],service_first=True,match_before=True,retain=True,entry_guard=True)
    v=repair(d,p,e,mode="physical",**args)["methods"]["global"]
    w=repair(d,p,e,mode="coverage",**args)["methods"]["global"]
    assert v["audit"]["valid"] and v["audit"]["K"]==w["audit"]["K"]
    assert v["change"]["new_K"]==w["change"]["new_K"]
    assert v["change"]["newly_unserved"]==0


def test_placement_product_is_not_a_route_budget():
    d=system("design",4)
    ids=["A","B","C","D","E","F"]
    for i,c in enumerate(ids):
        d["rooms"].append(building(c,9))
        d["teachers"].append(staff(c,[c]))
        d["courses"].append(course(c))
        for j in range(6):
            d["patterns"][f"S{j}"]=[slot("MT",f"{8+j:02d}:00",f"{9+j:02d}:00")]
        d["sections"].append(section(c,c,[option(str(j),f"S{j%6}",c,c,4) for j in range(30)]))
    d["students"]=[person(str(i),ids) for i in range(4)]
    r=solve(d,mode="physical",max_routes=1,partial=False,preserve=[p["id"] for p in d["students"]])
    assert r["routes"]==1 and r["placement_pairs"]==15
    # 6! permutations of times, five interchangeable options for each course.
    assert r["status"]=="OPTIMAL" and audit(d,r["plan"])["K"]==4
