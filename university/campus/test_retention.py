"""Compare request floors to a small, independent product of assignments."""
from copy import deepcopy
from itertools import product
import pytest
from .audit import audit
from .choices import Instance
from .fixtures import joint_demo,capacity_demo,cross_listed
from .protocol import digest
from .retention import limits,loss,inspect,guaranteed
from .schema import Invalid
from .solver import solve


def strict(doc,before,**more):
    return solve(doc,before=before,retain=True,match_before=True,carry_mandatory=True,**more)


def case(n,a,b,candidates,optional=False):
    doc=joint_demo(n)
    for s,c in zip(doc["sections"],(a,b)):
        for option in s["options"]:
            option["capacity"]=c
    if optional:
        for p in doc["students"]:
            p["requests"][1].update(mandatory=False)
    base={"input_hash":digest(doc),"open":doc["published"],"assignments":{}}
    for p,m in zip(doc["students"],candidates):
        base["assignments"][p["id"]]={"R"+str(j+1):[{"course":lab,"sections":[lab+"1"]}]
                                        for j,lab in enumerate("AB") if m & (1<<j)}
    return doc,base


def test_prior_attains_compulsory_unit_and_people_bounds():
    for d,k in [(capacity_demo(),90),(cross_listed(),30)]:
        prior=solve(d,mode="published")["plan"]
        assert limits(d)["mandatory_upper"]==limits(d)["K_upper"]==k
        log=strict(d,prior,mode="balanced")
        assert log["proof_type"]=="seats_and_zero_edits" and log["status"]=="OPTIMAL"
        assert not log["stages"] and log["plan"]==prior and audit(d,prior)["K"]==k
    d=cross_listed(eligible=0)
    p=solve(d,mode="published")["plan"]
    assert audit(d,p)["K"]==25
    assert not inspect(d,p)[0]["zero_edit_optimum"]
    assert audit(d,strict(d,p)["plan"])["K"]==25


def test_partial_by_request_not_interchangeable():
    d,p=case(2,1,1,(1,2))
    inst=Instance(d,before=p)
    assert len(inst.groups(match_before=True))==1
    inst.mandatory_minimum=guaranteed(d,p)
    assert len(inst.groups(match_before=True))==2
    _,swapped=case(2,1,1,(2,1))
    assert len(loss(d,p,swapped))==2 and audit(d,p)["required_met"]==audit(d,swapped)["required_met"]==2
    assert limits(d)["mandatory_upper"]==2 and limits(d)["K_upper"]==1
    free=solve(d,before=p,retain=True,match_before=True)["plan"]
    assert audit(d,free)["K"]==1 and len(loss(d,p,free))==1
    new=strict(d,p)
    assert new["status"]=="OPTIMAL" and new["plan"]==p and not loss(d,p,new["plan"])
    assert audit(d,new["plan"])["K"]==0


def test_invalid_and_changed_inputs_rejected():
    d,p=case(2,2,2,(1,2))
    damaged=deepcopy(p)
    damaged["open"]["B1"]="same_room"
    for plan in (None,damaged):
        with pytest.raises(Invalid):
            strict(d,plan)
    for kwargs in ({"fixed":{"A1":"fixed"}},{"preserve":["S00000"]},{"mode":"supply"}):
        with pytest.raises(Invalid):
            strict(d,p,**kwargs)
    d["scenario_id"]="different"
    with pytest.raises(Invalid):
        strict(d,p)


def test_route_timeout_returns_only_audited_input():
    d,p=case(3,3,3,(1,2,0))
    log=strict(d,p,max_routes=1)
    assert log["status"]=="FEASIBLE" and "budget" in log["limit_reason"]
    assert log["plan"]==p and audit(d,p)["valid"]


@pytest.mark.parametrize("optional",(False,True))
def test_product_exhaustion_two_to_four_distinct_seat_ledgers(optional):
    for n in range(2,5):
        for a,b in product(range(1,n+1),repeat=2):
            prior=tuple([1,2]+([3] if min(a,b)>1 and n>2 else []))
            prior=prior+(0,)*(n-len(prior))
            d,p=case(n,a,b,prior,optional)
            people=d["students"]
            people[-1]["graduating"]=True
            p["input_hash"]=digest(d)
            def value(masks):
                return (masks.count(3),int(masks[-1]==3),
                        sum(bool(m&1)+(not optional and bool(m&2)) for m in masks),
                        -sum(x!=y for x,y in zip(masks,prior)))
            def legal(masks):
                if sum(bool(m&1) for m in masks)>a or sum(bool(m&2) for m in masks)>b:
                    return False
                for x,y in zip(masks,prior):
                    protect=3 if y==3 or not optional else 1
                    if (x&y&protect)!=(y&protect):
                        return False
                return True
            best=max(value(m) for m in product(range(4),repeat=n) if legal(m))
            log=strict(d,p)
            q=log["plan"]
            assigned=tuple(sum((1<<i) for i,k in enumerate(("R1","R2"))
                               if q["assignments"][u["id"]].get(k)) for u in people)
            assert log["status"]=="OPTIMAL" and audit(d,q)["valid"] and legal(assigned)
            assert value(assigned)==best and not loss(d,p,q)
