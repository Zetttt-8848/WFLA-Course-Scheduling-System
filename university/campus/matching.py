"""Exact change costs without duplicating routes for every prior section package."""
from collections import defaultdict, Counter
from .protocol import digest


def costs(model,members,paths,previous):
    """Terms minimize changed incumbent packages after higher objectives are fixed.

    For each old package h, at most min(old[h], new[h]) people can retain h.
    Distinct packages have disjoint old and new membership slots. Matching each
    package to that maximum simultaneously attains the resulting lower bound.
    Newcomers have no old package and incur no change penalty.
    """
    count=Counter(digest(previous[u]) for u in members if u in previous)
    if not count:
        return
    same=defaultdict(list)
    for x,route in paths:
        k=digest(route.allocation)
        if k in count:
            same[k].append(x)
    for k,number in count.items():
        if not same[k]:
            yield number
        else:
            kept=model.new_int_var(0,number,"unchanged assignments")
            model.add(kept<=sum(same[k]))
            yield number-kept


def match(members,allocations,previous):
    """Realize maximum identity matches in linear space without a bipartite graph."""
    bins=defaultdict(list)
    for uid in reversed(members):
        if uid in previous:
            bins[digest(previous[uid])].append(uid)
    assigned={}
    unmatched=[]
    for data in allocations:
        same=bins[digest(data)]
        if same:
            uid=same.pop()
            if previous[uid]!=data:
                raise RuntimeError("Package identity mismatch")
            assigned[uid]=data
        else:
            unmatched.append(data)
    remaining=[uid for uid in members if uid not in assigned]
    if len(unmatched)!=len(remaining):
        raise RuntimeError("Incomplete matching")
    assigned.update(zip(remaining,unmatched,strict=True))
    return assigned
