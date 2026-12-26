"""Rebuild both comparisons and verify optimality directly on ordered integer vectors."""
from __future__ import annotations

from collections import Counter

from .headroom_check import score, charge, witness

ZERO=(0,)*8


def expense(pre,current,move):
    harms={k for k in pre if pre[k]<current[k]}
    focused=harms & {"peak","adjacent"}
    return (int(bool(focused)),int("peak" in harms),
            max(0,current["peak"]-pre["peak"]),max(0,current["adjacent"]-pre["adjacent"]),
            len(harms-focused),current["peak"],current["adjacent"],int(move))


def certificate(current,costs,free,extra):
    """Any equal-cost-budget reassignment decomposes into residual cycles.

    Collapse a two-edge section -> assigned person -> section exchange.
    A simple negative cycle would use each originating section only once.
    Zero arcs allow idle seats to transfer within the same billing class.
    """
    edges={}
    usage=Counter(current.values())
    for i,old in current.items():
        chosen=costs[i][old]
        for new,cost in costs[i].items():
            if new==old:
                continue
            diff=tuple(b-a for a,b in zip(chosen,cost,strict=True))
            if (old,new) not in edges or diff<edges[old,new]:
                edges[old,new]=diff
    for k,f in free.items():
        a=min(usage[k],f)
        b=usage[k]-a
        for pool,limit,used in ((0,f,a),(1,extra[k],b)):
            if not 0<=used<=limit:
                raise ValueError("Inconsistent residual capacities")
            if used:
                edges[pool,k]=ZERO
            if used<limit:
                edges[k,pool]=ZERO
    dist={k:ZERO for k in [*free,0,1]}
    for _ in dist:
        improved=False
        for (s,t),w in edges.items():
            trial=tuple(a+b for a,b in zip(dist[s],w,strict=True))
            if trial<dist[t]:
                dist[t]=trial
                improved=True
        if not improved:
            return
    raise ValueError("A negative cycle improves the submitted solution")


def total(rows):
    return list(map(sum,zip(ZERO,*rows,strict=True)))


def review(audit,ccn,base,final,network,guard):
    places,free,expanded=network
    if set(base)!=set(final) or len(set(guard))!=len(guard) or not set(guard)<=set(audit.keys):
        raise ValueError("Changed recovery population or protected axes")
    _,occupancy=witness(places,expanded,list(base.items()))
    old=charge(occupancy,free)
    result=score(audit,ccn,places,free,expanded,sorted(final.items()))
    if result["added"]!=sum(old.values()) or result["hard_violations"]:
        raise ValueError("Inconsistent charges or conflicts")
    profiles={ref:{k:Counter() for k in audit.keys} for ref in ("pre","approval")}
    costs={}
    for i,old_id in base.items():
        routes=audit.routes[audit.cohort[i][1]]
        pre=routes[audit.plan[i]][1]
        prior=routes[places[i][old_id]][1]
        row={}
        for candidate,route in places[i].items():
            values=routes[route][1]
            if all(values[k]<=prior[k] for k in guard):
                row[candidate]=expense(pre,values,candidate!=old_id)
        if final[i] not in row:
            raise ValueError("A protected indicator got worse")
        costs[i]=row
        actual=routes[places[i][final[i]]][1]
        for name,other in (("pre",pre),("approval",prior)):
            for k,hist in profiles[name].items():
                hist[actual[k]-other[k]]+=1
    a=total(costs[i][k] for i,k in base.items())
    b=total(costs[i][k] for i,k in final.items())
    if a<b:
        raise ValueError("The original plan was better")
    certificate(final,costs,free,{k:v-free[k] for k,v in expanded.items()})
    for k,hist in profiles["pre"].items():
        if (sum(n for v,n in hist.items() if v<0)!=result["better"].get(k,0) or
            sum(n for v,n in hist.items() if v>0)!=result["worse"].get(k,0)):
            raise ValueError("Inconsistent paired comparison")
    delta={r:{k:sorted(h.items()) for k,h in v.items()} for r,v in profiles.items()}
    shifted=sum((Counter(result["use_increment"])-Counter(old)).values())
    return dict(**result,paired=delta,before=a,cost=b,shifted_approvals=shifted)
