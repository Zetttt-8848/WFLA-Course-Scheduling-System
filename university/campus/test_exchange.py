from copy import deepcopy
from fractions import Fraction
from itertools import combinations
from random import Random

import pytest

from .audit import audit
from .exchange import solve,verify
from .fixtures import capacity_demo
from .protocol import digest
from .runner import execute
from .schema import Invalid


def plan(d,full):
    return dict(input_hash=digest(d),open={"A1":"only"},
        assignments={p["id"]:({"R1":[dict(course="A",sections=["A1"])]} if i in full else {})
                     for i,p in enumerate(d["students"])})


def objective(d,previous,current):
    score=audit(d,current)
    assert score["valid"]
    return (-min(Fraction(g["K"],g["N"]) for g in score["groups"]),
            sum(not g["threshold_met"] for g in score["groups"]),
            sum(bool(v) and not current["assignments"][uid] for uid,v in previous["assignments"].items()))


def test_exchange_against_all_subsets_with_overlapping_majors():
    rng=Random(7625)
    for _ in range(16):
        seats=rng.randrange(1,7)
        doc=capacity_demo(seats,7)
        for p in doc["students"]:
            p.update(majors=rng.sample(["A","B","C"],rng.choice([1,2])),
                     disciplines=[rng.choice(["Science","Other"])],year=rng.choice(["1","2","5"]))
        before=plan(doc,set(range(seats)))
        bound=min(objective(doc,before,plan(doc,c)) for c in combinations(range(7),seats))
        result=execute(doc,mode="exchange",before=before)["solver"]
        assert result["status"]=="OPTIMAL"
        assert objective(doc,before,result["plan"])==bound
        assert result["exchange_audit"]["changed"]==2*bound[-1]


def test_frozen_incumbents_and_whole_group_protection():
    d=capacity_demo(6,8)
    for i,p in enumerate(d["students"]):
        p.update(majors=["A" if i<4 else "B"])
    for k in ("graduating","protected","locked_sections"):
        doc=deepcopy(d)
        for p in doc["students"][:4]:
            p[k]=["A1"] if k=="locked_sections" else True
        old=plan(doc,range(6))
        assert solve(doc,before=old)["plan"]==old
        fresh=plan(doc,[0,1,2,4,5,6])
        with pytest.raises(Invalid):
            verify(doc,old,fresh)
    old=plan(d,range(6))
    assert solve(d,before=old,protect=True)["plan"]==old
    updated=solve(d,before=old)["plan"]
    assert verify(d,old,updated)["lost"]==1
    with pytest.raises(Invalid):
        verify(d,old,updated,protect=True)


@pytest.mark.parametrize("field,value",[("tags",["clearance"]),("preferences",{"pace":"compact"}),
                                        ("campus","North"),("completed",["B"])])
def test_ordinary_validity_is_insufficient_for_eligibility_neutrality(field,value):
    doc=capacity_demo(1,2)
    doc["students"][0][field]=value
    a,b=plan(doc,[0]),plan(doc,[1])
    assert all(audit(doc,p)["valid"] for p in (a,b))
    with pytest.raises(Invalid,match="eligible request group"):
        verify(doc,a,b)
    assert solve(doc,before=a)["plan"]==a


def test_never_changes_a_malformed_input_or_overwrites_a_valid_receiver():
    doc=capacity_demo(4,6)
    old=plan(doc,range(4))
    absent=deepcopy(old)
    del absent["assignments"]["S00000"]
    with pytest.raises(Invalid):
        solve(doc,before=absent)
    with pytest.raises(Invalid):
        verify(doc,old,plan(doc,range(3)))
    result=solve(doc,before=old,seconds=0)
    assert result["status"]=="UNKNOWN" and result["plan"] is None
    with pytest.raises(Invalid):
        solve(dict(doc,incident={"kind":"closed"}),before=old)
