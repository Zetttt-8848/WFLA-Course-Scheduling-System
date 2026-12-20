from copy import deepcopy

import pytest

from .expansion import cases,registration,authorize,verify_grant,spending,ARMS,permissions
from .intake import bounds
from ..campus.audit import audit
from ..campus.fixtures import capacity_demo
from ..campus.solver import solve


def example():
    d=capacity_demo()
    d["rooms"][0]["capacity"]=93
    ids=[p["id"] for p in d["students"]]
    return d,bounds(d,set(ids[:90]),set(ids[90:]))


def test_enrollment_and_physical_seats_are_not_interchangeable():
    d,b=example()
    assert permissions(b)==({"A1":10},10)
    for arm,k,active,physical in zip(ARMS,[93,100,99],[3,10,9],[0,7,6],strict=True):
        new=authorize(d,b,arm)
        ceiling=verify_grant(d,new,b,arm)
        assert ceiling==({} if arm=="release" else {"R":7})
        plan=solve(new,mode="coverage",retain=True)["plan"]
        a=audit(new,plan)
        assert a["valid"] and a["K"]==k
        paid=spending(d,new,plan,a)
        assert paid["activated"]==active and paid["additional_places"]==physical
        assert paid["needed_rooms"]==paid["occupied_room_increments"]
    assert d["rooms"][0]["capacity"]==93 and len(d["sections"][0]["options"])==1


@pytest.mark.parametrize("change",["person","capacity","teacher","meeting","section","child","control","missing"])
def test_any_unregistered_change_is_detected(change):
    d,b=example()
    new=authorize(d,b,"floor")
    if change=="person":
        new["students"].pop()
    if change=="capacity":
        new["rooms"][0]["capacity"]+=1
    if change=="teacher":
        new["teachers"][0]["qualification"]="all"
    if change=="meeting":
        new["sections"][0]["options"][0]["pattern"]="X"
    if change=="section":
        new["sections"].pop()
    if change=="child":
        new["sections"][0]["options"][1]["teachers"]=["X"]
    if change=="control":
        new["seat_expansion"]["budget"]+=1
    if change=="missing":
        new["sections"][0]["options"].pop()
    with pytest.raises(ValueError):
        verify_grant(d,new,b,"floor")


def test_zero_does_not_authorize_negative_controls_or_duplicate_charge():
    d,b=example()
    clean=deepcopy(b)
    clean["increases"]["value"]=clean["units"][0]["extra"]=0
    assert authorize(d,clean,"floor")==authorize(d,clean,"release")
    with pytest.raises(ValueError):
        authorize(d,clean,"one_short")
    b["units"].extend(list(b["units"]))
    b["increases"]["value"]*=2
    with pytest.raises(ValueError):
        authorize(d,b,"release")


def test_frozen_baseline_and_demand_match_even_when_treatment_differs():
    fixed,d,m,p,protected,events,proofs,packet=registration("illinois.edu")
    entries=list(cases(d,m,p,protected,events,proofs))
    assert {r[0] for r in entries}==set(events)
    for name,arm,doc,before,e,x,f,seal in entries:
        assert before["assignments"]==p["assignments"] and e["new_students"]==events[name]["new_students"]
        assert x["intact"]==protected and x["before"]["seat_expansion"]["activated"]==0
        if seal["repeat_of"]:
            assert arm=="floor" and seal["repeat_of"]=="release"
            assert doc==next(r[2] for r in entries if r[:2]==(name,"release"))
        assert f["N"]==proofs[name]["original"]["N"]
