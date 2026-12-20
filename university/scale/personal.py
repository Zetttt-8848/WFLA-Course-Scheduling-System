"""Incumbent-aware finite seat limits and individually constrained peak control."""
from collections import Counter
from time import monotonic
from ortools.sat.python import cp_model

from .balance import _model,TARGET
from .intervene import check
from .model import SPEC,read
from .audit import _tables,_check_route,_peak

DESIGN=read("guard.json")


def prior_bands(d,prior):
    return Counter(str(p["band"]) for p,selection in zip(d["students"],prior,strict=True) if selection)


def protect_ceiling(proof,needed):
    """Reserve whole homogeneous laboratory sections before attempting optional admissions."""
    size=proof["seats"]
    q=proof["by_band"]
    check(all(n<=q.get(band,0) for band,n in needed.items()),"Unavailable incumbent")
    reserved={k:(needed[k]+size-1)//size for k in q}
    extra=proof["places"]-sum(reserved.values())
    check(extra>=0,"Existing lab commitments impossible")
    prefix=sum(min(size*reserved[k],n) for k,n in q.items())
    remaining=[max(0,n-size*reserved[k]) for k,n in q.items()]
    full=sum(t//size for t in remaining)
    tails=sorted((t%size for t in remaining),reverse=True)
    upper=prefix+size*min(extra,full)+sum(tails[:max(0,extra-full)])
    return dict(required=dict(needed),reserved=reserved,usable_in_reserved=prefix,free_sections=extra,
                protected_upper=upper,over_floor=max(upper-proof["can_stay_cool"],proof["forced_protected_peak"]))


def check_ceiling(d,prior,proof,value,plan):
    """Check every protected identity, the bound and individual alternatives independently."""
    from itertools import product
    size=proof["seats"]
    needed=Counter(str(p["band"]) for p,a in zip(d["students"],prior,strict=True) if a)
    groups=proof["by_band"]
    gains=[]
    base=0
    occupied=Counter()
    for key,total in groups.items():
        done=0
        for offset in range(0,total,size):
            gain=min(size,total-offset)
            if done<needed[key]:
                occupied[key]+=1
                base+=gain
            else:
                gains.append(gain)
            done+=gain
    remain=proof["places"]-sum(occupied.values())
    upper=base+sum(sorted(gains,reverse=True)[:remain])
    check(value["required"]==dict(needed) and value["free_sections"]==remain and
          value["usable_in_reserved"]==base and value["protected_upper"]==upper and
          value["reserved"]=={k:occupied[k] for k in groups} and
          value["over_floor"]==max(proof["forced_protected_peak"],upper-proof["can_stay_cool"]),
          "Incumbent seat bound mismatch")
    if not plan:
        return
    when,cross,_=_tables(d)
    by_id={s["id"]:s["pool"] for s in plan["sections"]}
    admissible={}
    peaks={}
    total=0
    for p,old,new in zip(d["students"],prior,plan["assignments"],strict=True):
        check(not old or new,"Displaced an incumbent")
        if not new:
            continue
        total+=1
        role=tuple(by_id[t] for t in new)
        if role not in peaks:
            peaks[role]=_peak(d,when,role)
        if peaks[role]<=TARGET:
            continue
        code=tuple(p[k] for k in ("band","blocked","preferred","alternate","ready","credits"))
        if code not in admissible:
            menu=[[k for k,x in d["pools"].items() if x["role"]==r and x["band"] in (None,p["band"])]
                  for r in ("core","lecture","lab","elective")]
            admissible[code]=any(not _check_route(p,path,d,cross) and _peak(d,when,path)<=TARGET
                                 for path in product(*menu))
        check(not admissible[code],"Individually avoidable excess")
    check(total<=upper,"Exceeded a seat bound")


def solve(d,prior):
    start=monotonic()
    model,rows,opened,scores,proof=_model(d,prior,personal=True)
    bound=protect_ceiling(proof,prior_bands(d,prior))
    k,old,hot,preferred=scores
    limits=SPEC["limits"]
    n=len(prior)
    model.add(k<=bound["protected_upper"])
    try_tight=model.new_bool_var("optimistic_targets")
    model.add(k==bound["protected_upper"]).only_enforce_if(try_tight)
    model.add(hot==bound["over_floor"]).only_enforce_if(try_tight)
    log=dict(capacity=proof,personal=bound,status="UNKNOWN",stages=[],groups=len(rows),
             compile_s=monotonic()-start,search_s=0,objective_basis="original audit identity only")
    best=None
    for name in ("joint_bound","best_available"):
        tight=name=="joint_bound"
        seconds=min(6 if tight else limits["search_seconds"],limits["search_seconds"]-(monotonic()-start)-.12)
        if seconds<=0:
            break
        model.clear_assumptions()
        model.add_assumption(try_tight if tight else try_tight.Not())
        model.maximize(preferred if tight else ((n+1)*k-hot)*(n+1)+preferred)
        engine=cp_model.CpSolver()
        engine.parameters.random_seed=SPEC["seed"]
        engine.parameters.max_memory_in_mb=limits["memory_mib"]
        engine.parameters.num_search_workers=limits["workers"]
        engine.parameters.max_time_in_seconds=seconds
        status=engine.solve(model)
        check(status!=cp_model.MODEL_INVALID,"Malformed scheduling problem")
        log["search_s"]+=engine.wall_time
        log["stages"].append(dict(name=name,status=engine.status_name(status),seconds=engine.wall_time,
                                   budget=seconds,branches=engine.num_branches,conflicts=engine.num_conflicts))
        if status not in (cp_model.FEASIBLE,cp_model.OPTIMAL):
            if not tight:
                log["status"]=engine.status_name(status)
            continue
        best=dict(pools={key:engine.value(v) for key,v in opened.items()},
                  routes=[[engine.value(v) for v in xx] for xx in rows])
        K,before,excess,first=(engine.value(v) for v in scores)
        log.update(status=engine.status_name(status),K=K,protected_hot=before,hot=excess,preferred=first,
                   objective=((n+1)*K+first)*(4*n+1)-sum(best["pools"].values()))
        break
    log["optimization_s"]=monotonic()-start
    return best,log
