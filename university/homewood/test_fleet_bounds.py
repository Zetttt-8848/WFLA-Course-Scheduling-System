from itertools import product
from random import Random
import pytest

from .pressure import Period
from .test_reserve_plan import instance
from .fleet_bounds import profile,project
from .reserve_check import independent


def arrangements(items,permanent,n,allow=0):
    sizes=sorted({p.seats for p in items}|{0})
    for extra in product(sizes,repeat=n):
        if tuple(sorted(extra,reverse=True))!=extra:
            continue
        rooms=permanent+list(extra)
        ok=[[i for i,c in enumerate(rooms) if c>=p.seats] for p in items]
        if allow:
            for x in ok:
                x.append(None)
        for choices in product(*ok):
            if choices.count(None)>allow:
                continue
            if not any(choices[i] is not None and choices[i]==choices[j] and p.start<q.end and
                       p.end>q.start and set(p.dates)&set(q.dates)
                       for i,p in enumerate(items) for j,q in enumerate(items[:i])):
                yield extra
                break


def test_componentwise_fleet_floors_bound_every_small_feasible_assignment():
    rng=Random(9543)
    for index in range(14):
        rooms=[rng.choice((15,30))]
        days=["2026-10-05","2026-10-06","2026-10-07"]
        items=[]
        for i in range(4):
            s=rng.randrange(9)
            items.append(Period(((i,0),),rng.choice((15,30,60)),s,s+rng.randrange(1,4),
                  tuple(sorted(rng.sample(days,rng.randint(1,3))))))
        graph,groups,actual=instance(items)
        old=["lost"+str(i) for i in range(4)]
        _,options=independent(actual,[dict(room_id="base",capacity=rooms[0])],old)
        records,proofs=project(graph,groups,actual,options)
        assert records==project(graph,groups,actual,options,proofs)[0]
        vector=profile(records,"100",4)
        assert profile(records,"95",4)==vector
        feasible=list(arrangements(items,rooms,4))
        assert feasible and all(all(k<=j for k,j in zip(vector,p,strict=True)) for p in feasible)


def test_one_miss_can_free_a_large_room_but_not_the_whole_inventory():
    items=[Period(((i,0),),35 if i else 80,1,3,("2026-10-05",)) for i in range(20)]
    graph,groups,actual=instance(items)
    opts={i:set() for i in range(20)}
    records,proofs=project(graph,groups,actual,opts)
    assert profile(records,"100",20)==[80]+[35]*19
    assert profile(records,"95",19)==[35]*19
    proofs[0]["proofs"]["100"][0]["minute"]=8
    with pytest.raises(ValueError):
        project(graph,groups,actual,opts,proofs)
