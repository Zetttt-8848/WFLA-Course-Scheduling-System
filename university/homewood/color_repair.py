"""Fixed-room restoration with anonymous reserve capacity followed by exact conflict coloring."""
from __future__ import annotations

from collections import defaultdict
from time import monotonic

from ortools.sat.python import cp_model

from ..campus.runner import read
from .observation import BASE
from .reserve_plan import canonical,kit
from .restore import withdrawal,local_options

DESIGN=read(BASE/"color.json")


def solve(model,seconds):
    solver=cp_model.CpSolver()
    solver.parameters.max_memory_in_mb=DESIGN["memory_mib"]
    solver.parameters.num_search_workers=DESIGN["workers"]
    solver.parameters.random_seed=DESIGN["seed"]
    solver.parameters.max_time_in_seconds=seconds
    start=monotonic()
    status=solver.solve(model)
    if status==cp_model.MODEL_INVALID:
        raise ValueError(model.validate())
    log=dict(status=solver.status_name(status),wall_s=monotonic()-start,solver_s=solver.wall_time,
          branches=solver.num_branches,conflicts=solver.num_conflicts,variables=len(model.proto.variables),
          constraints=len(model.proto.constraints))
    return (solver if status in (cp_model.FEASIBLE,cp_model.OPTIMAL) else None),log


def patterns(graph,affected):
    subsets={tuple(i for i in c if i in affected) for c in graph.cliques}
    return sorted((g for g in subsets if g),key=lambda g:(-len(g),g))


def color(graph,selected,budget):
    """All appearances of the same period get a single color, including partial weeks."""
    if not selected:
        return {},dict(status="EMPTY")
    m=cp_model.CpModel()
    classes=patterns(graph,selected)
    if budget<=0 or len(classes[0])>budget:
        return None,dict(status="INFEASIBLE",reason="simultaneous_capacity")
    mapping={i:m.new_int_var(0,budget-1,"") for i in sorted(selected)}
    for group in classes:
        if len(group)>1:
            m.add_all_different([mapping[i] for i in group])
    # Relabeling a coloring injective on this clique preserves every conflict.
    for j,i in enumerate(classes[0]):
        m.add(mapping[i]==j)
    solver,stats=solve(m,DESIGN["color_seconds"])
    if solver is None:
        return None,stats
    rooms=kit(budget)
    return {i:rooms[solver.value(x)] for i,x in mapping.items()},stats


def formulate(graph,choices,allow,budget,*,joint=False):
    m=cp_model.CpModel()
    missed={}
    extra={}
    placement={}
    for i in sorted(choices):
        terms=placement[i]={name:m.new_bool_var("") for name in sorted(choices[i])}
        extra[i]=m.new_bool_var("")
        missed[i]=m.new_bool_var("")
        m.add_exactly_one([*terms.values(),extra[i],missed[i]])
    m.add(sum(missed.values())<=allow)
    groups=patterns(graph,set(choices))
    for group in groups:
        by_room=defaultdict(list)
        for i in group:
            for name,v in placement[i].items():
                by_room[name].append(v)
        for vs in by_room.values():
            if len(vs)>1:
                m.add_at_most_one(vs)
        m.add(sum(extra[i] for i in group)<=budget)
        # Regardless of coloring, the local options form an upper limit.
        must_miss=len(group)-len(by_room)-budget
        if must_miss>0:
            m.add(sum(missed[i] for i in group)>=must_miss)
    colors={}
    if joint:
        # Distinct large sentinel per non-reserve request allows AllDifferent
        # to ignore these values. The first clique can have canonical colors.
        for i in placement:
            x=colors[i]=m.new_int_var(0,budget+i,"")
            m.add(x<budget).only_enforce_if(extra[i])
            m.add(x==budget+i).only_enforce_if(extra[i].Not())
        for g in groups:
            if len(g)>1:
                m.add_all_different([colors[i] for i in g])
        if groups:
            assigned=0
            for i in groups[0]:
                m.add(colors[i]==assigned).only_enforce_if(extra[i])
                assigned+=extra[i]
    return m,extra,placement,colors


def decode(solver,placement,base,overflow):
    out=list(base)
    for i,opts in placement.items():
        out[i]=overflow.get(i) or next((k for k,v in opts.items() if solver.value(v)),None)
    return out


def recover(graph,rooms,original,allow,budget):
    base,damaged,_=withdrawal(rooms,original)
    choices=local_options(graph,rooms,base,damaged)
    real={r["room_id"] for r in rooms}
    logs=[]
    def pack(p):
        witness,sizes=canonical(graph,p,damaged,real)
        if not len(sizes)<=budget or sum(witness[i] is None for i in damaged)>allow:
            raise ValueError("Corrupt assignment")
        return dict(plan=witness,required=sizes),logs
    master,extras,placements,_=formulate(graph,choices,allow,budget)
    for _ in range(DESIGN["max_iterations"]):
        solver,log=solve(master,DESIGN["master_seconds"])
        logs.append(dict(master=log))
        if solver is None:
            break
        selected={i for i,v in extras.items() if solver.value(v)}
        colored,log= color(graph,selected,budget)
        logs[-1].update(color=log,count=len(selected))
        if colored is not None:
            return pack(decode(solver,placements,base,colored))
        if log["status"]!="INFEASIBLE":
            break
        # No subset is excluded: only reuse of this whole uncolorable subgraph.
        master.add(sum(extras[i] for i in selected)<len(selected))
    model,extras,placements,colors=formulate(graph,choices,allow,budget,joint=True)
    solver,log=solve(model,DESIGN["direct_seconds"])
    logs.append(dict(direct=log))
    if solver is None:
        return None,logs
    names=kit(budget)
    picked={i:names[solver.value(colors[i])] for i,v in extras.items() if solver.value(v)}
    return pack(decode(solver,placements,base,picked))
