"""Compress true twins in the dated conflict graph; decode only concrete room witnesses.

Members of a block have equal closed neighborhoods. They pairwise conflict and
have the same outside conflicts. They can still have different seat requirements.
A capacity-prefix inequality suffices to match a selected multiset of rooms to
some members. Dual suffix inequalities protect named members. In a block,
choosing the protected members plus the smallest possible remainder works iff
both sets of inequalities hold. Every room still receives its own clash checks.
"""
from __future__ import annotations

from bisect import bisect_right
from collections import Counter,defaultdict
from dataclasses import dataclass
from math import floor,ceil
from time import monotonic

from ortools.graph.python import min_cost_flow
from ortools.linear_solver import pywraplp
from ortools.sat.python import cp_model

from .fixed_rooms import inventory


@dataclass
class Compression:
    graph: object
    members: list
    groups: list
    bands: dict
    needs: list
    index: list


def compress(graph,rooms):
    members=defaultdict(list)
    for i,neighbors in enumerate(graph.adjacent):
        members[neighbors | (1<<i)].append(i)
    members=list(members.values())
    index=[None]*len(graph.items)
    for t,ids in enumerate(members):
        for i in ids:
            index[i]=t
    groups=[sorted({index[i] for i in ids}) for ids in graph.cliques]
    bands=defaultdict(list)
    for r in inventory(rooms):
        bands[r["capacity"]].append(r["room_id"])
    needs=[sorted(graph.items[i].seats for i in ids) for ids in members]
    return Compression(graph,members,groups,dict(bands),needs,index)


def buckets(data,guide):
    capacities={key:c for c,keys in data.bands.items() for key in keys}
    return Counter((data.index[i],capacities[k]) for i,k in enumerate(guide) if k is not None)


def limits(data,protected):
    """Counts of rooms at most c and strictly larger than c in each block."""
    cap=list(data.bands)
    for t,ids in enumerate(data.members):
        need=data.needs[t]
        required=sorted(data.graph.items[i].seats for i in ids if i in protected)
        if required:
            yield t,0,None,len(required)
        for j,c in enumerate(cap):
            # Prefix counts only need testing immediately before demand changes.
            n=bisect_right(need,c)
            if j==len(cap)-1 or n<bisect_right(need,cap[j+1]):
                yield t,c,n,None
            if required:
                q=len(required)-bisect_right(required,c)
                if q and (j==len(cap)-1 or q>len(required)-bisect_right(required,cap[j+1])):
                    yield t,c,None,q


def restrictions(data,protected,present):
    for t,c,maximum,minimum in limits(data,protected):
        variables=[(t,r) for r in data.bands if (t,r) in present and
                   ((r<=c) if maximum is not None else (r>c))]
        yield variables,minimum or 0,maximum
    for g in data.groups:
        for c,rooms in data.bands.items():
            ids=[(t,c) for t in g if (t,c) in present]
            if len(ids)>1:
                yield ids,0,len(rooms)


def guide_lp(data,guide,protected,seconds):
    """A fractional suggestion only. The numeric LP is never used as a proof."""
    clock=monotonic()
    hints=buckets(data,guide)
    solver=pywraplp.Solver.CreateSolver("GLOP")
    if not solver.SetSolverSpecificParametersAsString("use_dual_simplex:true"):
        raise RuntimeError("Missing GLOP dual simplex")
    solver.SetTimeLimit(int(seconds*1000))
    z={}
    objective=solver.Objective()
    objective.SetMaximization()
    for t,need in enumerate(data.needs):
        for c,rooms in data.bands.items():
            available=min(len(rooms),bisect_right(need,c))
            if available:
                z[t,c]=solver.NumVar(0,available,"")
                objective.SetCoefficient(z[t,c],1.00001 if hints[t,c] else 1)
    for ids,lo,hi in restrictions(data,protected,z):
        row=solver.Constraint(lo,hi if hi is not None else solver.infinity())
        for k in ids:
            row.SetCoefficient(z[k],1)
    status=solver.Solve()
    feasible=status in (solver.OPTIMAL,solver.FEASIBLE)
    log=dict(status={solver.OPTIMAL:"OPTIMAL",solver.FEASIBLE:"FEASIBLE",
             solver.INFEASIBLE:"INFEASIBLE"}.get(status,"UNKNOWN"),variables=len(z),
             constraints=solver.NumConstraints(),elapsed_s=monotonic()-clock)
    if not feasible:
        return {},log
    values={k:x.solution_value() for k,x in z.items() if x.solution_value()>1e-6}
    log.update(fractional=sum(abs(v-round(v))>1e-6 for v in values.values()),suggested=sum(values.values()))
    return values,log


def match(data,block,rooms,original,safe,affected):
    """Min-cost bipartite matching for fixed concrete rooms. Never drop a chosen room."""
    rows=data.members[block]
    if not rooms:
        return {}
    applicants=[data.graph.items[i].seats for i in rows]
    available={name:c for c,names in data.bands.items() for name in names}
    if len(rows)==1:
        if len(rooms)!=1 or available[rooms[0]]<applicants[0]:
            raise ValueError("Trivial room cannot be filled")
        return {rows[0]:rooms[0]}
    net=min_cost_flow.SimpleMinCostFlow()
    sink=len(rows)+len(rooms)
    size=len(rooms)
    bounds=sum(data.graph.weight[i] for i in rows)+1
    span=size+1
    arcs={}
    most=max(data.graph.weight[i] for i in rows)
    for j,loc in enumerate(rooms):
        net.set_node_supply(j,1)
        for u,i in enumerate(rows):
            if available[loc]<applicants[u]:
                continue
            # For the chosen assignment size: retain safe, restore affected,
            # keep unchanged locations, then retain maximum teaching minutes.
            moved=int(i in safe and original[i]!=loc)
            penalty=((int(i not in safe)*span+int(i not in affected))*span+moved)
            charge=penalty*bounds+most-data.graph.weight[i]
            arc=net.add_arc_with_capacity_and_unit_cost(j,size+u,1,charge)
            arcs[arc]=i,loc
    for u in range(len(rows)):
        net.add_arc_with_capacity_and_unit_cost(size+u,sink,1,0)
    net.set_node_supply(sink,-size)
    if net.solve()!=net.OPTIMAL:
        raise ValueError("Unrealizable multiset of rooms")
    result={i:loc for arc,(i,loc) in arcs.items() if net.flow(arc)}
    if len(result)!=size:
        raise ValueError("Lost a concrete room")
    return result


def integer_plan(data,guide,values,*,variant,minimum,original,affected,safe,
                 protected,seconds,memory,seed,saturate=()):
    """Search a restricted neighborhood of the LP. Failure never proves campus infeasibility."""
    graph=data.graph
    started=monotonic()
    m=cp_model.CpModel()
    hints=buckets(data,guide)
    z={}
    for t,need in enumerate(data.needs):
        fractional=any(abs(values.get((t,c),0)-round(values.get((t,c),0)))>1e-6 for c in data.bands)
        for c,rooms in data.bands.items():
            cap=min(len(rooms),bisect_right(need,c))
            if not cap:
                continue
            x=values.get((t,c),0)
            lo=max(0,floor(x+1e-6))
            hi=min(cap,ceil(x-1e-6))
            if (fractional or variant=="union") and hints[t,c]:
                lo=min(lo,hints[t,c])
                hi=max(hi,hints[t,c])
            if variant=="union" and x:
                lo=0
                hi=min(cap,hi+1)
            if not hi:
                continue
            if lo==hi:
                z[t,c]=hi
            else:
                v=z[t,c]=m.new_int_var(lo,hi,"count")
                m.add_hint(v,round(x))
    for keys,lo,hi in restrictions(data,protected,z):
        total=sum(z[k] for k in keys)
        if hi is not None:
            m.add(total<=hi)
        if lo:
            m.add(total>=lo)
    m.add(sum(z.values())>=minimum)
    # Tightness of the externally replayed dual forces every relevant large
    # room at a positive-weight cut to serve one member of that cut.
    for row in saturate:
        d,minute,h=row["date"],row["minute"],row["threshold"]
        good={data.index[i] for i,x in enumerate(graph.items)
              if x.seats>=h and d in x.dates and x.start<=minute<x.end}
        for c,names in data.bands.items():
            if c>=h:
                m.add(sum(z[t,c] for t in sorted(good) if (t,c) in z)==len(names))
    usage={}
    for c,names in data.bands.items():
        if len(names)==1:
            continue
        for t in range(len(data.members)):
            if (t,c) not in z:
                continue
            use=usage[t,c]=[m.new_bool_var("room") for _ in names]
            m.add(sum(use)==z[t,c])
        for clique in data.groups:
            blocks=[i for i in clique if (i,c) in usage]
            if len(blocks)>1:
                for j in range(len(names)):
                    m.add_at_most_one([usage[t,c][j] for t in blocks])
    s=cp_model.CpSolver()
    s.parameters.num_search_workers=1
    s.parameters.linearization_level=0
    s.parameters.max_time_in_seconds=seconds
    s.parameters.max_memory_in_mb=memory
    s.parameters.random_seed=seed
    status=s.solve(m)
    log=dict(status=s.status_name(status),variant=variant,minimum=minimum,
             elapsed_s=monotonic()-started,solver_s=s.wall_time,conflicts=s.num_conflicts,
             variables=len(m.proto.variables),constraints=len(m.proto.constraints))
    if status not in (cp_model.FEASIBLE,cp_model.OPTIMAL):
        return None,log
    by_group=defaultdict(list)
    for (t,c),value in z.items():
        n=s.value(value)
        if not n:
            continue
        names=data.bands[c]
        chosen=names if len(names)==1 else [r for r,x in zip(names,usage[t,c]) if s.value(x)]
        if len(chosen)!=n:
            raise ValueError("Invalid capacity group")
        by_group[t].extend(chosen)
    plan=[None]*len(graph.items)
    for t,locations in by_group.items():
        selected=match(data,t,locations,original,safe,affected)
        for i,r in selected.items():
            plan[i]=r
    if any(plan[i] is None for i in protected) or len(plan)-plan.count(None)<minimum:
        raise ValueError("The reconstructed roster lost a required period")
    log.update(elapsed_s=monotonic()-started,missing=plan.count(None))
    return plan,log
