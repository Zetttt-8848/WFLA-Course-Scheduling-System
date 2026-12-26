"""Joint CP-SAT on identical requirements and previous assignments, without new sections."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import replace
from functools import lru_cache
from itertools import product
from time import monotonic

from ortools.sat.python import cp_model

from .econ_solver import calendar,Route,options
from .econ_grid import evidence,cohort
from .retime_grid import CFG,design,exam_compatible


@lru_cache(maxsize=12)
def shifted(policy,trial):
    info=design()[trial]
    if not info["admitted"]:
        raise ValueError("Candidate excluded before search")
    all_slots=dict(calendar(policy))
    for row in info["pair"]:
        old=all_slots[row["ccn"]]
        if old.room!=row["room"]:
            raise ValueError("Changed source classroom")
        all_slots[row["ccn"]]=replace(old,days=frozenset(row["dates"]),begin=row["start"],
                                    start=row["start"]+10,end=row["room_end"])
    return all_slots


def burden(sequence,gap):
    times=defaultdict(list)
    for m in sequence:
        for d in m.days:
            times[d].append(m)
    peak=adjacent=0
    for row in times.values():
        row.sort(key=lambda x:x.start)
        peak=max(peak,sum(v.end-v.start for v in row))
        for a,b in zip(row,row[1:]):
            pause=b.start-a.end
            if pause<0 or (a.place!=b.place and pause<gap):
                return None
            adjacent+=int(a.end-a.start>=75 and b.end-b.start>=75 and pause<20)
    return peak,adjacent


def staff(case,trial,guarded):
    original=calendar(case["policy"])
    revised=shifted(case["policy"],trial)
    by=defaultdict(list)
    for k,v in revised.items():
        for teacher in v.credits:
            by[teacher].append(k)
    for keys in by.values():
        prior=burden([original[k] for k in keys],case["gap"])
        proposed=burden([revised[k] for k in keys],case["gap"])
        if proposed is None:
            return "known_instructor_clock"
        if guarded and (proposed[0]>prior[0] or proposed[1]>prior[1]):
            return "teacher_load"
    return None


@lru_cache(maxsize=900)
def routes(group,gap,policy,trial):
    candidate=design()[trial]
    if not exam_compatible(group,candidate):
        return ()
    all_slots=shifted(policy,trial)
    _,courses=evidence()
    lectures=tuple(courses[c]["lecture_ccn"] for c in group)
    menus=[courses[c]["discussion_ccns"] or [courses[c]["lecture_ccn"]] for c in group]
    choices=[]
    for labels in product(*menus):
        ids=tuple(dict.fromkeys(lectures+labels))
        if not all(all_slots[k].capacity for k in ids):
            continue
        metric=burden([all_slots[k] for k in ids],gap)
        if metric is not None:
            choices.append(Route(labels,ids,*metric))
    return tuple(choices)


def solve(case,trial,mode,plan):
    t=monotonic()
    guard=mode=="load_guard"
    if mode not in CFG["policies"]:
        raise ValueError("Unknown policy")
    reason=staff(case,trial,guard)
    if reason:
        return None,dict(status="BLOCKED",reason=reason,total_s=monotonic()-t)
    by=defaultdict(list)
    for i,(_,group,_) in enumerate(cohort(case["pair_share"])):
        by[group,plan[i]].append(i)
    cps=cp_model.CpModel()
    events=shifted(case["policy"],trial)
    allocated=defaultdict(list)
    order=defaultdict(list)
    objective=[]
    n=case["N"]
    inner=2*n+1
    gain=(n+1)*inner
    for (group,prior),members in by.items():
        args=group,case["gap"],case["policy"]
        if prior:
            first=next(v for v in options(*args) if "+".join(v.keys)==prior)
        for route in routes(*args,trial):
            harmed=bool(prior) and (route.peak>first.peak or route.adjacent>first.adjacent)
            if harmed and guard:
                continue
            change=sum(a!=b for a,b in zip(route.keys,first.keys,strict=True)) if prior else 0
            key="+".join(route.keys)
            ceiling=min(len(members),*(events[k].capacity for k in route.resources))
            x=cps.new_int_var(0,ceiling,"")
            cps.add_hint(x,min(len(members),ceiling) if prior==key else 0)
            for k in route.resources:
                allocated[k].append(x)
            score=(gain if not prior else 0)-inner*int(harmed)-change
            objective.append(score*x)
            order[group,prior].append((key,x))
        assigned=sum(v for _,v in order[group,prior])
        if prior:
            cps.add(assigned==len(members))
        else:
            cps.add(assigned<=len(members))
    for key,counts in allocated.items():
        cps.add(sum(counts)<=events[key].capacity)
    cps.maximize(sum(objective))
    engine=cp_model.CpSolver()
    params=engine.parameters
    params.max_time_in_seconds=CFG["solver_seconds"]
    params.max_memory_in_mb=CFG["memory_mib"]
    params.num_search_workers=CFG["workers"]
    params.random_seed=CFG["seed"]
    built=monotonic()
    answer=engine.solve(cps)
    if answer==cp_model.MODEL_INVALID:
        raise ValueError(cps.validate())
    solved=answer in (cp_model.FEASIBLE,cp_model.OPTIMAL)
    log=dict(status=engine.status_name(answer),buckets=len(by),variables=len(cps.proto.variables),
             constraints=len(cps.proto.constraints),branches=engine.num_branches,conflicts=engine.num_conflicts,
             elapsed_s=engine.wall_time,build_s=built-t,objective=round(engine.objective_value) if solved else None,
             bound=engine.best_objective_bound if solved else None)
    result=None
    if solved:
        result=[""]*n
        for node,members in by.items():
            amounts={k:engine.value(v) for k,v in order[node]}
            start=0
            for k,count in amounts.items():
                for idx in members[start:start+count]:
                    result[idx]=k
                start+=count
            if start>len(members) or node[1] and start!=len(members):
                raise ValueError("Lost protected registration")
    log["total_s"]=monotonic()-t
    return result,log
