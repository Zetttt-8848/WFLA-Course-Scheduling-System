"""Protect dated class attendance under an explicit personal margin, with the same budget."""
from __future__ import annotations

from collections import Counter

from .guard_check import review


def solve(audit, original, network, guard, margin):
    from .guard_model import allocate
    from .burden_model import edge
    places, free, full = network
    use = Counter(original.values())
    budget = sum(max(0, n-free[k]) for k,n in use.items())
    matrix = {}
    for i,k in original.items():
        choices = audit.routes[audit.cohort[i][1]]
        before = choices[audit.plan[i]][1]
        reference = choices[places[i][k]][1]
        allowed = {}
        for dest,path in places[i].items():
            load = choices[path][1]
            if not full[dest] or any(load[x] > reference[x]+(margin if x=="days" else 0) for x in guard):
                continue
            allowed[dest] = edge(before,load,False)[:-1]+(load["peak"],load["adjacent"],int(k!=dest))
        if k not in allowed:
            raise ValueError("Original option missing")
        matrix[i] = allowed
    return allocate(matrix,free,{k:v-free[k] for k,v in full.items()},budget)


def limit_days(audit, original, places, margin):
    """Use actual sets of teaching dates, not a weekday count or weeks times weekdays."""
    if margin is None:
        return places
    if type(margin) is not int or margin<0:
        raise ValueError("Invalid day allowance")
    kept={}
    for idx,choices in places.items():
        if idx not in original:
            kept[idx]=choices
            continue
        stats=audit.routes[audit.cohort[idx][1]]
        prior=choices[original[idx]]
        last=stats[prior][1]["days"]+margin
        kept[idx]={key:path for key,path in choices.items() if stats[path][1]["days"]<=last}
    return kept


def examine(audit, ccn, original, final, network, guard, margin):
    if ("days" in guard)!=(margin is not None) or len(set(guard))!=len(guard):
        raise ValueError("Wrong guarded dimensions")
    places,free,limits=network
    allowed=limit_days(audit,original,places,margin)
    checked=review(audit,ccn,original,final,(allowed,free,limits),[k for k in guard if k!="days"])
    hist=checked["paired"]["approval"]["days"]
    if (sum(n for _,n in hist)!=len(original) or
            (margin is not None and any(d>margin for d,_ in hist))):
        raise ValueError("Day distribution does not meet protection")
    return checked


def order(lower, upper, variants):
    chain=[lower,variants["eight"],variants["eight_14_days"],variants["eight_one_day"],upper]
    if (not lower<=variants["protect_days"]<=upper or chain!=sorted(chain)
            or any(len(v)!=8 or any(type(x) is not int or x<0 for x in v) for v in [lower,upper,*variants.values()])):
        raise ValueError("Nested feasible sets contradict reported objectives")
