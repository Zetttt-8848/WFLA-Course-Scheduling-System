"""Reference enumeration of tiny graphs, clashes, peaks and incorrect witnesses."""
from __future__ import annotations
from itertools import combinations, product
from math import comb
import pytest

from .audit import audit, proof, rebuild, reconcile
from .balance import balance, floors
from .coloring import build
from .dense import find
from .fixed import separate
from .resolve import cases, check, palette, registry, timed


def data(baskets):
    levels = ["0"]*len(baskets)
    g = build(baskets,levels,"joint")
    ref = rebuild(baskets,levels,"joint")
    reconcile(ref,g)
    return g,ref


def test_all_graphs_up_to_five_vertices():
    # Every graph is realizable by taking one two-node basket per desired
    # edge. Singleton baskets retain vertices with no neighbors.
    graphs = 0
    for n in range(1,6):
        edges = list(combinations(range(n),2))
        groups = [p for k in range(n,0,-1) for p in combinations(range(n),k)]
        assert len(edges) == comb(n,2)
        for masks in product((False,True),repeat=len(edges)):
            actual = {edge for edge,flag in zip(edges,masks) if flag}
            g,ref = data([(v,) for v in range(n)] + sorted(actual))
            oracle = next(len(p) for p in groups if all(x in actual for x in combinations(p,2)))
            found, trace = find(g)
            assert trace["exhausted"]
            assert proof(ref,found,[1,2,3])["size"] == oracle
            graphs += 1
    assert graphs == 1099


def test_clique_larger_than_longest_basket():
    g, ref = data(list(combinations(range(5),2)))
    found, _ = find(g)
    assert len(found) == 5 and max(map(len,ref.people)) == 2
    assert palette(g,ref,4,found)["status"] == "clique_excludes_separation"
    full = palette(g,ref,5,found)
    assert full["slots_exact"] and full["dispersion_exact"] and full["peak_exact"]
    assert full["result"]["peak"] == 4


def test_odd_cycle_not_certified_by_clique():
    g,ref = data([(0,1),(1,2),(2,3),(3,4),(0,4)])
    w, _ = find(g)
    assert len(w) == 2
    _,out,trace = separate(g,2,w,move_limit=40)
    assert trace["stop"] == "moves" and trace["moves"] == 40
    assert audit(ref,out,2)[0]["edges"] == 1
    valid = palette(g,ref,3,w)
    assert valid["status"] == "clear" and not valid["slots_exact"]


@pytest.mark.parametrize("baskets,limit",[
    ([(1,)]*20+[(2,),(3,),(2,3)],3),
    ([(i,) for i in range(8)],3),
    ([(1,2,3),(2,4),(3,4),(3,5),(2,5)],4),
    ([(0,1),(0,2),(1,2),(3,4),(4,5),(5,6)],3)])
def test_true_lower_bounds_and_preservation(baskets,limit):
    g, ref = data(baskets)
    witness, _ = find(g)
    _,proper,_ = separate(g,limit,witness)
    assigned,trace = balance(g,proper,limit)
    before = audit(ref,proper,limit)[0]
    after = audit(ref,assigned,limit)[0]
    assert after["edges"] == 0 and after["peak"] <= before["peak"]
    assert after["dispersion"] <= before["dispersion"]
    optimum = [float("inf"),float("inf")]
    for grid in product(range(limit),repeat=g.nodes):
        if any(grid[u]==grid[v] for u,v in ref.weight):
            continue
        sizes = [0]*limit
        for i,t in enumerate(grid):
            sizes[t] += ref.sizes[i]
        optimum[0] = min(optimum[0], max(sizes))
        optimum[1] = min(optimum[1], sum(n**2 for n in sizes))
    assert trace["peak_bound"] <= optimum[0] <= after["peak"]
    assert trace["dispersion_bound"] <= optimum[1] <= after["dispersion"]
    if max(g.sizes) == 20:
        assert after["peak"] == trace["peak_bound"] == 20


def test_two_class_exchange_improves_no_single_move():
    # Occupancies 8 and 6. All four classes are too large for a single
    # strict move. Exchanging a four-person and three-person class works.
    g,ref = data([(0,)]*4+[(1,)]*4+[(2,)]*3+[(3,)]*3)
    result,stats = balance(g,(0,0,1,1),2)
    assert stats["moves"] == 0 and stats["swaps"] == 1
    assert audit(ref,result,2)[0]["occupancy"] == [7,7]
    assert floors(14,4,2) == {"peak":7,"dispersion":98}


def test_corrupt_projection_and_nonseparation():
    g,ref = data([(1,2),(2,3),(3,0)])
    with pytest.raises(ValueError):
        proof(ref,(0,1,2),[2])
    with pytest.raises(ValueError):
        balance(g,(0,0,1,1),2)
    with pytest.raises(ValueError):
        audit(ref,(0,1,1),2)
    case = dict(scope="joint",slots=3)
    _,measured = timed(g,ref,case,find(g)[0])
    check(measured,case)
    for bad in (dict(measured,pass_95=True),dict(measured,in_time=False),dict(measured,receipt="changed")):
        with pytest.raises(ValueError):
            check(bad,case)


def test_registered_rows_are_distinct():
    snapshot = registry()
    assert snapshot["workers"] == 1 and snapshot["pass_95"] is None
    assert len(snapshot["cases"]) == len({tuple(c.items()) for c in cases()}) == 28
