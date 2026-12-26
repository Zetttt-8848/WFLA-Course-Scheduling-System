from random import Random

import pytest

from .pressure import Period
from .test_reserve_plan import instance,exhaustive
from .color_repair import recover,color
from .color_trial import confirm


def test_weekly_cliques_do_not_shortcut_fixed_room_coloring():
    days=("2026-09-01","2026-09-02","2026-09-03")
    terms=[Period(((i,0),),30,10,20,tuple(d for d in days if d!=skip)) for i,skip in enumerate(days)]
    graph,_,actual=instance(terms)
    prior=["A","B","C"]
    assert color(graph,{0,1,2},2)[0] is None
    failed,log=recover(graph,[],prior,0,2)
    assert failed is None and log[0]["color"]["status"]=="INFEASIBLE"
    success,log=recover(graph,[],prior,0,3)
    task=dict(affected=3,required=3,lower=3,prior_missing=0)
    assert confirm(success,actual,[],prior,task)["recovered"]==3
    success["plan"][1]=success["plan"][0]
    with pytest.raises(ValueError):
        confirm(success,actual,[],prior,task)


def test_fixed_room_candidates_against_full_enumeration():
    rng=Random(142)
    for _ in range(28):
        rooms=[rng.choice([10,20,30]) for i in range(rng.randrange(3))]
        active=[dict(room_id=f"active{k}",capacity=c) for k,c in enumerate(rooms)]
        days=["2026-10-05","2026-10-07","2026-10-12"]
        n=rng.randrange(2,6)
        items=[]
        for i in range(n):
            begin=rng.randrange(5)
            items.append(Period(((i,0),),rng.randrange(1,5)*10,begin,begin+rng.randrange(1,5),
                        tuple(sorted(rng.sample(days,rng.randint(1,3))))))
        graph,_,actual=instance(items)
        prior=["lost"+str(i) for i in range(n)]
        best=exhaustive(items,rooms)
        answer,logs=recover(graph,active,prior,0,best)
        assert answer is not None
        task=dict(affected=n,required=n,lower=best,prior_missing=0)
        assert confirm(answer,actual,active,prior,task)["recovered"]==n
        if best:
            assert recover(graph,active,prior,0,best-1)[0] is None
