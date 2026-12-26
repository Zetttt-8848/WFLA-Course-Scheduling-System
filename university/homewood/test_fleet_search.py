from itertools import product,combinations
from random import Random

import pytest

from .fleet_search import search
from .fleet_check import confirmed
from .fleet_bounds import ARCHIVE as BOUNDS, validate as lower
from .fleet_trial import ARCHIVE, read, validate


def matches(choices,allowed,conflicts,budget):
    domains=[[None]+[("home",v) for v in choices[i]]+[("reserve",j) for j in range(allowed[i])]
             for i in sorted(choices)]
    for plan in product(*domains):
        if plan.count(None)>budget:
            continue
        if not any(plan[i] is not None and plan[i]==plan[j] for i,j in conflicts):
            return True
    return False


def test_projection_and_distinct_capacity_colors_agree_with_exhaustion():
    rng=Random(261232)
    for _ in range(56):
        population=range(rng.randrange(1,7))
        local={i:{r for r in ("x","y") if rng.randrange(3)==0} for i in population}
        allowed={i:rng.randrange(4) for i in population}
        conflicts=[g for g in combinations(population,2) if rng.randrange(2)]
        budget=rng.randrange(2)
        result,logs=search(local,allowed,conflicts,budget)
        assert bool(result)==matches(local,allowed,conflicts,budget)
        assert logs
    # The single large room can be reused by 1 and 2 on separate days.
    # A forced canonical order in the first clique would cut off the only coloring.
    assert search({0:set(),1:set(),2:set()},{0:2,1:1,2:1},[(0,1),(0,2)],0)[0]
    assert not search({i:set() for i in range(3)},dict.fromkeys(range(3),2),
                      [(0,1),(1,2),(2,0)],0)[0]


def test_daily_occupancy_and_unaffected_protection():
    actual=[dict(amount=k,begin=0,end=50,source=("i",),dates=["2026-01-01","2026-01-08"])
            for k in [12,30,10]]
    old=["closed-1","closed-2","stay"]
    rooms=[dict(room_id="stay",capacity=40)]
    given=dict(affected=2,lower=2,target=100,required=2,previous_missing=0)
    one="hypothetical-reserve-001"
    two="hypothetical-reserve-002"
    def audit(p):
        return confirmed(actual,rooms,old,given,[30,12],p)
    assert audit([two,one,"stay"])["recovered"]==2
    for plan in ([one,two,"stay"],[two,one,None],[one,one,"stay"],old,[None,one,"stay"]):
        with pytest.raises(ValueError):
            audit(plan)


def test_common_upper_must_cover_all_arms():
    floors=lower(read(BOUNDS))
    result=validate(read(ARCHIVE))
    assert sum(floors["95"])==637 and sum(floors["100"])==1047
    assert result["100"]["exact"] and result["100"]["seats"]==1047
    assert not result["95"]["exact"] and result["95"]["unresolved"]==13
    assert result["95"]["seats"]==1830
