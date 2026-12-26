from itertools import combinations
from math import ceil
from random import Random

import pytest

from ..campus.protocol import digest
from ..campus.runner import read
from .reserve_refine import ARCHIVE,PREVIOUS,PRIOR,bound,compress,upper_charge,validate
from .reserve_ledger import records,progress_rows


def test_strong_rank_charge_equals_exhaustive_omission_cost():
    gen=Random(413)
    for _ in range(48):
        n=gen.randint(1,10)
        prices=[gen.randint(0,12) for _ in range(n)]
        for k in range(n+1):
            assert upper_charge(prices,k)==max(sum(s) for s in combinations(prices,k))
            assert upper_charge(prices,k)<=k*6+sum(max(0,p-6) for p in prices)
    for bad in (True,0.1,-1,5):
        with pytest.raises(ValueError):
            upper_charge([1,3],bad)


def test_counterexample_to_deducting_full_unit_per_omission():
    lines=[dict(ids=[i,i+3],weight=10,deficit=2) for i in range(3)]
    sig=dict(total_weights=30,weighted_deficit=60,allowance=1,unit=30,overcount=0,hash=digest(lines),
             cuts=len(lines),lower=1)
    hist=compress(lines,7,sig)
    assert hist==[[10,6],[0,1]]
    assert bound(hist,7,sig)["lower"]==ceil(50/30)==2
    with pytest.raises(ValueError):
        bound([[10,5],[0,1]],7,sig)
    with pytest.raises(ValueError):
        compress(lines[1:],7,sig)
    with pytest.raises(ValueError):
        bound([[10,7],[0,True]],8,sig)


def test_refinement_holds_every_baseline_and_discloses_residual_gaps():
    data=read(ARCHIVE),read(PREVIOUS),read(PRIOR)
    rows=list(records(*data))
    assert len(rows)==360
    for t,orig,refined in ((95,40,171),(100,180,180)):
        group=[r for r in rows if r["target_percent"]==t]
        assert len(group)==180
        assert sum(x["original_exact"] for x in group)==orig
        assert sum(x["refined_exact"] for x in group)==refined
        for x in group:
            assert x["original_lower"]<=x["refined_lower"]<=x["upper"]
            assert x["unclosed_gap"] in (0,1)
            assert 100*x["restored_without_expansion"]<t*x["affected"]<=100*x["recovered"]
            assert x["missing_after"]==x["previous_missing"]+x["remaining"]
    focus={x["target_percent"]:x for x in rows if x["scenario_id"]=="homewood-cleared-index-separate-krieger"}
    assert focus[95]["refined_lower"]==focus[95]["upper"]==11
    assert focus[100]["refined_lower"]==focus[100]["upper"]==12
    ledger=list(progress_rows())
    assert len(ledger)==720 and all(r.get(k) is None for r in ledger for k in
           ("N","K","pass_95","hard_violations","affected","recovered","newly_unserved"))
    data[0]["payload"]["rows"][0]["targets"]["95"]["lower"]+=1
    data[0]["hash"]=digest(data[0]["payload"])
    with pytest.raises(ValueError):
        validate(*data)
