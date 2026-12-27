"""Small, fully enumerable clashing room choices, including time-separable choices."""
from itertools import product, permutations
from types import SimpleNamespace
from time import monotonic
from random import Random

from .calendar import Bundle, Calendar
from .audit import Independent
from .test_calendar import toy
from .move import events, fitting, MODES
from .decompose import solve, prefix, quality, reduced, schedule


def test_all_three_by_three_blocker_graphs():
    choices = ("A","B","C")
    for masks in product(range(8),repeat=3):
        rivals = {key:{j for j in range(3) if (masks[i]>>j)&1} for i,key in enumerate(choices)}
        wanted = 3
        for n in (1,2,3):
            if not any(all(p[j] in rivals[choices[j]] for j in range(n))
                       for p in permutations(range(3),n)):
                wanted = n
                break
        assert prefix(choices,rivals)==choices[:wanted]


def _brute(campus, options):
    top = (0,0,0,0)
    for destinations in product(*[(None,*opts) for opts in options.values()]):
        occupied = {}
        for k,t in zip(options,destinations,strict=True):
            if t is None:
                continue
            prior = occupied.get(t,0)
            b = campus.bundles[k].bits
            if b & prior:
                break
            occupied[t] = prior | b
        else:
            plan = {k:t for k,t in zip(options,destinations,strict=True) if t}
            top = max(top,quality(campus,plan))
    return top


def test_pruning_and_cost_order_against_cartesian_product():
    rng = Random(261227)
    reductions, transfers = 0, 0
    for case in range(48):
        rooms = {q:dict(capacity=1+i//2,building="destination")
                 for i,q in enumerate(["1","2","3"])}
        bundles,opts = {},{}
        for j in range(4):
            k = "B"+str(j)
            rooms[k] = dict(capacity=1,building="closed")
            bits = rng.randint(1,7)
            ug = rng.randint(0,7) & bits
            bundles[k] = Bundle(k,k,(k,),bits,ug)
            opts[k] = tuple(q for q in ("1","2","3") if rng.randrange(5))
        small = SimpleNamespace(bundles=bundles,rooms=rooms)
        filtered,_,size = reduced(small,opts)
        reductions += size["retained"]<size["initial"]
        expected = _brute(small,opts)
        assert expected==_brute(small,filtered)
        found = solve(small,opts,monotonic()+5)
        assert quality(small,found["mapping"])==expected
        assert found["coverage_proved"] and found["status"] in ("DIRECT","OPTIMAL")
        transfers += len(found["mapping"])
    assert reductions and transfers


def test_daily_reconstruction_for_each_method():
    camp = Calendar(toy())
    checker = Independent(toy())
    available = fitting(camp)
    for e,mode in product(events(camp),MODES):
        trial = schedule(camp,available,e,mode)
        result = checker.review(e.name,mode,trial)
        assert result["score"]==trial["objectives"]
        assert result["available_choices"]==trial["reduction"]["initial"]
