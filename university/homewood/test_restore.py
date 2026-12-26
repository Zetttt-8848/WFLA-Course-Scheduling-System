from copy import deepcopy
from itertools import product
from random import Random
import pytest

from .check import check_mapping
from .pressure import periods,layers
from .fixed_rooms import construct
from .test_fixed_rooms import item
from .test_pressure import rooms
from .loss_bounds import replay,PRECISION
from .restore import rebuild
from .verify_restore import verify,occupancy


def prepare(raw):
    items=periods(raw,"separate")
    sets,_=layers(items)
    actual=check_mapping(raw,items,sets,"separate")
    return construct(items,sets),sets,actual


def test_multiplier_certificate_accounts_for_double_counted_losses():
    a,b="2026-09-09","2026-09-16"
    _,_,actual=prepare([item(0,1,[a,b]),item(1,1,[a]),item(2,1,[b])])
    proof=[dict(date=d,minute=630,threshold=1,weight=PRECISION) for d in (a,b)]
    report=replay(actual,rooms([1]),proof)
    assert report["lower"]==1 and report["overcount"]==PRECISION
    assert replay(actual,rooms([1]),[proof[0]]*3)["lower"]<=1
    with pytest.raises(ValueError):
        replay(actual,rooms([1]),[dict(proof[0],weight=-1)])


def test_odd_cycle_with_no_room_for_all_does_not_turn_into_a_proof():
    dates=[f"2026-09-{10+i}" for i in range(5)]
    g,layers,actual=prepare([item(i,10,[dates[i],dates[(i+1)%5]]) for i in range(5)])
    r=rooms([10,10])
    old=["0","1","0","1",None]
    output,log=rebuild(g,layers,actual,r,old)
    result=verify(actual,r,old,None,output,log)
    assert result["proof"]["lower"]==0
    assert result["policies"]["global"]["missing"]==1
    assert not result["policies"]["global"]["exact_count"]


def test_proofs_and_closure_scope_against_exhaustive():
    rng=Random(260901)
    dates=["2026-09-07","2026-09-14","2026-09-21","2026-09-28"]
    for _ in range(18):
        raw=[item(i,rng.randint(1,6),rng.sample(dates,rng.randint(1,3))) for i in range(5)]
        g,sets,actual=prepare(raw)
        empty=[None]*len(raw)
        initial=None
        for supply in (rooms([3,6]),rooms([3])):
            output,log=rebuild(g,sets,actual,supply,empty,initial)
            result=verify(actual,supply,empty,initial,output,log)
            best=len(raw)
            local_best=len(raw)
            for candidate in product([None,*[r["room_id"] for r in supply]],repeat=len(raw)):
                try:
                    occupancy(actual,supply,candidate)
                except ValueError:
                    continue
                best=min(best,candidate.count(None))
                if initial and all(x==y or x=="1" for x,y in zip(initial,candidate)):
                    local_best=min(local_best,candidate.count(None))
            assert result["proof"]["lower"]<=best<=result["policies"]["global"]["missing"]
            if initial:
                assert result["policies"]["local"]["missing"]==local_best
                tamper=deepcopy(output)
                tamper["plans"]["local"][0]="1"
                with pytest.raises(ValueError):
                    verify(actual,supply,empty,initial,tamper,log)
            initial=output["plans"]["global"]


def test_local_repair_cannot_move_a_surviving_period_or_open_a_previous_deficit():
    date="2026-09-08"
    g,sets,actual=prepare([item(0,2,[date]),item(1,1,[date]),item(2,1,[date])])
    initial=["closed","0",None]
    r=rooms([2,1])
    output,log=rebuild(g,sets,actual,r,[None]*3,initial)
    metrics=verify(actual,r,[None]*3,initial,output,log)
    assert metrics["policies"]["local"]["recovered"]==0
    assert metrics["policies"]["protected"]["recovered"]==1
    assert metrics["policies"]["protected"]["unrelated_moved"]==1
    assert metrics["policies"]["protected"]["unrelated_lost"]==0
    assert not metrics["policies"]["protected"]["target_met"]
