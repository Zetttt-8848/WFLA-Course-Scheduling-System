"""Exact protected section assignment. Group equal options, use unbounded integer costs."""
from __future__ import annotations

from collections import Counter, defaultdict
from heapq import heappop, heappush

from .burden_model import edge


def allocate(matrix, free, extra, budget):
    """Minimize eight amounts in order, retaining exactly the original approval budget.

    Mixing the magnitudes can exceed int64. The radix for each component is
    one larger than its achievable total. Python integers preserve the order.
    Each augmentation saturates at least one arc on a shortest residual path.
    """
    if not 0 <= budget <= len(matrix):
        raise ValueError("Invalid charged count")
    if not matrix:
        return {}, {"status":"EMPTY","edges":0,"batches":0}
    groups=defaultdict(list)
    maxima=[0]*8
    for i,rows in sorted(matrix.items()):
        if not rows or any(k not in free or len(v)!=8 or min(v)<0 for k,v in rows.items()):
            raise ValueError("Invalid cost matrix")
        for j in range(8):
            maxima[j]+=max(v[j] for v in rows.values())
        groups[tuple(sorted(rows.items()))].append(i)
    def scalar(cost):
        value=0
        for c,lim in zip(cost,maxima,strict=True):
            value=value*(lim+1)+c
        return value
    source,target,regular,paid=0,1,2,3
    classes={k:j for j,k in enumerate(sorted(free),4)}
    graph=[[] for _ in range(len(free)+len(groups)+4)]

    def link(s,t,cap,price=0):
        if type(cap) is not int or cap<0:
            raise ValueError("Invalid capacity")
        a=[t,len(graph[t]),cap,price]
        b=[s,len(graph[s]),0,-price]
        graph[s].append(a)
        graph[t].append(b)
        return b

    link(regular,target,len(matrix)-budget)
    link(paid,target,budget)
    for k,v in classes.items():
        link(v,regular,free[k])
        link(v,paid,extra[k])
    tickets=[]
    for v,(rows,ids) in enumerate(groups.items(),4+len(free)):
        link(source,v,len(ids))
        tickets.append((ids,[(k,link(v,classes[k],len(ids),scalar(cost))) for k,cost in rows]))
    total=batches=0
    phi=[0]*len(graph)
    while total<len(matrix):
        prev={}
        dist={source:0}
        queue=[(0,source)]
        while queue:
            d,s=heappop(queue)
            if d!=dist[s]:
                continue
            for a in graph[s]:
                t,r,available,cost=a
                if not available:
                    continue
                w=cost+phi[s]-phi[t]
                if w<0:
                    raise ValueError("Residual potential invariant failed")
                if t not in dist or d+w<dist[t]:
                    dist[t]=d+w
                    prev[t]=(s,a)
                    heappush(queue,(dist[t],t))
        if target not in dist:
            raise ValueError("Lost known feasible assignment")
        for v,d in dist.items():
            phi[v]+=d
        step=len(matrix)-total
        t=target
        while t!=source:
            t,a=prev[t]
            step=min(step,a[2])
        t=target
        while t!=source:
            s,a=prev[t]
            a[2]-=step
            graph[t][a[1]][2]+=step
            t=s
        total+=step
        batches+=1
    result={}
    for ids,by_class in tickets:
        recovered=(k for k,back in by_class for _ in range(back[2]))
        result.update(zip(ids,recovered,strict=True))
    return result,dict(status="OPTIMAL",edges=sum(map(len,graph))//2,batches=batches)


def optimize(audit, baseline, network, protect):
    places,free,physical=network
    use=Counter(baseline.values())
    charge=sum(max(0,n-free[k]) for k,n in use.items())
    capacity={k:n-free[k] for k,n in physical.items()}
    matrix={}
    for i,old in baseline.items():
        options=audit.routes[audit.cohort[i][1]]
        pre=options[audit.plan[i]][1]
        start=options[places[i][old]][1]
        row={}
        for k,key in places[i].items():
            after=options[key][1]
            if not physical[k] or any(after[x]>start[x] for x in protect):
                continue
            before_id=edge(pre,after,False)[:-1]
            row[k]=before_id+(after["peak"],after["adjacent"],int(k!=old))
        if old not in row:
            raise ValueError("Missing identity option")
        matrix[i]=row
    return allocate(matrix,free,capacity,charge)
