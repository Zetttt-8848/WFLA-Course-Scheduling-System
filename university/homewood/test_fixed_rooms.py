"""Fixed classroom assignment can need more resources than simultaneous matchings."""
from copy import deepcopy
from itertools import product
from random import Random

import pytest

from .check import check_mapping
from .pressure import periods,layers,evaluate
from .fixed_rooms import construct,allocate,check_witness
from .test_pressure import example,rooms


def problem(data,supply,identity="separate"):
    requests=periods(data,identity)
    groups,overview=layers(requests)
    rebuilt=check_mapping(data,requests,groups,identity)
    lower=evaluate(requests,groups,supply)[0]["peak_missing"]
    graph=construct(requests,groups)
    plan,log=allocate(graph,supply,lower)
    checked=check_witness(rebuilt,supply,plan)
    assert checked["expanded"]["missed_periods"]==checked["zero"]["overflow_periods"]==0
    assert len(plan["overflow"])==log["upper"]
    return lower,plan,log,rebuilt,graph


def item(i,seats,days):
    return dict(course="x"+str(i),section="01",section_max=seats,
        intervals=[dict(component="Lecture",start="10:00",end="11:00",calendar_dates=days)])


def test_odd_cycle_requires_one_more_room_than_time_slices():
    dates=[f"2026-10-0{i+1}" for i in range(5)]
    data=[item(i,10,[dates[i],dates[(i+1)%5]]) for i in range(5)]
    low,plan,log,rows,_=problem(data,rooms([10,12]))
    assert low==0 and log["lower"]==log["upper"]==1 and log["cp_sat"]["status"]=="INFEASIBLE"
    broken=deepcopy(plan)
    broken["expanded"][0]=broken["expanded"][1]
    with pytest.raises(ValueError):
        check_witness(rows,rooms([10,12]),broken)
    broken=deepcopy(plan)
    broken["zero"][0]=broken["overflow"][0]
    with pytest.raises(ValueError,match="Unknown"):
        check_witness(rows,rooms([10,12]),broken)
    with pytest.raises(ValueError):
        check_witness(rows,rooms([1,2]),plan)


def test_classroom_reuse_and_known_aliases_are_separate_from_seat_entitlements():
    data=example()
    args=dict(co_listed=("A","B"))
    a,b=item("A",6,["2026-09-09"]),item("B",5,["2026-09-09"])
    data.extend([dict(a,**args),dict(b,**args)])
    _,_,_,rows,_=problem(data,rooms([10,15,12]),"joint_lectures")
    assert any(r["source"]=={5,6} and r["amount"]==11 for r in rows)
    _,_,_,separate,_=problem(data,rooms([10,15,12]),"separate")
    assert all(len(r["source"])==1 for r in separate)


def test_minimum_overflow_interval_contains_exhaustive_room_assignments():
    rng=Random(20261226)
    dates=["2026-09-03","2026-09-04","2026-09-10","2026-09-11"]
    exact=0
    for _ in range(35):
        data=[item(i,rng.randint(1,8),rng.sample(dates,rng.randint(1,3))) for i in range(5)]
        supply=rooms([3,7])
        _,_,log,rows,g=problem(data,supply)
        def attainable(increment):
            caps=[r["capacity"] for r in supply]+[460]*increment
            choices=[[i for i,cap in enumerate(caps) if cap>=row["amount"]] for row in rows]
            for plan in product(*choices):
                if all(not set(a["dates"])&set(b["dates"]) or plan[i]!=plan[j]
                       for i,a in enumerate(rows) for j,b in enumerate(rows[:i])):
                    return True
            return False
        actual=next(n for n in range(len(rows)+1) if attainable(n))
        assert log["lower"]<=actual<=log["upper"]
        assert log["exact"]==(log["upper"]==log["lower"])
        exact+=log["exact"]
    assert exact==35

def test_interrupted_run_keeps_each_original_and_refuses_tampering(tmp_path,monkeypatch):
    from . import semester as lab
    from ..campus.protocol import digest
    from ..campus.runner import read
    import json
    data=example()
    def source(_):
        return {d:data for d in lab.VERSION["demand"]},{"held":0}
    def cases():
        for d in lab.VERSION["demand"]:
            for identity in lab.STUDY["scenarios"]:
                for x in (None,"Alpha"):
                    available=rooms([8,15] if x else [8,15,19])
                    yield dict(capacity="index",demand=d,identity=identity,closed=x,
                               rooms=len(available),room_hash=digest(available),seats=sum(r["capacity"] for r in available),
                               scenario_id=d+"-"+identity+"-"+(x or "normal")),available
    monkeypatch.setattr(lab,"amendments",source)
    monkeypatch.setattr(lab,"panels",cases)
    where=tmp_path/"semester"
    base=tmp_path/"summary.json"
    one=lab.process("run",tmp_path,where,base)
    assert lab.process("resume",tmp_path,where,base)==one
    assert lab.process("collect",tmp_path,where,base)==one
    assert lab.process("verify",tmp_path,where,base)==one
    lab.workbook(one,tmp_path/"results.xlsx")
    row=one["payload"]["results"][0]["data"]
    path=where/(row["arm"]["scenario_id"]+".json")
    local=read(path)
    local["assignments"]["zero"][0]="absent"
    path.write_text(json.dumps(local),encoding="utf8")
    with pytest.raises(ValueError,match="Unknown"):
        lab.process("verify",tmp_path,where,base)
