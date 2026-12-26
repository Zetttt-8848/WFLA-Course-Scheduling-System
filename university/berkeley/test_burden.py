"""Compare the two flow modes with exhaustive finite matchings and a corrupted witness."""
from collections import Counter
from itertools import product
from random import Random

import pytest

from .burden_model import allocate
from .burden_check import no_improvement


def test_six_level_lexicographic_flow_against_enumeration():
    rng=Random(261235)
    for _ in range(90):
        n=rng.randint(1,6)
        students=list(range(n))
        rooms="xyz"
        free={k:rng.randrange(3) for k in rooms}
        extra={k:rng.randrange(3) for k in rooms}
        group={i:{k:tuple(rng.randint(0,b) for b in (1,1,250,14,7,1)) for k in rooms if rng.randrange(3)}
               for i in students}
        for i,allowed in group.items():
            if not allowed:
                allowed["x"]=(0,0,0,0,0,1)
        def bill(assignment):
            return tuple(map(sum,zip(*(group[i][k] for i,k in assignment.items()),strict=True)))
        candidates=[]
        for picks in product(*(group[i] for i in students)):
            count=Counter(picks)
            if any(count[k]>free[k]+extra[k] for k in rooms):
                continue
            added=sum(max(0,count[k]-free[k]) for k in rooms)
            candidates.append((added,bill(dict(enumerate(picks)))))
        if not candidates:
            continue
        budget,opt=min(candidates)
        answer,status=allocate(group,free,extra,budget)
        assert bill(answer)==opt and status["status"]=="OPTIMAL"
        no_improvement(answer,group,free,extra)


def test_independent_residual_check_rejects_feasible_but_dominated_swaps():
    good=(0,0,0,0,0,0)
    high=(1,1,15,0,0,0)
    graph={0:{"x":high,"y":good},1:{"x":good,"y":high}}
    seats={"x":1,"y":1}
    zero={"x":0,"y":0}
    with pytest.raises(ValueError,match="Negative"):
        no_improvement({0:"x",1:"y"},graph,seats,zero)
    no_improvement({0:"y",1:"x"},graph,seats,zero)
    # Residual capacity in a different section of the same payment class.
    with pytest.raises(ValueError,match="Negative"):
        no_improvement({0:"x"},{0:graph[0]},zero,seats)
    # The nominally better swap would require unavailable additional approvals.
    no_improvement({0:"x"},{0:graph[0]},{"x":1,"y":0},zero)
