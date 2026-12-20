from collections import Counter
from copy import deepcopy
from itertools import product

import pytest

from . import personal
from .audit import audit
from .balance import capacity, replay_plan, TARGET
from .test_balance import tiny
from .paired import summary,loads
from .followup import released,inspect


def test_protected_bounds_and_band_remainders():
    # Only two labs. The one incumbent in track 0 forces one whole lab there.
    proof={**capacity({"0":1,"1":60},2,24),"can_stay_cool":61,"forced_protected_peak":0}
    assert proof["max_K"]==48
    assert personal.protect_ceiling(proof,Counter({"0":1}))["protected_upper"]==25
    for a,b in product(range(6),repeat=2):
        proof={**capacity({"0":a,"1":b},3,2),"can_stay_cool":3,"forced_protected_peak":0}
        for i,j in product(range(a+1),range(b+1)):
            optimum=max((min(a,2*k)+min(b,2*(3-k)) for k in range(4) if 2*k>=i and 2*(3-k)>=j),default=None)
            demands=Counter({"0":i,"1":j})
            if optimum is None:
                with pytest.raises(ValueError):
                    personal.protect_ceiling(proof,demands)
            else:
                assert personal.protect_ceiling(proof,demands)["protected_upper"]==optimum


def test_strict_peak_guard_on_fixed_original_members():
    d=tiny(6,2)
    d["students"][0].update(alternate=False,blocked="E",preferred=1)
    previous=[[2],[1],[],[],[],[]]
    cert,log=personal.solve(d,previous)
    plan,eq=replay_plan(d,previous,cert)
    a=audit(d,plan)
    assert log["status"]=="OPTIMAL" and a["K"]==4
    status=summary(d,{"witness":{"assignments":previous}},plan,a,log,eq,TARGET)
    assert status["service_proven"] and status["hot"]==1 and status["protected_hot"]==1
    personal.check_ceiling(d,previous,log["capacity"],log["personal"],plan)
    altered=deepcopy(plan)
    altered["assignments"][1]=[]
    with pytest.raises(ValueError):
        personal.check_ceiling(d,previous,log["capacity"],log["personal"],altered)
    changed=deepcopy(d)
    changed["students"][0]["alternate"]=True
    with pytest.raises(ValueError):
        personal.check_ceiling(changed,previous,log["capacity"],log["personal"],plan)
    assert loads(d,plan)["student"][0][0]>TARGET


def test_optimistic_target_can_fail_without_losing_earlier_commitments():
    # All four people require the same lab slot but the bound treats two slots as fungible.
    d=tiny(4,1)
    for person in d["students"]:
        person.update(blocked="E")
    previous=[[2],[],[],[]]
    cert,log=personal.solve(d,previous)
    assert log["personal"]["protected_upper"]==2
    assert [s["status"] for s in log["stages"]]==["INFEASIBLE","OPTIMAL"]
    p,_=replay_plan(d,previous,cert)
    assert p["assignments"][0] and audit(d,p)["K"]==1


def test_replay_version_separation():
    item=released("caltech.edu")["combined"]
    assert inspect("caltech.edu","combined",item)[0]==item["result"]["summary"]
    with pytest.raises(ValueError):
        inspect("caltech.edu","combined",item,guard=True)
