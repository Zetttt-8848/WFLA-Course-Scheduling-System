"""Integer certificates for a common size profile under coupled omission budgets."""
from __future__ import annotations

from bisect import bisect_right
from collections import Counter, defaultdict
from functools import reduce
from heapq import heappush, heappop
from math import gcd


def capacity(profile,q):
    return sum(c>=q for c in profile)


def derive(actual, options, proof, allowance):
    """Charge a room-time or a threshold-time once even when two sets intersect.

    An assigned item pays at least its cheapest charge, among all legal locals
    and a room at least its size. Subtract the largest possible omitted charges.
    The resulting inequality is true for every capacity vector, not just a trial.
    """
    bills={i:Counter() for i in options}
    backup=Counter()
    coefficients=Counter()
    local=0
    if type(allowance) is not int or not 0<=allowance<len(options):
        raise ValueError("Invalid omission limit")
    locs={k for choices in options.values() for k in choices}
    for day,minute,prices,tiers in proof:
        if type(minute) is not int or not 0<=minute<1440 or not isinstance(day,str):
            raise ValueError("Invalid date or minute")
        if not all(type(w) is int and w>0 for _,w in prices+tiers):
            raise ValueError("Negative or invalid charge")
        if any(k not in locs for k,w in prices) or any(type(q) is not int or not 1<=q<=460 for q,w in tiers):
            raise ValueError("Not an observed local or valid tier")
        local+=sum(w for _,w in prices)
        for q,w in tiers:
            coefficients[q]+=w
        for i,rooms in options.items():
            a=actual[i]
            if not (a["begin"]<=minute<a["end"] and day in a["dates"]):
                continue
            for k,w in prices:
                if k in rooms:
                    bills[i][k]+=w
            for q,w in tiers:
                if q<=a["amount"]:
                    backup[i]+=w
    costs=sorted([min([backup[i]]+[bills[i][r] for r in v]) for i,v in options.items()])
    gross=sum(costs)
    payable=sum(costs[:len(costs)-allowance])
    # All counts on the left are integers, so divide and round the right up.
    unit=reduce(gcd,coefficients.values(),0) or 1
    inequality=dict(terms=[[q,c//unit] for q,c in sorted(coefficients.items())],rhs=-((local-payable)//unit))
    return dict(inequality=inequality,gross=gross,deducted=gross-payable,local=local,unit=unit,
                charged=sum(x>0 for x in costs),clocks=len(proof))


def slack(profile, cut):
    return sum(w*capacity(profile,q) for q,w in cut["terms"])-cut["rhs"]


def optimum(lower, inequalities, max_states=250000):
    """Independent finite enumeration of a monotone family of necessary constraints.

    At a violated inequality every satisfying descendant must improve the count
    at some positive tier. Raise just the next room to that tier. All satisfying
    profiles dominate a resulting child. Process in increasing total seat order.
    """
    root=tuple(lower)
    if tuple(sorted(root,reverse=True))!=root or not all(type(x) is int and 0<x<=460 for x in root):
        raise ValueError("Expected a componentwise lower bound")
    for cut in inequalities:
        if type(cut["rhs"]) is not int or any(
                type(q) is not int or not 0<q<=460 or type(w) is not int or w<=0 for q,w in cut["terms"]):
            raise ValueError("Invalid capacity inequality")
    queue=[(sum(root),root)]
    visited={root}
    steps=0
    while queue:
        cost,fleet=heappop(queue)
        steps+=1
        if len(visited)>max_states:
            raise RuntimeError("Search budget reached, no proof returned")
        reverse=tuple(-c for c in fleet)
        selected=None
        for cut in inequalities:
            need=cut["rhs"]
            next_size={}
            for q,w in cut["terms"]:
                j=bisect_right(reverse,-q)
                need-=w*j
                if j<len(fleet):
                    next_size[j]=min(q,next_size.get(j,461))
            if need<=0:
                continue
            if selected is None or len(next_size)<len(selected):
                selected=next_size
                if len(selected)<=1:
                    break
        if selected is None:
            return dict(vector=list(fleet),seats=cost,examined=steps,generated=len(visited))
        for i,tier in selected.items():
            child=fleet[:i]+(tier,)+fleet[i+1:]
            if child not in visited:
                visited.add(child)
                heappush(queue,(cost+tier-fleet[i],child))
    raise ValueError("All profiles excluded, conflicts with known construction")
