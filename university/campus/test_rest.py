from random import Random
from itertools import product
from ortools.sat.python import cp_model

from .fixtures import concentration,option,slot,building
from .test_retime import verify
from .rest import _space,losses


def test_protecting_students_and_teachers_can_still_reduce_peak():
    for side in ("student","teacher","both"):
        d=concentration(6,side)
        _,plan,before,after=verify(d,rest=True)
        assert plan["open"]=={"A1":"block","B1":"spread","C1":"spread"}
        assert not list(losses(before,after))


def test_avoid_weekday_and_preserve_pace_individually():
    d=concentration(3)
    d["students"][1]["preferences"]=dict(avoid_days=["T"])
    _,plan,_,_=verify(d,rest=True)
    assert plan["open"]["B1"]=="block" and plan["open"]["C1"]=="spread"
    d["students"][2]["preferences"]=dict(pace="compact")
    prior,plan,_,_=verify(d,rest=True)
    assert plan==prior


def test_protect_teachers_actual_preparation_windows():
    d=concentration(2)
    d["teachers"][0].update(available=[slot("M","09:00","17:00"),slot("TW","09:00","13:00")],
                            unavailable=[slot("W","12:00","12:30")])
    prior,plan,before,after=verify(d,rest=True)
    assert before["instructor"]["people"]["T"]["prep_window_min"]==300
    assert plan==prior
    assert not list(losses(before,after))


def test_explicit_cuts_when_moving_middle_class_introduces_a_long_gap():
    d=concentration(3)
    d["patterns"]["M1"]=[slot("M","09:00","10:00")]
    d["patterns"]["M2"]=[slot("M","10:30","11:30")]
    d["patterns"]["M3"]=[slot("M","12:00","13:00")]
    d["sections"][2]["locked"]="block"
    _,_,before,after=verify(d)
    assert {k for r,u,k in losses(before,after)}=={"long_gaps"}
    prior,plan,_,_=verify(d,rest=True)
    assert plan==prior


def test_exact_free_window_with_blocking_walks_and_unavailability():
    for left,right,length in [(100,165,30),(100,160,30),(115,125,11),(95,135,40)]:
        spans=[(67,104),(118,127),(128,140),(155,170)]
        for bits in product([0,1],repeat=4):
            model=cp_model.CpModel()
            variables=[model.new_bool_var("event") for _ in bits]
            for var,value in zip(variables,bits):
                model.add(var==value)
            skip=model.new_bool_var("no class")
            model.add(skip==0)
            _space(model,[(a,b,x) for (a,b),x in zip(spans,variables)]+[(143,144,None)],
                   [(left,right)],length,skip)
            expected=any(all(not enabled or a>=t+length or b<=t
                             for (a,b),enabled in [*zip(spans,bits),((143,144),1)])
                         for t in range(left,right-length+1))
            solver=cp_model.CpSolver()
            solver.parameters.num_search_workers=1
            assert (solver.solve(model)==cp_model.OPTIMAL)==expected


def test_several_dates_walks_and_room_constraints_match_exhaustive_optimum():
    rng=Random(20641)
    for trial in range(14):
        d=concentration(2)
        d["rooms"].append(building("Q",10,"Second","North"))
        d["travel"]={"Centre":{"Second":15},"Second":{"Centre":20}}
        d["patterns"]["M2"]=[slot("M","10:25","11:25")]
        d["patterns"]["M3"]=[slot("M","11:50","12:50")]
        for o in d["sections"][1]["options"]:
            o["room"]="Q"
        if trial%2:
            d["students"][0]["preferences"]=dict(pace="spread",avoid_days=["W"])
        for i,s in enumerate(d["sections"]):
            s["intensity"]=rng.choice([2,4,5])
            code=f"new{i}"
            start=rng.choice([7,8,9,10,11,12,13,16,17])
            d["patterns"][code]=[slot(rng.choice("MTW"),f"{start:02d}:00",f"{start+1:02d}:00")]
            s["options"].append(option("alt",code,s["options"][0]["room"],"T",2))
        verify(d,*rng.choice([(1,1),(2,1),(1,2)]),rest=True)
