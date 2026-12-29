"""Exhaust every five-node graph. Tiny baskets stand in for the protected archive."""
from itertools import combinations
import pytest

from . import coloring, weights as w, weight_check as verify
from .audit import rebuild, reconcile


def example(n, edges):
    rows=[(x,) for x in range(n)]+list(edges)
    flags=["0"]*len(rows)
    g=coloring.build(rows,flags,"joint")
    ref=rebuild(rows,flags,"joint")
    reconcile(ref,g)
    return g,ref


def brute(n, edges, cost):
    return max(sum(cost[v] for v in range(n) if x>>v & 1) for x in range(1<<n)
               if all((x>>a & 1)+(x>>b & 1)<2 for a,b in edges))


def test_dual_pricing_on_all_five_node_graphs_and_partial_limits():
    n=5
    pairs=list(combinations(range(n),2))
    for mask in range(1<<len(pairs)):
        edges=[pair for i,pair in enumerate(pairs) if mask>>i&1]
        g,ref=example(n,edges)
        ids=tuple(range(n))
        local=w.masks(g,ids)
        original=verify.induced(ref,ids)
        assert tuple(map(frozenset,g.adjacent))==original
        for cost in ([0,1,2,3,7],[4,3,6,3,3]):
            best=brute(n,edges,cost)
            for limit in [0,1,2,70]:
                group,first=w.price(local,cost,limit)
                second_group,second=verify.partition(original,cost,limit)
                verify.stable(original,tuple(w.members(group)))
                assert sum(cost[i] for i in second_group)==second["lower"]
                for row in first,second:
                    assert row["lower"]<=best<=row["upper"]<=sum(cost)
                    assert row["nodes"]<=limit
                    assert (row["exact"] or limit<70 and row["stop"]=="nodes")


def test_odd_cycle_fractional_gain_on_an_induced_subgraph():
    g,ref=example(7,[(i,(i+1)%5) for i in range(5)]+[(5,6)])
    anchor=(0,1)
    for rule in ["anchored","core"]:
        ids=w.choose(g,anchor,rule,5)
        assert set(ids)==set(range(5)) and ids==verify.reselect(ref,anchor,rule,5)
        bits=w.masks(g,ids)
        prices, master=w.restricted(bits)
        assert prices==(500000,)*5 and master["nodes"]>0
        group,first=w.price(bits,prices,500)
        c=verify.certify(ref,ids,prices,rule,anchor,tuple(w.members(group)),first,500,upper_limit=3)
        assert c["exact"] and (c["W"],c["B"],c["prior"],c["ceiling"])==(2500000,1000000,2,3)
        with pytest.raises(ValueError,match="contradicts"):
            verify.certify(ref,ids,prices,rule,anchor,tuple(w.members(group)),first,500,upper_limit=2)
        with pytest.raises(ValueError,match="mismatch"):
            verify.certify(ref,ids[::-1],prices,rule,anchor,tuple(w.members(group)),first,500)
        with pytest.raises(ValueError, match="witness"):
            verify.certify(ref,ids,prices,rule,anchor,(),first,500)


def test_invalid_groups_cliques_and_exact_integer_boundary():
    graph=(frozenset({1}),frozenset({0}))
    for bad in [(0,0),(0,1),(-1,),(1,3),(False,)]:
        with pytest.raises(ValueError):
            verify.stable(graph,bad)
    with pytest.raises(ValueError):
        w.check_set((2,1),3)
    with pytest.raises(ValueError):
        w.price((2,0),[1,2],100)
    with pytest.raises(ValueError):
        w.restricted((0,),rounds=321)
    for bad in [(1,-1),(True,0),(1.,0)]:
        with pytest.raises(ValueError):
            w.price((2,1),bad,100)
        with pytest.raises(ValueError):
            verify.partition(graph,bad,100)
    assert w.rounded((1,2,3),2_000_000)==(1,1,2)
    assert w.integer_ratios((0.,1.,0.125))==((0,8,1),8)
    g,ref=example(3,combinations(range(3),2))
    pick=(0,1,2)
    money=(1000000,1000000,1)
    group,row=w.price(w.masks(g,pick),money,10)
    bound=verify.certify(ref,pick,money,"anchored",pick,tuple(w.members(group)),row,10)
    assert bound["ceiling"]==3 and bound["W"]==2_000_001
    with pytest.raises(ValueError):
        verify.certify(ref,pick,(0,)*3,"anchored",pick,(),dict(lower=0,upper=0),10)
    assert w.price((0,0),[0,0],0)[1]["upper"]==0


def test_limits_and_replay_with_pending_branches():
    g,ref=example(7,[(v,(v+1)%7) for v in range(7)])
    ids=tuple(range(g.nodes))
    adj=w.masks(g,ids)
    money,run=w.restricted(adj,limit=0)
    assert run["stop"]=="pricing_nodes" and run["rounds"]==1 and run["nodes"]==0
    first=w.price(adj,money,10,deadline=-1)[1]
    assert first["stop"]=="wall" and first["upper"]>=brute(7,ref.weight,money)
    second=verify.partition(verify.induced(ref,ids),money,10,deadline=-1)[1]
    assert second["stop"]=="wall" and second["upper"]>=brute(7,ref.weight,money)
    assert w.restricted(adj,limit=0,replay=run)==(money,run)
    assert w.restricted(adj,rounds=2)[1]["rounds"]<=2
