"""Service, concentration and equity on a fixed and individually checked roster."""
from __future__ import annotations
from collections import Counter, defaultdict
from time import monotonic

from ortools.sat.python import cp_model

from ..policies import teaching_dates
from .model import read,SPEC
from .intervene import groups,check,decode
from .solver import _resources,_clock
from .audit import _groups

DESIGN=read("balance.json")
VERSION=DESIGN["id"]
TARGET=DESIGN["individual_peak_minutes"]


def capacity(counts,places,size):
    """Ignore all other restrictions, splitting an indivisible section is still forbidden."""
    check(size>0 and places>=0 and all(v>=0 for v in counts.values()),"Bad relaxation")
    full=sum(total//size for total in counts.values())
    tail=sorted((total%size for total in counts.values()),reverse=True)
    best=size*min(places,full)+sum(tail[:max(0,places-full)])
    return dict(max_K=best,compatible=sum(counts.values()),by_band={str(k):counts[k] for k in sorted(counts)},
                full_sections=full,tail_segments=tail,places=places,seats=size)


def _relax(d,counts):
    lab=[p for p in d["pools"].values() if p["role"]=="lab"]
    check(len({p["seats"] for p in lab})==1 and all(p["band"] is not None for p in lab),
          "Only homogeneous band-specific lab sections are eligible for this bound")
    slots={p["slot"] for p in lab}
    places=sum(len(slots.intersection(r["slots"])) for r in d["rooms"].values() if r["family"]=="lab")
    return capacity(counts,places,lab[0]["seats"])


def _concentrated(d):
    # Once per distinct route, accounting for actual exceptions in the school calendar.
    dates={k:teaching_dates({"calendar":d["calendar"]},week,start=_clock(a),end=_clock(b))
           for k,(week,a,b) in d["slots"].items()}
    lookup={}
    def evaluate(route):
        if route not in lookup:
            totals=Counter()
            for key in route:
                x=d["pools"][key]
                slot=x["slot"]
                _,a,b=d["slots"][slot]
                for date in dates[slot]:
                    totals[date]+=(b-a)*d["intensity"][x["role"]]
            lookup[route]=max(totals.values())>TARGET
        return lookup[route]
    return evaluate


def _model(d,prior,*,personal=False):
    model=cp_model.CpModel()
    high=_concentrated(d)
    by=Counter()
    allocations=[]
    use=defaultdict(list)
    complete=[]
    preferred=[]
    excessive=[]
    old=[]
    protected_n=0
    cool=0
    forced_hot=0
    for members,protected,first,paths in groups(d,prior):
        n=len(members)
        if paths:
            by[d["students"][members[0]-1]["band"]]+=n
        if protected:
            check(bool(paths),"Previous entry has no route")
            protected_n+=n
        can_reduce=any(not high(r) for r in paths)
        if can_reduce:
            cool+=n
        elif protected:
            forced_hot+=n
        xs=[]
        for route in paths:
            x=model.new_int_var(0,n,"flow")
            xs.append(x)
            if high(route):
                if personal and can_reduce:
                    model.add(x==0)
                excessive.append(x)
                if protected:
                    old.append(x)
            if d["pools"][route[-1]]["track"]==first:
                preferred.append(x)
            for pool in route:
                use[pool].append(x)
        model.add(sum(xs)==n if protected else sum(xs)<=n)
        complete.extend(xs)
        allocations.append(xs)
    bound=_relax(d,by)
    rooms,staff=_resources(d)
    by_room,by_staff=defaultdict(list),defaultdict(list)
    opened={}
    for pid,p in d["pools"].items():
        r,t=(p["room_family"],p["slot"]),(p["role"],p["slot"])
        q=model.new_int_var(0,min(len(rooms[r]),len(staff[t])),"sections")
        opened[pid]=q
        by_room[r].append(q)
        by_staff[t].append(q)
        model.add(sum(use[pid])<=p["seats"]*q)
        model.add(sum(use[pid])>=(q-1)*p["seats"]+1)
    for used,stock in ((by_room,rooms),(by_staff,staff)):
        for k,totals in used.items():
            model.add(sum(totals)<=len(stock[k]))
    k,peak,incumbent,first=map(sum,(complete,excessive,old,preferred))
    model.add(k<=bound["max_K"])
    model.add(k>=protected_n)
    model.add(peak>=k-cool)
    model.add(incumbent>=forced_hot)
    model.add(peak>=incumbent)
    model.add(first<=k)
    return model,allocations,opened,(k,incumbent,peak,first),dict(**bound,can_stay_cool=cool,
                                                  forced_protected_peak=forced_hot,protected=protected_n)


def solve(d,prior):
    """Staged bounded optimization, with analytic cuts independent of trial outcomes."""
    start=monotonic()
    m,allocations,opened,scores,proof=_model(d,prior)
    n=len(prior)
    limits=SPEC["limits"]
    k,incumbent,peak,preferred=scores
    log=dict(status="UNKNOWN",capacity=proof,stages=[],compile_s=monotonic()-start,groups=len(allocations),
             search_s=0,route_vars=sum(len(row) for row in allocations),sections=len(opened))
    stages=[("complete",-k,4),("peak",(n+1)*incumbent+peak,6),("preferred",-preferred,limits["search_seconds"])]
    best=None
    last=None
    for name,objective,allocation in stages:
        available=min(allocation,limits["search_seconds"]-(monotonic()-start)-0.10)
        if available<=0:
            break
        m.minimize(objective)
        engine=cp_model.CpSolver()
        engine.parameters.num_search_workers=limits["workers"]
        engine.parameters.random_seed=SPEC["seed"]
        engine.parameters.max_memory_in_mb=limits["memory_mib"]
        engine.parameters.max_time_in_seconds=available
        result=engine.solve(m)
        status=engine.status_name(result)
        record=dict(name=name,status=status,budget=available,seconds=engine.wall_time,
                    branches=engine.num_branches,conflicts=engine.num_conflicts)
        log["search_s"]+=engine.wall_time
        log["stages"].append(record)
        if result not in (cp_model.FEASIBLE,cp_model.OPTIMAL):
            check(result!=cp_model.MODEL_INVALID,"Invalid model")
            if best is None:
                log["status"]=status
            break
        values=tuple(engine.value(v) for v in scores)
        K,protected_hot,hot,primary=values
        rank=(-K,protected_hot,hot,-primary)
        record.update(values=list(values),value=engine.value(objective),bound=engine.best_objective_bound)
        if last is None or rank<last:
            last=rank
            best=dict(pools={key:engine.value(q) for key,q in opened.items()},
                      routes=[[engine.value(x) for x in row] for row in allocations])
            # 'objective' is the original model's audit checksum, never the new selection rule.
            log.update(status="FEASIBLE",K=K,protected_hot=protected_hot,hot=hot,preferred=primary,
                       objective=((n+1)*K+primary)*(4*n+1)-sum(best["pools"].values()))
        if result!=cp_model.OPTIMAL:
            break
        m.add(objective==record["value"])
        m.clear_hints()
        for x in opened.values():
            m.add_hint(x,engine.value(x))
        for row in allocations:
            for x in row:
                m.add_hint(x,engine.value(x))
    else:
        log.update(status="OPTIMAL")
    log["optimization_s"]=monotonic()-start
    return best,log


def _cell(person):
    return tuple(person[k] for k in ("band","blocked","ready","preferred","alternate"))


def redistribute(d,prior,plan):
    """Swap a whole package only within an unprotected, identical scheduling class."""
    ids=defaultdict(lambda:[[],[]])
    groups_for=[]
    n=Counter()
    successes=Counter()
    chosen=list(plan["assignments"])
    for i,(person,was,basket) in enumerate(zip(d["students"],prior,chosen,strict=True)):
        tags=frozenset(_groups(person))
        groups_for.append(tags)
        n.update(tags)
        if basket:
            successes.update(tags)
        if not was:
            ids[_cell(person)][bool(basket)].append(i)
    target={k:(95*v+99)//100 for k,v in n.items()}
    def penalty(k,change=0):
        return max(0,target[k]-successes[k]-change)**2/n[k]
    def score():
        return sum(penalty(k) for k in sorted(n))
    def gain(i):
        return sum(penalty(k)-penalty(k,1) for k in sorted(groups_for[i]))
    def cost(i):
        return sum(penalty(k,-1)-penalty(k) for k in sorted(groups_for[i]))
    old=score()
    swaps=[]
    for waiting,assigned in ids.values():
        if not waiting or not assigned:
            continue
        for a,b in zip(sorted(waiting,key=gain,reverse=True),sorted(assigned,key=cost)):
            left=groups_for[a]-groups_for[b]
            right=groups_for[b]-groups_for[a]
            change=(sum(penalty(k,1)-penalty(k) for k in sorted(left))+
                    sum(penalty(k,-1)-penalty(k) for k in sorted(right)))
            if change < -1e-10:
                chosen[a],chosen[b]=chosen[b],chosen[a]
                successes.update(left)
                successes.subtract(right)
                swaps.append([a,b])
    after=score()
    check(after<=old+1e-8 and (not swaps or after<old),"Fairness score increased")
    return {**plan,"assignments":chosen},dict(swaps=swaps,before=old,after=after)


def replay_plan(d,prior,certificate):
    if certificate is None:
        return None,None
    plain=decode(d,prior,certificate)
    plan,equity=redistribute(d,prior,plain)
    return plan,equity
