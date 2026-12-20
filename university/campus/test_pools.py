"""Separate physical sections may still draw from one enrollment quota."""
from copy import deepcopy
import pytest
from .audit import audit
from .fixtures import capacity_demo,option,section,person,building,staff,course
from .runner import execute
from .protocol import digest
from .schema import validate,Invalid


def pool_case():
    d=capacity_demo(25,50)
    d["sections"][0].update(occupied=2)
    d["sections"].append(section("A2","A",[option("later","M2","R","T",25)]))
    d["published"].update(A2="later")
    d["seat_pools"]=[dict(id="X",sections=["A1","A2"],capacity=40,outside=5,
                           source="synthetic pooled ceiling plus outside reservations")]
    return d


def test_common_pool_includes_other_levels_and_same_physical_class_once():
    d=pool_case()
    b=execute(d,mode="published")
    assert b["summary"]["K"]==33
    assert b["audit"]["seat_pools"]["X"]==dict(assigned=33,external=7,capacity=40)
    # A plan can respect every local limit while violating the cross-section quota.
    ordinary=deepcopy(d)
    ordinary.pop("seat_pools")
    plan=execute(ordinary,mode="published")["solver"]["plan"]
    plan["input_hash"]=digest(d)
    invalid=audit(d,plan)
    assert invalid["K"]==0
    assert invalid["errors"]==[dict(code="shared_capacity",entity="X",sections=["A1","A2"],detail=15)]
    d["seat_pools"][0]["sections"].append("A2")
    with pytest.raises(Invalid):
        validate(d)


def test_section_rules_and_basket_prerequisites_are_not_equivalences():
    d=capacity_demo(8,8)
    d["courses"][0].update(aliases=["Alias"],prerequisite_groups=[{"courses":["One","Two","Three"],"count":2}])
    for p in d["students"]:
        p["completed"]=["One","Three"]
        p["tags"]=["UG"]
    d["sections"][0].update(requires_tags=["UG"],excludes_tags=["Outside"],allowed_courses=["A"])
    d["students"][0]["requests"][0]["courses"]=["Alias"]
    d["students"][1]["tags"].append("Outside")
    d["students"][2]["tags"]=[]
    d["students"][3]["completed"]=["Three"]
    r=execute(d)
    assert r["summary"]["K"]==4
    plan=r["solver"]["plan"]
    for idx in range(4):
        copy=deepcopy(plan)
        uid=d["students"][idx]["id"]
        copy["assignments"][uid]={"R1":[dict(course="Alias" if idx==0 else "A",sections=["A1"])]}
        error=audit(d,copy)["errors"][0]
        assert error["code"]==("prerequisite_group" if idx==3 else "section_eligibility")
        assert error["entity"]==uid


def test_alternative_corequisite_must_be_taken_in_this_plan():
    d=capacity_demo(2,2)
    d["courses"][0]["corequisite_groups"]=[{"courses":["B","C"]}]
    d["courses"].extend([course("B"),course("C")])
    d["teachers"].append(staff("V",["C"]))
    d["sections"].append(section("C1","C",[option("x","T1","R","V",1)]))
    d["students"]=[person("one",["A","C"]),person("two",["A"],completed=["B"])]
    b=execute(d)
    assert b["summary"]["K"]==1
    plan=b["solver"]["plan"]
    plan["assignments"]["two"]=deepcopy({"R1":plan["assignments"]["one"]["R1"]})
    assert "corequisite_group" in {e["code"] for e in audit(d,plan)["errors"]}
    d["courses"][1]["aliases"]=["D"]
    d["courses"][0]["corequisite_groups"]=[{"courses":["B","D"]}]
    with pytest.raises(Invalid):
        validate(d)
