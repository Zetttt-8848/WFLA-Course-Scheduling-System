"""Exhaustive tiny contacts used to check grouping, exact color and protection limitations."""
from itertools import combinations,product
from random import Random

import pytest

from .blocks import compress,restrictions,guide_lp,integer_plan,match
from .safe_bounds import replay,witness,restore_original
from .check import check_mapping
from .fixed_rooms import construct
from .pressure import periods,layers
from .verify_restore import occupancy
from .test_fixed_rooms import item
from .test_pressure import rooms


def setup(rows,supply):
    parts=periods(rows,"separate")
    groups,_=layers(parts)
    return compress(construct(parts,groups),supply),groups,check_mapping(rows,parts,groups,"separate")


def enumeration(actual,supply):
    for assignments in product([None]+[r["room_id"] for r in supply],repeat=len(actual)):
        try:
            occupancy(actual,supply,assignments)
        except ValueError:
            continue
        yield list(assignments)


def subsets(values):
    return (set(x) for j in range(len(values)+1) for x in combinations(values,j))


def test_capacity_prefix_and_required_suffix_equal_explicit_matching():
    for caps in ([4,6,8],[2,5,5],[4,4,8],[3,3]):
        supply=rooms(caps)
        a,_,actual=setup([item(k,v,["2026-09-02"]) for k,v in enumerate((3,4,6,8))],supply)
        assert len(a.members)==1
        possible=list(enumeration(actual,supply))
        for keep in subsets(range(4)):
            allows={frozenset(k for k in p if k is not None) for p in possible
                    if all(p[i] is not None for i in keep)}
            for selected in subsets([x["room_id"] for x in supply]):
                z={(0,c):sum(c==caps[int(k)] for k in selected) for c in a.bands}
                agrees=True
                for ids,lo,hi in restrictions(a,keep,z):
                    val=sum(z[k] for k in ids)
                    if val<lo or hi is not None and val>hi:
                        agrees=False
                assert agrees==(frozenset(selected) in allows)
                if agrees:
                    pick=match(a,0,sorted(selected),[None]*4,keep,set())
                    assert set(pick.values())==selected and keep<=set(pick)


def test_rounding_rebuilds_permanent_rooms_and_refuses_odd_cycle():
    dates=[f"2026-10-{i+1:02}" for i in range(5)]
    rows=[item(i,10,[dates[i],dates[(i+1)%5]]) for i in range(5)]
    supply=rooms([10,10])
    data,_,actual=setup(rows,supply)
    assert len(data.members)==5
    guide=["0","1","0","1",None]
    x,log=guide_lp(data,guide,set(),5)
    assert log["suggested"]==pytest.approx(5)
    options=dict(original=guide,safe=set(),affected=set(),protected=set(),seconds=3,memory=256,seed=2)
    plan,log=integer_plan(data,guide,x,variant="tight",minimum=5,**options)
    assert plan is None and log["status"]=="INFEASIBLE"
    plan,log=integer_plan(data,guide,x,variant="union",minimum=4,**options)
    assert occupancy(actual,supply,plan)["missing"]==1


def test_protected_bound_can_be_stronger_than_unrestricted_bound():
    # The protected meeting straddles both dates. Keeping it denies two
    # one-day requests, but dropping it would allow both to use the one room.
    a,b="2026-10-05","2026-10-06"
    supply=rooms([10])
    data,groups,actual=setup([item(0,8,[a,b]),item(1,8,[a]),item(2,8,[b])],supply)
    central=next(i for i,x in enumerate(actual) if len(x["dates"])==2)
    prior=["closed"]*3
    prior[central]="0"
    safe={central}
    proofs,_=witness(data.graph,groups,supply,safe,set())
    block=replay(actual,supply,prior,proofs)
    assert block["minimum_total"]==2 and block["recovery_ceiling"]==0
    assert min(p.count(None) for p in enumeration(actual,supply))==1
    active=["0" if i==central else None for i in range(3)]
    values,_=guide_lp(data,active,safe,4)
    plan,_=integer_plan(data,active,values,variant="tight",minimum=1,original=prior,
                        safe=safe,affected=set(range(3))-safe,protected=safe,seconds=4,memory=256,seed=4)
    assert plan==active
    proofs["affected"][0]["minute"]=1439
    with pytest.raises(ValueError):
        replay(actual,supply,prior,proofs)


def test_simultaneous_returns_match_exhaustive_maximum_and_recovery_limits():
    rng=Random(6531)
    dates=["2026-10-01","2026-10-02","2026-10-05"]
    for _ in range(12):
        rows=[item(i,rng.choice((8,11)),rng.sample(dates,rng.choice((1,2)))) for i in range(4)]
        original=rooms([10,12,12])
        supply=original[:2]
        data,groups,actual=setup(rows,supply)
        old=rng.choice(list(enumeration(actual,original)))
        safe={i for i,r in enumerate(old) if r in {"0","1"}}
        affected={i for i,r in enumerate(old) if r=="2"}
        unsupported={i for i,r in enumerate(old) if r is None}
        valid=[p for p in enumeration(actual,supply) if all(p[i] is not None for i in safe)]
        proof,_=witness(data.graph,groups,supply,safe,unsupported)
        count=replay(actual,supply,old,proof)
        assert count["minimum_total"]<=min(p.count(None) for p in valid)
        assert count["recovery_ceiling"]>=max(sum(p[i] is not None for i in affected) for p in valid)
        for base in valid:
            result,changes=restore_original(data.graph,base,old,safe)
            assert result in valid
            eligible=[p for p in valid if all(x==base[i] or i in safe and x==old[i] for i,x in enumerate(p))]
            assert changes["returned"]==max(sum(x!=base[i] for i,x in enumerate(p)) for p in eligible)

def test_end_to_end_protected_holdout_and_altered_room_assignment():
    from copy import deepcopy
    from .band_search import optimize
    from .band_verify import verify
    from .band_trial import original,DESIGN
    from .restore import rebuild
    assert original()==DESIGN["reference_registration"]
    a,b="2026-10-05","2026-10-06"
    supply=rooms([10])
    data,groups,actual=setup([item(0,8,[a,b]),item(1,8,[a]),item(2,8,[b])],supply)
    central=next(i for i,x in enumerate(actual) if len(x["dates"])==2)
    normal=["closed"]*3
    normal[central]="0"
    for prior in (None,normal):
        base,_=rebuild(data.graph,groups,actual,supply,[None]*3,prior)
        result,log=optimize(data.graph,groups,actual,supply,prior,base)
        scores=verify(actual,supply,prior,base,result,log)
        assert scores["policies"]["global"]["missing"]==1
        if prior:
            for policy in ("protected","recovery"):
                stats=scores["policies"][policy]
                assert stats["exact_protected"] and stats["missing"]==2
                assert not stats["recovered"] and not stats["unrelated_lost"]
        bad=deepcopy(result)
        bad["plans"]["global"][0]="closed"
        with pytest.raises(ValueError):
            verify(actual,supply,prior,base,bad,log)
