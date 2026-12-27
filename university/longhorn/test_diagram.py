"""Exhaustive comparison on dependent requirements with sparse and dense conflicts."""
from collections import Counter
from itertools import combinations,product
import random

import pytest

from .diagram import compile_graph,independent_totals


def test_equal_states_keep_multiplicity_and_random_access():
    layers=[[f"{slot}-{v}" for v in range(20)] for slot in range(8)]
    g=compile_graph(layers,lambda x,y:True)
    assert g.total==20**8 and len(g.suffix)==8
    assert set(g.marginals().values())=={20**7}
    assert g.route(0)==tuple(layer[0] for layer in layers)
    assert g.route(g.total-1)==tuple(layer[-1] for layer in layers)
    for k in (-1,g.total,0.0,True):
        with pytest.raises(ValueError):
            g.route(k)


def test_every_path_and_every_marginal_against_exhaustive_search():
    rng=random.Random(261251)
    for _ in range(70):
        layers=[[f"{s}-{v}" for v in range(rng.randint(1,4))] for s in range(rng.randint(2,6))]
        forbidden={frozenset((x,y)) for l,r in combinations(layers,2) for x in l for y in r
                   if rng.randint(0,4)==0}
        def legal(x,y):
            return frozenset((x,y)) not in forbidden
        truth={p for p in product(*layers) if all(legal(x,y) for x,y in combinations(p,2))}
        g=compile_graph(layers,legal)
        assert len(truth)==g.total==independent_totals(layers[::-1],legal)
        assert {g.route(k) for k in range(g.total)}==truth
        counts=Counter(x for p in truth for x in p)
        assert all(counts[k]==v for k,v in g.marginals().items())
        assert g.report()["no_support"]==sum(map(len,layers))-len(counts)


def test_empty_slot_and_duplicate_registration():
    assert compile_graph([[1],[],[2]],lambda x,y:True).total==0
    assert compile_graph([[]],lambda x,y:True).report()["no_support"]==0
    assert independent_totals([[],[1]],lambda x,y:True)==0
    with pytest.raises(ValueError):
        compile_graph([[1],[1]],lambda x,y:True)
