"""Check the approved budget, exact recipient set and residual graph without importing OR-Tools."""
from __future__ import annotations

from collections import Counter
from .headroom_check import score, charge


def cost(prior, candidate, changed):
    rising = {name for name in prior if candidate[name] > prior[name]}
    first = rising & {"peak","adjacent"}
    return (int(bool(first)),int("peak" in first),max(candidate["peak"]-prior["peak"],0),
            max(candidate["adjacent"]-prior["adjacent"],0),len(rising-first),int(changed))


def plus(a,b):
    return tuple(x+y for x,y in zip(a,b,strict=True))


def zero():
    return (0,0,0,0,0,0)


def no_improvement(current, costs, free, extra):
    """Collapse each assigned section -> person -> alternative to a single residual edge.

    A better integer flow would produce a negative lexicographic cycle in the
    difference circulation. Conversely shortest path labels certify every edge.
    """
    edges = {}
    used = Counter(current.values())
    for i,k in current.items():
        reverse = tuple(-t for t in costs[i][k])
        for new,add in costs[i].items():
            if new == k:
                continue
            arc = (k,new)
            diff = plus(reverse,add)
            if arc not in edges or diff<edges[arc]:
                edges[arc]=diff
    for k,n in free.items():
        base=min(n,used[k])
        paid=used[k]-base
        for terminal,limit,taken in ((0,n,base),(1,extra[k],paid)):
            if taken<0 or taken>limit:
                raise ValueError("Approval overflow")
            if taken<limit:
                edges[k,terminal]=zero()
            if taken:
                edges[terminal,k]=zero()
    dist = {u:zero() for u in [0,1,*free]}
    for _ in dist:
        changed=False
        for (s,t),v in edges.items():
            candidate=plus(dist[s],v)
            if candidate<dist[t]:
                dist[t]=candidate
                changed=True
        if not changed:
            return
    raise ValueError("Negative residual cycle, a strictly better assignment exists")


def check(audit, ccn, original, current, network, mode):
    places,free,physical=network
    if (mode not in ("same_limits","same_budget") or set(original)!=set(current)
            or any(type(i) is not int for i in current)):
        raise ValueError("Unregistered method or swapped recipients")
    old=charge(Counter(original.values()),free)
    more=charge(Counter(current.values()),free)
    if (sum(more.values())!=sum(old.values()) or (mode=="same_limits" and more!=old)):
        raise ValueError("Changed approval bill or recipient section")
    extra={k:(old.get(k,0) if mode=="same_limits" else physical[k]-free[k]) for k in free}
    if any(free[k]+v>physical[k] for k,v in extra.items()):
        raise ValueError("Physical allowance exceeded")
    result=score(audit,ccn,places,free,physical,sorted(current.items()))
    costs={}
    before_score=after_score=zero()
    paired={k:[0,0,0] for k in audit.keys}
    for i,new in current.items():
        g=audit.cohort[i][1]
        normal=audit.routes[g][audit.plan[i]][1]
        available={k:audit.routes[g][path][1] for k,path in places[i].items()}
        costs[i]={k:cost(normal,v,original[i]!=k) for k,v in available.items()}
        before_score=plus(before_score,costs[i][original[i]])
        after_score=plus(after_score,costs[i][new])
        for k,row in paired.items():
            delta=available[new][k]-available[original[i]][k]
            row[0]+=int(delta<0)
            row[1]+=int(delta>0)
            row[2]+=delta
    if after_score>before_score:
        raise ValueError("Lost known incumbent")
    no_improvement(current,costs,free,extra)
    return dict(**result,against_v2a=paired,starting_cost=list(before_score),cost=list(after_score),
                shifted_approvals=sum((Counter(more)-Counter(old)).values()))
