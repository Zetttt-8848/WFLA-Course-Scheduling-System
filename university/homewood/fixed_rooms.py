"""Construct room-stable term witnesses, keeping the original budget separate.

Audits do not consume the conflict masks. They are reconstructed independently
from the original dates by check.reassemble and checked per room and date.
"""
from __future__ import annotations

from bisect import bisect_left
from collections import defaultdict
from dataclasses import dataclass
from time import monotonic

from ..campus.protocol import digest

MAXIMUM=460
SEED=260901
SECONDS=20
WORKERS=1
MEMORY=768


def bits(v):
    while v:
        bit=v & -v
        yield bit.bit_length()-1
        v^=bit


@dataclass
class Graph:
    items: list
    adjacent: list
    cliques: list
    orders: dict
    weight: list


def construct(items,groups):
    """Keep all conflicts, including intersections on a single partial week."""
    n=len(items)
    covered=[0]*n
    adj=[0]*n
    stress=[0]*n
    sets=[]
    for ids in sorted(groups,key=lambda v:(-len(v),v)):
        mask=sum(1<<i for i in ids)
        if any(mask&other==mask for other in sets):
            continue
        sets.append(mask)
        for i in ids:
            adj[i]|=mask^(1<<i)
            stress[i]=max(stress[i],len(ids))
            covered[i]+=1
    if not all(covered) or any(x.seats>MAXIMUM for x in items):
        raise ValueError("A vertex has no preserved clique or needs larger expansion rooms")
    def order(fn):
        return sorted(range(n),key=fn,reverse=True)
    weights=[(x.end-x.start)*len(x.dates) for x in items]
    degree=[v.bit_count() for v in adj]
    orders=dict(
        size=order(lambda i:(items[i].seats,stress[i],degree[i],weights[i])),
        fewest_options=order(lambda i:(stress[i]+min(items[i].seats,120),degree[i],weights[i])),
        clique=order(lambda i:(stress[i],degree[i],items[i].seats,weights[i])),
        conflicts=order(lambda i:(degree[i],stress[i],items[i].seats)),
        longest=order(lambda i:(weights[i],degree[i],items[i].seats)),
        compact=order(lambda i:(-degree[i],-weights[i],items[i].seats)))
    return Graph(items,adj,[list(bits(v)) for v in sets],orders,weights)


def inventory(rooms):
    order=sorted(rooms,key=lambda r:(r["capacity"],r["room_id"]))
    if len({r["room_id"] for r in order})!=len(order) or any(r["capacity"]>MAXIMUM for r in order):
        raise ValueError("Duplicate room or overflow inventory invalid")
    return order


def greedy(graph,limits,order):
    """Every request stays in the output even when it has no actual room."""
    original=len(limits)
    occupied=[0]*original
    assignment=[-1]*len(graph.items)
    for i in order:
        used=graph.adjacent[i]
        lower=bisect_left(limits,graph.items[i].seats)
        for j in range(lower,len(occupied)):
            if not occupied[j]&used:
                break
        else:
            j=len(occupied)
            occupied.append(0)
        assignment[i]=j
        occupied[j]|=1<<i
    return assignment


def scarcity(graph,limits,lower_bound):
    """Dynamic minimum remaining values. All rooms are distinct, including overflow."""
    from heapq import heapify,heappop,heappush
    n=len(graph.items)
    allocation=[-1]*n
    nslots=len(limits)+lower_bound
    remaining=[((1<<nslots)-1)^((1<<bisect_left(limits,x.seats))-1) for x in graph.items]
    heap=[(v.bit_count(),-graph.adjacent[i].bit_count(),-graph.items[i].seats,i) for i,v in enumerate(remaining)]
    heapify(heap)
    while heap:
        count,_,_,i=heappop(heap)
        if allocation[i]!=-1 or count!=remaining[i].bit_count():
            continue
        if not remaining[i]:
            return None
        bit=remaining[i]&-remaining[i]
        allocation[i]=bit.bit_length()-1
        for j in bits(graph.adjacent[i]):
            if allocation[j]==-1 and remaining[j]&bit:
                remaining[j]^=bit
                heappush(heap,(remaining[j].bit_count(),-graph.adjacent[j].bit_count(),-graph.items[j].seats,j))
    return allocation


def separate(graph,limits,lower,hint):
    """One feasibility test at the necessary bound. A timeout conveys no new lower bound."""
    from ortools.sat.python import cp_model
    start=monotonic()
    model=cp_model.CpModel()
    total=len(limits)+lower
    colors=[model.new_int_var(bisect_left(limits,x.seats),total-1,"room") for x in graph.items]
    for clique in graph.cliques:
        model.add_all_different([colors[i] for i in clique])
    for v,value in zip(colors,hint,strict=True):
        if value<total:
            model.add_hint(v,value)
    engine=cp_model.CpSolver()
    engine.parameters.random_seed=SEED
    engine.parameters.num_search_workers=WORKERS
    engine.parameters.max_memory_in_mb=MEMORY
    engine.parameters.max_time_in_seconds=max(0,SECONDS-(monotonic()-start))
    status=engine.solve(model)
    if status==cp_model.MODEL_INVALID:
        raise ValueError(model.validate() or "Invalid room model")
    elapsed=monotonic()-start
    log=dict(status=engine.status_name(status),elapsed_s=elapsed,engine_s=engine.wall_time,
             branches=engine.num_branches,conflicts=engine.num_conflicts,within=elapsed<=SECONDS)
    if status in (cp_model.OPTIMAL,cp_model.FEASIBLE) and log["within"]:
        return [engine.value(v) for v in colors],log
    return None,log


def allocate(graph,rooms,lower,*,cp=True):
    """Prefer smaller augmentation then fewer overflow periods. No multi-run success union."""
    ordered=inventory(rooms)
    limits=[r["capacity"] for r in ordered]
    n=len(limits)
    def cost(plan):
        absent=[i for i,v in enumerate(plan) if v>=n]
        extras={plan[i] for i in absent}
        return len(extras),len(absent),sum(graph.weight[i] for i in absent)
    proposals={name:greedy(graph,limits,order) for name,order in graph.orders.items()}
    which=min(proposals,key=lambda z:cost(proposals[z]))
    if cost(proposals[which])[0]>lower:
        answer=scarcity(graph,limits,lower)
        if answer is not None:
            proposals["scarcity"]=answer
            which="scarcity"
    assessed={k:cost(q) for k,q in proposals.items()}
    base=min(proposals,key=lambda z:(assessed[z][1],assessed[z][2],assessed[z][0]))
    extra=proposals[which]
    proven=lower
    log=None
    if cp and cost(extra)[0]>proven:
        answer,log=separate(graph,limits,lower,extra)
        if answer is not None:
            which="cp_sat"
            extra=answer
        elif log["status"]=="INFEASIBLE" and log["within"]:
            proven+=1
    upper=cost(extra)[0]
    if upper<proven:
        raise ValueError("Room coloring contradicts lower bound")
    # Use identifiers only in the local trace. No virtual room in the zero-budget trace.
    native=[r["room_id"] for r in ordered]
    extras=sorted(set(extra)-set(range(n)))
    virtual={v:f"conditional-overflow-{i+1:03}" for i,v in enumerate(extras)}
    full=[native[j] if j<n else virtual[j] for j in extra]
    zero=[native[j] if j<n else None for j in proposals[base]]
    if any(j<0 for j in extra+proposals[base]):
        raise ValueError("Unassigned vertex in purported complete witness")
    return dict(zero=zero,expanded=full,overflow=sorted(virtual.values())),dict(
        basic=base,construction=which,lower=proven,upper=upper,exact=proven==upper,cp_sat=log,
        candidates={key:list(x) for key,x in assessed.items()})


def check_witness(actual,rooms,trace):
    """Check fixed rooms over the whole semester directly on dated observations."""
    supply={r["room_id"]:r["capacity"] for r in rooms}
    if len(supply)!=len(rooms):
        raise ValueError("Room alias collision")
    overflow=trace["overflow"]
    if (sorted(overflow)!=[f"conditional-overflow-{i+1:03}" for i in range(len(overflow))]
            or not set(overflow).isdisjoint(supply)):
        raise ValueError("Duplicate or malformed overflow room")
    result={}
    all_keys={k for v in actual for k in v["source"]}
    for name in ("zero","expanded"):
        plan=trace[name]
        if len(plan)!=len(actual):
            raise ValueError("Excluded a request")
        capacities=supply.copy()
        if name=="expanded":
            capacities.update({j:MAXIMUM for j in overflow})
            if not set(overflow)<=set(plan):
                raise ValueError("Unused expansion room")
        daily=defaultdict(list)
        unserved=set()
        missed=overflow_count=lost_minutes=lost_visits=extra_minutes=0
        for i,(payload,room) in enumerate(zip(actual,plan,strict=True)):
            weight=(payload["end"]-payload["begin"])*len(payload["dates"])
            if room is None:
                if name=="expanded":
                    raise ValueError("Missing term-long allocation")
                missed+=1
                unserved.update(payload["source"])
                lost_minutes+=weight
                lost_visits+=len(payload["dates"])
                continue
            if room not in capacities or payload["amount"]>capacities[room]:
                raise ValueError("Unknown or undersized room")
            if room not in supply:
                overflow_count+=1
                extra_minutes+=weight
            for day in payload["dates"]:
                daily[room,day].append((payload["begin"],payload["end"],i))
        for visits in daily.values():
            visits.sort()
            if any(a[1]>b[0] for a,b in zip(visits,visits[1:])):
                raise ValueError("Double-booked room")
        result[name]=dict(assignment_hash=digest(plan),requested_periods=len(actual),
                          missed_periods=missed,missing_room_minutes=lost_minutes,missing_dates=lost_visits,
                          registration_keys=len(all_keys),keys_with_unplaced_meetings=len(unserved),
                          overflow_periods=overflow_count,overflow_minutes=extra_minutes,
                          occupied_rooms=len({rid for rid,_ in daily}),verified_conflicts=0)
    return result
