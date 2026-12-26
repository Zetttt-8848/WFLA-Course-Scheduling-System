"""Class cancellation in a fixed timetable. Only whole demand packages can be served."""
from __future__ import annotations

from collections import defaultdict,Counter
from time import monotonic

from ortools.sat.python import cp_model

from .econ_grid import cohort,evidence
from .econ_solver import calendar,options
from .econ_follow import CANCEL as CFG


class Indexed:
    """Read once per timetable. All 173 incidents are independent draws from this state."""
    def __init__(self,case,plan):
        self.plan=plan
        self.caps={k:v.capacity for k,v in calendar(case["policy"]).items()}
        self.rows=cohort(case["pair_share"])
        self.groups=defaultdict(list)
        self.affected=defaultdict(set)
        self.used=Counter()
        self.choices={}
        self.neighbors=defaultdict(set)
        self.class_course={k:x["course"] for k,x in evidence()[0].items()}
        self.same=defaultdict(list)
        for i,(_,group,_) in enumerate(self.rows):
            self.groups[group].append(i)
            if group not in self.choices:
                self.choices[group]={"+".join(r.keys):r.resources for r in options(group,case["gap"],case["policy"])}
                for course in group:
                    self.neighbors[course].update(group)
            if plan[i]:
                resources=self.choices[group][plan[i]]
                self.same[group,plan[i]].append(i)
                self.used.update(resources)
                for k in resources:
                    self.affected[k].add(i)
        self.component={}
        for label in self.neighbors:
            connected=set()
            stack=[label]
            while stack:
                here=stack.pop()
                if here in connected:
                    continue
                connected.add(here)
                stack.extend(c for c in self.neighbors[here] if c not in connected)
            self.component[label]=[g for g in self.groups if g[0] in connected]

    def solve(self,ccn,policy,local=None):
        start=monotonic()
        affected=self.affected[ccn]
        label=self.class_course[ccn]
        active=self.component[label]
        global_mode=policy=="global"
        lost={i:"" for i in sorted(affected)}
        if not affected or policy=="withdrawn":
            return lost,dict(status="NO_EXPOSURE" if not affected else "WITHDRAWN",elapsed_s=monotonic()-start)
        if global_mode and local is None:
            raise ValueError("No verified local incumbent")
        if global_mode and (all(local[i] for i in affected) or len(active)==1):
            # Complete restoration reaches the pre-incident K upper bound. A single
            # course component has one shared lecture and disjoint child capacities.
            return local.copy(),dict(status="MATCHED_BOUND",elapsed_s=monotonic()-start)
        if len(active)==1:
            group,=active
            if len(group)!=1:
                raise ValueError("Unexpected isolated paired request")
            queue=list(sorted(affected,reverse=True))
            for route,keys in self.choices[group].items():
                if ccn in keys:
                    continue
                # Same lecture is used by every state of each of these affected people.
                for _ in range(min(len(queue),self.caps[route]-self.used[route])):
                    lost[queue.pop()]=route
            return lost,dict(status="SINGLE_COURSE_BOUND",elapsed_s=monotonic()-start)
        if global_mode:
            answer,log=joint(self,active,ccn,affected,local)
        else:
            answer,log=repair(self,ccn,affected)
        log["elapsed_s"]=monotonic()-start
        return answer,log


def optimize(m):
    s=cp_model.CpSolver()
    s.parameters.num_search_workers=CFG["workers"]
    s.parameters.random_seed=CFG["seed"]
    s.parameters.max_time_in_seconds=CFG["solver_seconds"]
    s.parameters.max_memory_in_mb=CFG["memory_mib"]
    status=s.solve(m)
    if status in (cp_model.MODEL_INVALID,cp_model.INFEASIBLE):
        raise ValueError("The valid lower incumbent was lost: "+m.validate())
    ok=status in (cp_model.FEASIBLE,cp_model.OPTIMAL)
    return s,dict(status=s.status_name(status),solver_s=s.wall_time,variables=len(m.proto.variables),
             constraints=len(m.proto.constraints),branches=s.num_branches,conflicts=s.num_conflicts,
             objective=round(s.objective_value) if ok else None,bound=s.best_objective_bound if ok else None)


def repair(data,ccn,affected):
    """Fixed unaffected IDs. Charge for each component changed among successful restores."""
    m=cp_model.CpModel()
    reserved=data.used.copy()
    groups=defaultdict(list)
    for i in sorted(affected):
        group,old=data.rows[i][1],data.plan[i]
        reserved.subtract(data.choices[group][old])
        groups[group,old].append(i)
    occupied=defaultdict(list)
    units=[]
    changes=[]
    choices=defaultdict(list)
    for key,ids in groups.items():
        g,prior=key
        previous=prior.split("+")
        for route,keys in data.choices[g].items():
            if ccn in keys or any(reserved[k]>=data.caps[k] for k in keys):
                continue
            v=m.new_int_var(0,len(ids),"")
            choices[key].append((v,route))
            for k in keys:
                occupied[k].append(v)
            units.append(v)
            changes.append(sum(a!=b for a,b in zip(previous,route.split("+"),strict=True))*v)
        m.add(sum(v for v,_ in choices[key])<=len(ids))
    for k,variables in occupied.items():
        m.add(sum(variables)<=data.caps[k]-reserved[k])
    m.maximize((2*len(affected)+1)*sum(units)-sum(changes))
    s,log=optimize(m)
    changed={i:"" for i in sorted(affected)}
    if log["status"]!="UNKNOWN":
        for key,items in choices.items():
            queue=groups[key].copy()
            for v,route in items:
                for _ in range(s.value(v)):
                    changed[queue.pop()]=route
    return changed,log


def joint(data,active,ccn,affected,local):
    """Aggregate route counts. Any overlap with old undamaged routes can be retained by ID."""
    m=cp_model.CpModel()
    used=defaultdict(list)
    choices={}
    intact=[]
    complete=[]
    recover=[]
    base=len(data.plan)+1
    warm=Counter()
    for g in active:
        for i in data.groups[g]:
            warm[g,local.get(i,data.plan[i])]+=1
    for g in active:
        ids=data.groups[g]
        hurt=sum(i in affected for i in ids)
        safe=sum(bool(data.plan[i]) and i not in affected for i in ids)
        options_for={}
        for route,keys in data.choices[g].items():
            if ccn in keys:
                continue
            v=m.new_int_var(0,min(len(ids),*(data.caps[k] for k in keys)),"")
            options_for[route]=v
            m.add_hint(v,warm[g,route])
            for k in keys:
                used[k].append(v)
            old=len(data.same.get((g,route),()))
            if old:
                z=m.new_int_var(0,old,"")
                m.add(z<=v)
                intact.append(z)
        choices[g]=options_for
        count=sum(options_for.values())
        m.add(count>=safe)
        m.add(count<=len(ids))
        complete.append(count)
        if hurt:
            w=m.new_int_var(0,hurt,"")
            m.add(w<=count-safe)
            recover.append(w)
    for k,values in used.items():
        m.add(sum(values)<=data.caps[k])
    m.maximize(base*base*sum(recover)+base*sum(complete)+sum(intact))
    s,log=optimize(m)
    if log["status"]=="UNKNOWN":
        return local.copy(),log
    updated={}
    for g,variables in choices.items():
        pending={key:s.value(v) for key,v in variables.items()}
        undamaged,damaged,previously_blank=[],[],[]
        for i in data.groups[g]:
            old=data.plan[i]
            if not old:
                previously_blank.append(i)
            elif i in affected:
                damaged.append(i)
            elif pending.get(old,0)>0:
                pending[old]-=1
            else:
                undamaged.append(i)
        stream=[key for key,n in pending.items() for _ in range(n)]
        if len(stream)<len(undamaged):
            raise ValueError("Undamaged service reduced")
        for j,i in enumerate(undamaged+damaged+previously_blank):
            value=stream[j] if j<len(stream) else ""
            if data.plan[i]!=value:
                updated[i]=value

    def rank(candidate):
        return (sum(bool(candidate[i]) for i in affected),
                sum(bool(x)-bool(data.plan[i]) for i,x in candidate.items()),
                -sum(bool(data.plan[i]) and i not in affected for i in candidate))
    if rank(local)>=rank(updated):
        log["retained"]=True
        return local.copy(),log
    return updated,log
