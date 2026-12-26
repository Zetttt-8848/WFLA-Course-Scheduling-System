"""Only permit equivalent all-course reassignments with each registered personal guard."""
from __future__ import annotations
from collections import defaultdict
from functools import lru_cache
from time import monotonic

from ortools.sat.python import cp_model

from .econ_follow import PROTECTION as CONFIG
from .econ_grid import cohort,evidence
from .econ_solver import options,calendar


@lru_cache(maxsize=300)
def profiles(group,gap,policy):
    dataset,_=evidence()
    events=calendar(policy)
    labels={}
    for route in options(group,gap,policy):
        daily=defaultdict(list)
        for key in route.resources:
            m=events[key]
            for date in m.days:
                daily[date].append((m.start,m.end,m.place,dataset[key]["course"]))
        cost=dict.fromkeys(CONFIG["guards"]["all"],0)
        cost.update(peak=route.peak,adjacent=route.adjacent,days=len(daily))
        for day in daily.values():
            day.sort()
            runs=day[0][0]
            cost["distinct_daily_courses"]=max(cost["distinct_daily_courses"],len({r[3] for r in day}))
            lunch=[(690,840)]
            last=None
            for a,b,loc,_ in day:
                if last:
                    end,other=last
                    if a-end>10:
                        runs=a
                    cost["long_gaps"]+=int(a-end>=90)
                    cost["building_changes"]+=int(loc!=other)
                cost["continuous"]=max(cost["continuous"],b-runs)
                cost["outside_9_17"]+=b-a-max(0,min(1020,b)-max(540,a))
                lunch=[(x,y) for start,stop in lunch
                       for x,y in ((start,min(stop,a)),(max(start,b),stop)) if y-x>=30]
                last=b,loc
            cost["missed_lunch"]+=int(not lunch)
        labels["+".join(route.keys)]=route.resources,cost
    return labels


def optimize(case,plan,guards,priority):
    build=monotonic()
    limits=CONFIG["guards"][guards]
    periods=calendar(case["policy"])
    types=defaultdict(list)
    for i,(_,group,_) in enumerate(cohort(case["pair_share"])):
        if plan[i]:
            types[group,plan[i]].append(i)
    m=cp_model.CpModel()
    ledger=defaultdict(list)
    names=list(dict.fromkeys([priority,"peak","adjacent","moves"]))
    values={k:[] for k in names}
    decode={}
    hint={}
    prices={}
    for key,ids in types.items():
        group,prior=key
        candidates=profiles(group,case["gap"],case["policy"])
        _,initial=candidates[prior]
        assignments={}
        for label,(keys,load) in candidates.items():
            if any(load[k]>initial[k] for k in limits):
                continue
            v=m.new_int_var(0,min(len(ids),*(periods[k].capacity for k in keys)),"")
            assignments[label]=v
            for k in keys:
                ledger[k].append(v)
            for name in names[:-1]:
                values[name].append(load[name]*v)
            if prior!=label:
                values["moves"].append(v)
            hint[v]=len(ids) if prior==label else 0
            prices[v]={**load,"moves":int(prior!=label)}
        m.add(sum(assignments.values())==len(ids))
        decode[key]=assignments
    for k,group in ledger.items():
        m.add(sum(group)<=periods[k].capacity)
    start=monotonic()
    info=dict(build_s=start-build,choices=len(hint),groups=len(types),stages=[])
    for name,terms in values.items():
        m.clear_hints()
        for v,count in hint.items():
            m.add_hint(v,count)
        m.minimize(sum(terms))
        s=cp_model.CpSolver()
        s.parameters.num_search_workers=CONFIG["workers"]
        s.parameters.max_time_in_seconds=CONFIG["seconds"]
        s.parameters.random_seed=CONFIG["seed"]
        s.parameters.max_memory_in_mb=CONFIG["memory_mib"]
        status=s.solve(m)
        if status in (cp_model.INFEASIBLE,cp_model.MODEL_INVALID):
            raise ValueError("No guarded incumbent: "+m.validate())
        record=dict(criterion=name,status=s.status_name(status),solver_s=s.wall_time,
                    branches=s.num_branches,conflicts=s.num_conflicts)
        info["stages"].append(record)
        if status==cp_model.UNKNOWN:
            break
        score=round(s.objective_value)
        new={v:s.value(v) for v in hint}
        record.update(objective=score,bound=s.best_objective_bound)
        if status==cp_model.FEASIBLE:
            # Retain the incumbent if an early, incomplete solve reports a worse candidate.
            incumbent=sum(hint[v]*prices[v][name] for v in hint)
            record["retained"]=incumbent<score
            if incumbent>=score:
                hint=new
            break
        hint=new
        m.add(sum(terms)==score)
    solution=[""]*len(plan)
    for key,vars_by_route in decode.items():
        ids=types[key]
        cursor=0
        for name,v in vars_by_route.items():
            for i in ids[cursor:cursor+hint[v]]:
                solution[i]=name
            cursor+=hint[v]
        if cursor!=len(ids):
            raise ValueError("Lost person in protection pass")
    info.update(total_s=monotonic()-build)
    return solution,info
