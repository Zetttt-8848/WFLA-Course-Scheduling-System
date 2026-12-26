"""Cross-check time-only changes by exhaustive schedules and independently reconstructed outcomes."""
from copy import deepcopy
from itertools import product
from random import Random

import pytest
from ortools.sat.python import cp_model

from .fixtures import concentration,capacity_demo,option,building,slot,registration_demo
from .runner import execute
from .metrics import measure
from .audit import audit
from .retime import _quantile,solve
from .schema import Invalid


def verify(d,ws=1,wt=1,*,exhaustive=True,rest=False):
    b=execute(d,mode="published")
    before=b["solver"]["plan"]
    old=measure(d,b["audit"])
    outcome=execute(d,mode="rest" if rest else "retime",before=before,weights=(ws,wt))
    raw=outcome["solver"]
    assert raw["status"]=="OPTIMAL" and outcome["audit"]["valid"]
    assert before["assignments"]==raw["plan"]["assignments"]
    assert before["open"].keys()==raw["plan"]["open"].keys()
    assert all(b["summary"][key]==outcome["summary"][key] for key in ("K","N","required_met","first_choices"))
    after=measure(d,outcome["audit"])
    def score(p,stats):
        if rest:
            from .rest import losses
            if next(losses(old,stats),None):
                return None
        r=("student","instructor")
        for role in r:
            for uid,x in stats[role]["people"].items():
                if any(x[k]>old[role]["people"][uid][k] for k in ("peak","adjacent_high")):
                    return None
        maxima=[stats[z]["all"]["peak"]["max"] or 0 for z in r]
        q=sum(w*(stats[z][k]["peak"]["p95"] or 0)
              for z,w in zip(r,(ws,wt)) for k in ("all","active"))
        total=sum(w*m*stats[z]["all"]["peak"]["total"]
                    for z,w,m in zip(r,(ws,wt),(len(d["teachers"]),len(d["students"]))))
        edits=sum(p["open"][k]!=v for k,v in before["open"].items())
        cost=sum(a<540 or e>1050 for rows in audit(d,p)["events"].values() for _,a,e,*_ in rows)
        return (max(maxima),sum(maxima),q,total,edits,cost)
    optimum=score(raw["plan"],after)
    assert optimum is not None and tuple(r["value"] for r in raw["stages"])==optimum
    if exhaustive:
        sids=list(before["open"])
        options={s["id"]:[o["id"] for o in s["options"]] for s in d["sections"]}
        alternatives=[]
        for pick in product(*(options[s] for s in sids)):
            p=dict(before,open=dict(zip(sids,pick)))
            result=audit(d,p)
            if result["valid"]:
                value=score(p,measure(d,result))
                if value is not None:
                    alternatives.append(value)
        assert min(alternatives)==optimum
    return before,raw["plan"],old,after


@pytest.mark.parametrize("side",["student","teacher","both"])
def test_distribute_across_three_days_without_changing_enrollment(side):
    _,plan,prior,now=verify(concentration(side=side))
    assert plan["open"]=={"A1":"block","B1":"spread","C1":"spread"}
    for role,check in (("student",side!="teacher"),("instructor",side!="student")):
        summary=now[role]["active"]
        assert summary["peak"]["p95"]==300 and summary["adjacent_high"]["total"]==0
        assert prior[role]["active"]["peak"]["p95"]==(900 if check else 300)


def test_weighted_quantile_counts_people_not_groups():
    for n,extra,expected in [(19,1,800),(20,1,100),(39,2,800),(40,2,100),(10000,501,800)]:
        m=cp_model.CpModel()
        a=m.new_int_var(100,100,"low")
        b=m.new_int_var(800,800,"high")
        rows=[(a,n-extra,n-extra),(b,extra,0)]
        p=_quantile(m,rows,False,800)
        q=_quantile(m,rows,True,800)
        m.minimize(p+q)
        engine=cp_model.CpSolver()
        assert engine.solve(m)==cp_model.OPTIMAL
        assert engine.value(p)==expected and engine.value(q)==100


def test_short_intervening_class_and_walking_are_counted_exactly():
    d=concentration(4)
    d["rooms"].append(building("Q",10,"Second"))
    d["travel"]={"Centre":{"Second":15},"Second":{"Centre":15}}
    d["patterns"].update(M2=[slot("M","10:00","10:05")],M3=[slot("M","10:25","11:25")])
    d["patterns"]["T1"]=[slot("T","09:00","09:05")]
    d["sections"][1]["intensity"]=2
    for o in d["sections"][2]["options"]:
        o["room"]="Q"
    # Removing just the short class creates adjacent high classes. Clock gap
    # is 25 min, but net rest after the transfer is only 10 min.
    d["sections"][2]["locked"]="block"
    prior,after,_,_=verify(d)
    assert after==prior


def test_fixed_registration_honors_student_blocks_and_occupied_seats():
    d=concentration(2)
    d["students"][1]["unavailable"]=[slot("T","08:30","14:00")]
    for o in d["sections"][2]["options"]:
        o["capacity"]=3
    d["rooms"][0]["capacity"]=3
    d["sections"][2]["occupied"]=1
    p,q,_,_=verify(d,exhaustive=False)
    assert p==q
    d=capacity_demo()
    p,q,_,_=verify(d)
    assert p==q
    verify(registration_demo(),exhaustive=False)


def test_malformed_or_impossible_retime_input():
    d=concentration(2)
    plan=execute(d,mode="published")["solver"]["plan"]
    invalid=deepcopy(plan)
    invalid["open"].pop("B1")
    with pytest.raises(Invalid):
        solve(d,invalid)
    with pytest.raises(Invalid):
        execute(d,mode="retime")
    with pytest.raises(Invalid):
        execute(d,mode="retime",before=plan,preserve=[])
    assert solve(d,plan,seconds=0)["plan"] is None


def test_random_weekly_burdens_match_enumeration():
    rng=Random(12038)
    for _ in range(10):
        d=concentration(3)
        for i,s in enumerate(d["sections"]):
            s["intensity"]=rng.choice([2,4,5])
            code=f"new{i}"
            start=rng.choice([7,8,9,10,11,13,16,17])
            d["patterns"][code]=[slot(rng.choice("MTW"),f"{start:02d}:00",f"{start+1:02d}:00")]
            s["options"].append(option("alt",code,"R","T",3))
        verify(d,*rng.choice([(1,1),(2,1),(1,2)]))
