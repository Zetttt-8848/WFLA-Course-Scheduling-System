"""Budgeted capacity alternatives are mutually exclusive and individually charged."""
from copy import deepcopy
import pytest

from .audit import audit
from .choices import Instance
from .fixtures import capacity_demo,joint_demo
from .protocol import digest
from .schema import Invalid,validate
from .solver import solve
from .disrupt import design
from .recovery import repair
from ..exchange import export_xlsx,import_xlsx


def extra(doc,amount):
    doc["seat_expansion"]={"budget":amount,"source":"test-only explicit authorization"}
    for s in doc["sections"]:
        for base in list(s["options"]):
            s["options"].extend([dict(base,id=base["id"]+"-add"+str(q),increase_from=base["id"],
                                      capacity=base["capacity"]+q) for q in range(1,7)])
    return doc


@pytest.mark.parametrize("amount",[0,1,4,5,6])
def test_room_capacity_and_budget_are_both_required(amount):
    d=extra(capacity_demo(),amount)
    d["rooms"][0]["capacity"]=95
    assert import_xlsx(export_xlsx(d))==d
    result=solve(d,mode="balanced")
    a=audit(d,result["plan"])
    assert a["valid"] and a["K"]==90+min(5,amount)
    assert a["seat_expansion"]["activated"]==min(5,amount)
    assert result["routes"]==2
    assert len(Instance(d).by_section["A1"])==6
    edited=deepcopy(result["plan"])
    edited["open"]["A1"]="only-add6"
    errors={x["code"] for x in audit(d,edited)["errors"]}
    assert "room_capacity" in errors
    assert ("seat_expansion_budget" in errors)==(amount<6)


def test_two_required_components_share_the_same_grant():
    d=joint_demo(5)
    del d["sections"][0]["locked"]
    d["sections"][0]["required"]=True
    for s in d["sections"]:
        for o in s["options"]:
            o["capacity"]=3
    d=extra(d,3)
    plan=solve(d)["plan"]
    a=audit(d,plan)
    # The ninth compulsory entry matters for the fifth, still incomplete student.
    assert a["valid"] and a["K"]==4 and a["required_met"]==9 and a["seat_expansion"]["activated"]==3
    forged=deepcopy(plan)
    forged["open"].update(A1="fixed-add2",B1="move-add2")
    assert {e["code"] for e in audit(d,forged)["errors"]}=={"seat_expansion_budget"}


def test_a_grant_cannot_smuggle_a_new_time_or_overwrite_its_own_parent():
    for change in (dict(pattern="T1"),dict(increase_from="only-add2"),dict(capacity=89),dict(increase_from="missing")):
        d=extra(capacity_demo(),6)
        d["sections"][0]["options"][1].update(change)
        with pytest.raises(Invalid):
            validate(d)
    d=extra(capacity_demo(),6)
    del d["seat_expansion"]
    with pytest.raises(Invalid):
        validate(d)


def test_incident_charges_a_capacity_change_even_at_same_time():
    d=extra(capacity_demo(10,10),1)
    d["rooms"][0]["capacity"]=11
    p=solve(d,mode="published")["plan"]
    e=design(d,p,"demand_surge","light")
    assert len(e["new_students"])==1
    b=repair(d,p,e,strategies=["global"],retain=True,service_first=True,entry_guard=True,match_before=True)
    c=b["methods"]["global"]
    assert c["audit"]["valid"] and c["audit"]["K"]==11 and c["change"]["new_K"]==1
    assert c["change"]["changed_sections"]==1 and not c["change"]["combined_threshold"]
    assert c["solver"]["entrant_target"]==1 and digest(d)==p["input_hash"]
    with pytest.raises(Invalid):
        solve(b["changed"],before=p,change_ceiling=0,entrant_target=["wrong"])
