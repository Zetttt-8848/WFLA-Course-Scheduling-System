"""Enumerate tiny pricing problems, tamper with rosters and verify known physical constraints."""
from collections import Counter
from itertools import product
from random import Random

import pytest

from .retime_certificate import suggest, upper
from .retime_grid import design
from .retime_review import menu, enc
from .retime_run import encode, restore


def test_negative_intercept_for_mandatory_and_zero_option_for_unserved():
    caps={"x":2}
    rows=[(1,True,[(["x"],-3)]),(4,False,[(["x"],8)])]
    assert upper(caps,rows,{"x":8},1)==5
    assert upper(caps,rows,suggest(caps,rows))==5
    for bad in ({"x":-2},{"x":True},{"y":2},{"x":0},[]):
        with pytest.raises(ValueError):
            upper(caps,rows,bad)
    with pytest.raises(ValueError):
        upper(caps,[(1,True,[])],{})


def test_enumerate_complete_feasible_multiresource_choices():
    rng=Random(261237)
    trials=closed=0
    for _ in range(65):
        caps={k:rng.randrange(1,4) for k in "wxyz"}
        rows=[]
        universe=[]
        for _ in range(rng.randint(1,5)):
            required=rng.random()<0.5
            choices=[(rng.sample(list(caps),rng.randint(1,3)),rng.randint(-5,0) if required else 47)
                     for i in range(rng.randint(1,3))]
            rows.append((1,required,choices))
            universe.append(choices if required else [*choices,([],0)])
        scores=[]
        for result in product(*universe):
            used=Counter(k for opt,_ in result for k in opt)
            if all(n<=caps[k] for k,n in used.items()):
                scores.append(sum(v for _,v in result))
        if scores:
            bound=upper(caps,rows,suggest(caps,rows))
            assert bound>=max(scores)
            closed+=bound==max(scores)
            trials+=1
    assert trials>=30 and closed>=trials//2


def test_primary_coverage_then_harm_before_component_switches():
    n=125
    assert enc(n,1,n,2*n)>enc(n,0,0,0)
    assert enc(n,0,0,2*n)>enc(n,0,1,0)
    assert enc(n,1,2,1)>enc(n,1,2,2)


def test_chronological_clock_screen_and_exam_groups():
    info=design()
    assert len(info)==42
    assert [k for k,v in info.items() if v["admitted"]]==["posted__posted","M1500__posted","M1600__posted"]
    assert all(v["admitted"] == (not v["reasons"]) for v in info.values())
    a,b=info["M1500__posted"]["pair"]
    assert (a["contact"],a["final"]["date"],a["final"]["start"])==(2210,"2026-12-15",19*60)
    assert (b["contact"],b["final"]["date"])==(2080,"2026-12-14")
    assert all(2023<=int(t[:4])<=2025 or t=="2026-spring" for v in info.values() for m in v["pair"] for t in m["terms"])


def test_transfer_buffer_applied_after_clock_move():
    pair=("ECON 101A","ECON 140")
    for policy in ("isolate","lower_reported"):
        assert not menu(pair,policy,0,"posted__posted")
        assert len(menu(pair,policy,0,"M1500__posted"))==54
        assert len(menu(pair,policy,10,"M1500__posted"))==54
        assert len(menu(pair,policy,15,"M1500__posted"))==33
        assert not menu(pair,policy,0,"M1600__posted")
    with pytest.raises(ValueError):
        menu(pair,"isolate",0,next(k for k,v in design().items() if not v["admitted"]))


def test_strict_edit_codec_never_drops_incumbents():
    before=["A","","B"]
    after=["X","Y","B"]
    assert restore(before,encode(before,after))==after and before==["A","","B"]
    assert restore(before,None) is None
    for edits in ([[1,"X"],[1,"Y"]],[[0,""]],[[True,"x"]],[[0,"A"]],[[3,"x"]],[[-1,"b"]],[[2,"Y"],[0,"X"]]):
        with pytest.raises(ValueError):
            restore(before,edits)
