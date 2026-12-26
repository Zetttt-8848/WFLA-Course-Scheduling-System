"""Integral lower bounds on the number of unsupported term-long periods."""
from __future__ import annotations

from bisect import bisect_left
from dataclasses import dataclass
from time import monotonic

from ortools.linear_solver import pywraplp
from ortools.sat.python import cp_model

from ..campus.runner import read
from .observation import BASE

DESIGN=read(BASE/"continuity.json")
PRECISION=DESIGN["denominator_precision"]


@dataclass(frozen=True,slots=True)
class Cut:
    date: str
    minute: int
    threshold: int
    ids: tuple
    missing: int


def constraints(graph,groups,rooms):
    """Each selected clique is an observed simultaneous set, not a graph surrogate."""
    limits=sorted(r["capacity"] for r in rooms)
    unique={}
    for clique in graph.cliques:
        date,minute,_=groups[tuple(clique)]["first"]
        seats={i:graph.items[i].seats for i in clique}
        for threshold in sorted(set(seats.values()),reverse=True):
            ids=tuple(i for i in clique if seats[i]>=threshold)
            deficit=len(ids)-(len(limits)-bisect_left(limits,threshold))
            if deficit>0 and (ids not in unique or unique[ids].missing<deficit):
                unique[ids]=Cut(date,minute,threshold,ids,deficit)
    return list(unique.values())


def certificate(cuts,n):
    """The LP only suggests multipliers. All accepted lower bounds are replayable with integers."""
    started=monotonic()
    if not cuts:
        return [],dict(status="EMPTY",elapsed_s=0)
    lp=pywraplp.Solver.CreateSolver("GLOP")
    lp.SetTimeLimit(DESIGN["seconds"]*1000)
    missing=[lp.NumVar(0,1,"") for _ in range(n)]
    lp.Minimize(lp.Sum(missing))
    cons=[lp.Add(lp.Sum(missing[i] for i in c.ids)>=c.missing) for c in cuts]
    status=lp.Solve()
    weights=[max(0,round(c.dual_value()*PRECISION)) for c in cons] if status==lp.OPTIMAL else []
    log=dict(status="OPTIMAL" if status==lp.OPTIMAL else str(status),elapsed_s=monotonic()-started)
    if not any(weights) or log["elapsed_s"]>DESIGN["seconds"]:
        best=max(range(len(cuts)),key=lambda k:cuts[k].missing)
        weights=[int(k==best)*PRECISION for k in range(len(cuts))]
        log["fallback"]=True
    return [dict(date=c.date,minute=c.minute,threshold=c.threshold,weight=w)
            for c,w in zip(cuts,weights,strict=True) if w],log


def replay(actual,rooms,proof):
    """Compute the dual inequality directly from all source clocks, separately from the LP."""
    overlap=[0]*len(actual)
    rhs=0
    for row in proof:
        d,t,c,w=(row[k] for k in ("date","minute","threshold","weight"))
        if type(w) is not int or w<=0 or type(t) is not int or type(c) is not int or c<1:
            raise ValueError("Invalid multiplier or seat cut")
        ids=[i for i,x in enumerate(actual) if x["amount"]>=c and x["begin"]<=t<x["end"] and d in x["dates"]]
        deficit=len(ids)-sum(x["capacity"]>=c for x in rooms)
        if deficit<=0:
            raise ValueError("This dated subset proves no deficit")
        rhs+=w*deficit
        for i in ids:
            overlap[i]+=w
    deduction=sum(max(0,q-PRECISION) for q in overlap)
    return dict(lower=max(0,(rhs-deduction+PRECISION-1)//PRECISION),cuts=len(proof),
                weighted_sum=rhs,overcount=deduction,unit=PRECISION)


def engine(model,started):
    solver=cp_model.CpSolver()
    solver.parameters.num_search_workers=DESIGN["workers"]
    solver.parameters.random_seed=DESIGN["seed"]
    solver.parameters.max_memory_in_mb=DESIGN["memory_mib"]
    solver.parameters.max_time_in_seconds=max(0,DESIGN["seconds"]-(monotonic()-started))
    status=solver.solve(model)
    if status==cp_model.MODEL_INVALID:
        raise ValueError(model.validate() or "Rejected CP model")
    elapsed=monotonic()-started
    record=dict(status=solver.status_name(status),elapsed_s=elapsed,engine_s=solver.wall_time,
                within=elapsed<=DESIGN["seconds"],branches=solver.num_branches,conflicts=solver.num_conflicts)
    return (solver if status in (cp_model.OPTIMAL,cp_model.FEASIBLE) and record["within"] else None),record


def selection(graph,cuts,lower,*,fixed=(),affected=(),hint=(),variant="scarcity"):
    """Solve a relaxation only. Every served period still needs an independently verified room."""
    started=monotonic()
    model=cp_model.CpModel()
    used=sorted({i for c in cuts for i in c.ids})
    z={i:model.new_bool_var("unsupported") for i in used}
    if not used:
        return set(),dict(status="EMPTY",elapsed_s=0)
    for c in cuts:
        model.add(sum(z[i] for i in c.ids)>=c.missing)
    for i in set(fixed)&z.keys():
        model.add(z[i]==0)
    model.add(sum(z.values())>=lower)
    if hint:
        for i,x in z.items():
            model.add_hint(x,int(hint[i] is None))
    # Exact lexicographic dominance, including the third tie-break. The
    # tie-break encourages a selection easy to color, never a score claim.
    if variant=="scarcity":
        costs={i:len(graph.items)-graph.adjacent[i].bit_count() for i in used}
    elif variant=="minutes":
        costs={i:graph.weight[i] for i in used}
    elif variant=="size":
        costs={i:max(x.seats for x in graph.items)-graph.items[i].seats for i in used}
    else:
        raise ValueError("Unknown selection tie-break")
    scale=1+sum(costs.values())
    stressed=set(affected)&z.keys()
    main=(len(stressed)+1)*scale
    model.minimize(sum((main+scale*int(i in stressed)+costs[i])*x for i,x in z.items()))
    solver,record=engine(model,started)
    if solver is None:
        return None,record
    losses={i for i,x in z.items() if solver.value(x)}
    record["unsupported"]=len(losses)
    return losses,record
