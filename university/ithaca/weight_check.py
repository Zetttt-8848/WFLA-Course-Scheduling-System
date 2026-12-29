"""Second bound computation from raw incidences. No imports from the pricing optimizer."""
from __future__ import annotations

from itertools import combinations
from time import monotonic
from .audit import ensure, fingerprint


def reselect(ref, clique, rule, k):
    """Independent reconstruction using live neighbor sets and explicit tie breaks."""
    ensure(type(k) is int and len(set(clique))==len(clique)>0 and len(clique)<=k<=ref.classes
           and rule in ("anchored","core"),"Incorrect support size or rule")
    graph = [set() for _ in range(ref.classes)]
    for (a,b),n in ref.weight.items():
        if n:
            graph[a].add(b)
            graph[b].add(a)
    ensure(all(a in graph[b] for a,b in combinations(clique,2)),"Invalid anchor")
    live = set(range(ref.classes))
    if rule=="core":
        while True:
            batch = {u for u in live if len(graph[u]) < len(clique)}
            if not batch:
                break
            live -= batch
            for u in batch:
                for v in graph[u]:
                    graph[v].discard(u)
        ensure(len(live)>=k,"Not enough residual vertices")
        return tuple(sorted(live,key=lambda u:(-len(graph[u]),u))[:k])
    nearby = [0]*ref.classes
    answer = []
    for t in range(k):
        v = (clique[t] if t<len(clique) else min(live,key=lambda u:(-nearby[u],-len(graph[u]),u)))
        live.remove(v)
        answer.append(v)
        for u in graph[v]:
            nearby[u]+=1
    return tuple(answer)


def induced(ref, support):
    """Two support vertices conflict exactly when their sets of original people intersect."""
    index = {v:i for i,v in enumerate(support)}
    ensure(0 < len(index) == len(support) <= 144 and
           all(type(v) is int and 0 <= v < ref.classes for v in support),"Bad original index")
    attendees = [set() for _ in support]
    for person,basket in enumerate(ref.people):
        for v in basket:
            if v in index:
                attendees[index[v]].add(person)
    ensure(all(len(group)==ref.sizes[support[i]] for i,group in enumerate(attendees)),
           "Wrong attendance")
    graph = [set() for _ in support]
    for x,y in combinations(range(len(support)),2):
        if not attendees[x].isdisjoint(attendees[y]):
            graph[x].add(y)
            graph[y].add(x)
    return tuple(frozenset(row) for row in graph)


def stable(graph, vertices):
    ensure(len(set(vertices))==len(vertices) and all(type(x) is int and 0<=x<len(graph) for x in vertices)
           and not any(y in graph[x] for x,y in combinations(vertices,2)), "Invalid independent set")


def cover(graph, weights, live):
    """First-fit in descending weight order. Every group must be a clique."""
    buckets = []
    total = 0
    for u in sorted(live,key=lambda x:(-weights[x],-len(graph[x]),x)):
        for group in buckets:
            if group.issubset(graph[u]):
                group.add(u)
                break
        else:
            buckets.append({u})
            total+=weights[u]
    return total


def partition(graph, weights, limit, *, deadline=None):
    """Separate include/exclude traversal. Terminated subtrees keep a valid clique cover."""
    ensure(type(limit) is int and 0<=limit<=1_500_000 and 0<len(graph)==len(weights)<=144,
           "Invalid verifier budget or graph")
    ensure(all(type(w) is int and 0<=w<=1_000_000 for w in weights),"Non-integer certificate")
    ensure(all(i not in row and all(type(v) is int and 0<=v<len(graph) and i in graph[v] for v in row)
               for i,row in enumerate(graph)),"Not an undirected graph")
    seen=0
    stopped=None
    best=0
    choice=()

    def branch(live, selected, value):
        nonlocal best,choice,seen,stopped
        if value>best:
            choice,best=selected,value
        if not live:
            return value
        bound=value+cover(graph,weights,live)
        if bound<=best or stopped:
            return bound
        if seen>=limit or (deadline is not None and seen%64==0 and monotonic()>=deadline):
            stopped="nodes" if seen>=limit else "wall"
            return bound
        seen+=1
        x=max(live,key=lambda u:(len(graph[u]&live),weights[u],-u))
        rest=live-{x}
        take=branch(rest-graph[x],selected+(x,),value+weights[x])
        if best==bound:
            return bound
        skip=branch(rest,selected,value)
        return min(bound,max(take,skip))

    positive = {u for u,w in enumerate(weights) if w>0}
    cap=branch(positive,(),0)
    stable(graph,choice)
    ensure(sum(weights[u] for u in choice)==best<=cap and (stopped or cap==best),
           "Partition and lower witness disagree")
    return choice, dict(lower=best,upper=cap,nodes=seen,stop=stopped,exact=cap==best)


def certify(ref, support, weights, rule, anchor, initial_witness, first, limit,
            *, deadline=None, upper_limit=None):
    """No float is used to accept the inequality, including a near-integer case."""
    ensure(tuple(support)==reselect(ref,anchor,rule,len(support)),"Support mismatch")
    rel=induced(ref,support)
    stable(rel,initial_witness)
    ensure(sum(weights[i] for i in initial_witness)==first["lower"] and
           0<first["lower"]<=first["upper"],"First integer pricing witness fails")
    _,second=partition(rel,weights,limit,deadline=deadline)
    lower=max(first["lower"],second["lower"])
    ensure(lower<=min(first["upper"],second["upper"]),"Pricers disagree")
    # Use the more conservative bound. Both proofs must support the published claim.
    B=max(first["upper"],second["upper"])
    W=sum(weights)
    ensure(0<lower<=B<=W,"Empty or invalid bound")
    need=(W+B-1)//B
    ensure(upper_limit is None or max(need,len(anchor))<=upper_limit,"Existing coloring contradicts bound")
    return dict(W=W,B=B,attained=lower,exact=lower==B,ceiling=need,
                improvement=max(0,need-len(anchor)),positive=sum(w>0 for w in weights),
                prior=len(anchor), edges=sum(map(len,rel))//2, support=fingerprint(support),
                weights=fingerprint(weights),pricing=first,verifier=second)
