"""Separate budgets to test sharpness of a lab-room bound and an elective timing change."""
from __future__ import annotations
from collections import defaultdict
from copy import deepcopy
from pathlib import Path
from time import monotonic
from datetime import datetime,timezone
import argparse

from ortools.sat.python import cp_model

from .model import HERE, SPEC, read, manifest, schools
from .runner import replay, write, _load, unit_path, _report
from .solver import _decode, _routes, _overlap, _resources
from .audit import audit,limits
from ..campus.runner import environment,peak_mib
from ..campus.protocol import digest

DESIGN=read("interventions.json")
VERSION=DESIGN["id"]
DEST=HERE/VERSION


def check(test,msg):
    if not test:
        raise ValueError(msg)


def reference(key,arm):
    source=DESIGN["variants"][arm]["source"]
    path=unit_path(HERE/"evidence",key,source)
    packet=_load(path)
    check(packet["run"]["environment"]["revision"]==DESIGN["source_revision"],"Wrong source revision")
    ref=replay(path,details=True)
    check(ref["ledger"]["audit"]["valid"],"No verified baseline")
    return ref


def adapt(orig,arm):
    """Change only the specified budget. Keep the entire observed baseline input intact."""
    policy=DESIGN["variants"][arm]
    check(orig["scenario_id"]==policy["source"],"Mixed resource conditions")
    d={**orig,"scenario_id":arm,"rooms":orig["rooms"].copy(),"slots":deepcopy(orig["slots"])}
    floor=limits(orig)["minimum_additional_lab_rooms_lower_bound"]
    extra={"none":0,"lower bound":floor,"max(0, lower bound - 1)":max(0,floor-1)}[policy["plus_rooms"]]
    template=next(r for r in orig["rooms"].values() if r["family"]=="lab")
    for i in range(extra):
        identifier=f"added-lab-{i}"
        check(identifier not in d["rooms"],"Existing facility")
        d["rooms"][identifier]=deepcopy(template)
    delay=policy["delay_minutes"]
    if delay:
        check(not any(s["blocked"] in ("C","D") for s in orig["students"]),"Delay changes unavailability")
        for slot in ("C","D"):
            days,a,b=d["slots"][slot]
            d["slots"][slot]=[days,a+delay,b+delay]
    d["counterfactual"]=dict(study=VERSION,design=digest(DESIGN),source=policy["source"],added_rooms=extra,
                              added_seats=extra*template["capacity"]*len(template["slots"]),delay=delay)
    return d


def groups(d,allocation):
    check(len(allocation)==len(d["students"]),"Different incumbent cohort")
    sets=defaultdict(list)
    for p,was in zip(d["students"],allocation,strict=True):
        key=tuple(p[k] for k in ("band","blocked","ready","preferred","alternate"))
        sets[(key,bool(was))].append(p["id"])
    conflicts=_overlap(d)
    for (key,protected),members in sets.items():
        yield members,protected,key[3],list(_routes(d,key,conflicts))


def solve(d,prior):
    """Keep the exact grouped assignment formulation, separating the protected group."""
    start=monotonic()
    model=cp_model.CpModel()
    n=len(d["students"])
    terms=[]
    first=[]
    partitions=[]
    loads=defaultdict(list)
    for ids,protected,preferred,routes in groups(d,prior):
        xs=[]
        for route in routes:
            v=model.new_int_var(0,len(ids),"members")
            xs.append(v)
            if d["pools"][route[-1]]["track"]==preferred:
                first.append(v)
            for pool in route:
                loads[pool].append(v)
        if protected:
            model.add(sum(xs)==len(ids))
        else:
            model.add(sum(xs)<=len(ids))
        partitions.append(xs)
        terms.extend(xs)

    rooms,staff=_resources(d)
    room_use,staff_use=defaultdict(list),defaultdict(list)
    sections={}
    for name,p in d["pools"].items():
        r,t=(p["room_family"],p["slot"]),(p["role"],p["slot"])
        x=model.new_int_var(0,min(len(rooms[r]),len(staff[t])),"open")
        sections[name]=x
        room_use[r].append(x)
        staff_use[t].append(x)
        model.add(sum(loads[name])<=x*p["seats"])
        model.add(sum(loads[name])>=(x-1)*p["seats"]+1)
    for by_type,stock in [(room_use,rooms),(staff_use,staff)]:
        for key,xs in by_type.items():
            model.add(sum(xs)<=len(stock[key]))
    objective=((n+1)*sum(terms)+sum(first))*(4*n+1)-sum(sections.values())
    model.maximize(objective)
    engine=cp_model.CpSolver()
    lim=SPEC["limits"]
    engine.parameters.max_time_in_seconds=lim["search_seconds"]
    engine.parameters.num_search_workers=lim["workers"]
    engine.parameters.max_memory_in_mb=lim["memory_mib"]
    engine.parameters.random_seed=SPEC["seed"]
    compile_s=monotonic()-start
    code=engine.solve(model)
    log=dict(status=engine.status_name(code),groups=len(partitions),route_vars=len(terms),
             sections=len(sections),compile_s=compile_s,search_s=engine.wall_time,
             conflicts=engine.num_conflicts,branches=engine.num_branches)
    if code not in (cp_model.FEASIBLE,cp_model.OPTIMAL):
        return None,log
    log.update(K=engine.value(sum(terms)),preferred=engine.value(sum(first)),objective=engine.value(objective),
               objective_upper=engine.best_objective_bound)
    return dict(pools={name:engine.value(x) for name,x in sections.items()},
                routes=[[engine.value(v) for v in xs] for xs in partitions]),log


class _Counts:
    """Adapter for reusing the archived deterministic decoder. No solver is called on replay."""
    @staticmethod
    def value(x):
        return x


def decode(d,prior,certificate):
    if certificate is None:
        return None
    check(set(certificate["pools"])==set(d["pools"]),"Missing pool")
    for k,x in certificate["pools"].items():
        check(type(x) is int and 0<=x<=len(d["rooms"]),"Unrecognized opening count")
    packed=[]
    for (ids,protected,_,choices),amounts in zip(groups(d,prior),certificate["routes"],strict=True):
        check(all(type(q) is int and q>=0 for q in amounts) and sum(amounts)<=len(ids)
              and (not protected or sum(amounts)==len(ids)),"Route or continuity violation")
        packed.append((ids,list(zip(choices,amounts,strict=True))))
    return _decode(d,packed,certificate["pools"],_Counts(),SPEC["seed"])


def compare(d,ref,plan,a,log,timing):
    stats=_report(d,a,log,timing)
    old=ref["summary"]
    voters=ref["witness"]["assignments"]
    old_a=ref["ledger"]["audit"]
    n=stats["N"]
    old_bounds=old["bounds"]
    eligible=sum(p["ready"] for p in d["students"])
    control=d["counterfactual"]
    info={**control,"K_before":old["K"],"eligible_upper":eligible,"groups_before":old["groups_below"],
          "lab_floor":old_bounds["minimum_additional_lab_rooms_lower_bound"],
          "primary_before":old["preferred"],"sections_before":old["sections"],
          "rooms_before":old["rooms"],"teachers_before":old["teachers"],
          "original_ledger_hash":digest(voters),"old_load_student":old["student_load_p95"],
          "old_load_instructor":old["instructor_load_p95"]}
    if a["valid"]:
        seats=plan["assignments"]
        losses=sum(bool(x) and not bool(y) for x,y in zip(voters,seats,strict=True))
        new=sum(bool(y) and not bool(x) for x,y in zip(voters,seats,strict=True))
        check(losses==0 and a["K"]<=eligible and a["K"]==new+old["K"],"Unexplained change or lost student")
        groups_before={tuple(g["group"]):g for g in old_a["groups"]}
        check(len(groups_before)==len(a["groups"]),"Missing groups")
        for g in a["groups"]:
            before=groups_before[tuple(g["group"])]
            check(g["N"]==before["N"] and g["K"]>=before["K"],"Group or denominator drift")
        exact=(control["source"]=="lab_tight" and stats["threshold_met"] and
               control["added_rooms"]==info["lab_floor"])
        info.update(lost=losses,newly_complete=new,groups_improved=sum(
            g["K"]>groups_before[tuple(g["group"])]["K"] for g in a["groups"]),
            groups_rescued=old["groups_below"]-a["groups_below"],
            sharp_minimum_rooms=bool(exact),group_hash=digest(a["groups"]))
        check(n==sum(a["counts"].values()),"Inconsistent outcome counts")
    stats["changes"]=info
    return stats


def run(key,arm,folder):
    env=environment()
    check(env["commit"] and env["dirty"] is False,"Use a clean checkout")
    ref=reference(key,arm)
    t0=monotonic()
    started=datetime.now(timezone.utc).isoformat()
    d=adapt(ref["input"],arm)
    frozen=manifest(d)
    check(frozen["demand_hash"]==digest(ref["input"]["students"]),"Changed student cohort")
    target=Path(folder)/key/arm
    write(target/"registration.json",dict(environment=env,manifest=frozen,control=d["counterfactual"],
                                         reference_hash=digest(ref["witness"])))
    prior=ref["witness"]["assignments"]
    t1=monotonic()
    cert,log=solve(d,prior)
    p=decode(d,prior,cert)
    t2=monotonic()
    a=audit(d,p)
    t3=monotonic()
    timing=dict(prepare_s=t1-t0,solve_decode_s=t2-t1,audit_s=t3-t2,total_s=t3-t0,peak_mib=peak_mib())
    output=compare(d,ref,p,a,log,timing)
    record=dict(log=log,timing=timing,started_utc=started,certificate=cert,plan_hash=digest(p),audit_hash=digest(a),
                summary=output)
    write(target/"result.json",record)
    return output


def inspect(key,arm,item):
    ref=reference(key,arm)
    d=adapt(ref["input"],arm)
    meta=item["registration"]
    check(meta["environment"]["commit"] and meta["environment"]["dirty"] is False and
          meta["manifest"]==manifest(d) and meta["control"]==d["counterfactual"] and
          meta["reference_hash"]==digest(ref["witness"]),"Invalid experiment registration")
    r=item["result"]
    p=decode(d,ref["witness"]["assignments"],r["certificate"])
    a=audit(d,p)
    stats=compare(d,ref,p,a,r["log"],r["timing"])
    check(r["plan_hash"]==digest(p) and r["audit_hash"]==digest(a) and
          digest(stats)==digest(r["summary"]),"Replay mismatch")
    return stats,a,ref["ledger"]["audit"]


def released(key):
    f=DEST/(key+".json")
    packet=_load(f)
    verify=packet["arms"]
    check(packet["digest"]==digest(verify) and set(verify)==set(DESIGN["variants"]),"Damaged panel")
    return verify


def process(key,action,folder=None):
    if action=="run":
        for arm in DESIGN["variants"]:
            f=Path(folder)/key/arm
            if (f/"result.json").exists():
                previous={k:_load(f/(k+".json")) for k in ("registration","result")}
                yield inspect(key,arm,previous)[0]
            else:
                yield run(key,arm,folder)
        return
    if action=="release":
        panels={}
        for arm in DESIGN["variants"]:
            src=Path(folder)/key/arm
            panels[arm]={k:_load(src/(k+".json")) for k in ("registration","result")}
    else:
        panels=released(key)
    for arm in DESIGN["variants"]:
        yield inspect(key,arm,panels[arm])[0]
    if action=="release":
        write(DEST/(key+".json"),dict(digest=digest(panels),arms=panels))


def progress_rows():
    for key in schools():
        path=DEST/(key+".json")
        if not path.exists():
            continue
        for arm,item in released(key).items():
            x=item["result"]["summary"]
            check(x["school_id"]==key and x["scenario_id"]==arm and x["pass_95"] is None and
                  x["evidence_type"]=="synthetic","Wrong school or classification")
            yield dict(school_id=key,term=SPEC["term"],scenario_id="scale_"+arm,run_id=VERSION,
                       evidence_type="synthetic",pass_95=None,blocker="counterfactual_synthetic_only",
                       artifact_path="university/scale/"+VERSION+"/"+key+".json",
                       coverage=dict(changes=x["changes"],threshold_met=x["threshold_met"],solver=x["solver_status"],
                                     groups_below=x["groups_below"],bounds=x["bounds"]),
                       **{k:x[k] for k in ("N","K","hard_violations","runtime_s","student_load_p95",
                                          "instructor_load_p95","status")})


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation",choices=("run","release","verify"))
    cli.add_argument("--out",type=Path)
    cli.add_argument("--parts",type=int,default=1)
    cli.add_argument("--partition",type=int,default=0)
    args=cli.parse_args()
    if not 0<=args.partition<args.parts or (args.operation!="verify" and not args.out):
        cli.error("Use distinct partitions and an explicit output directory")
    for i,key in enumerate(schools()):
        if i%args.parts==args.partition:
            for r in process(key,args.operation,args.out):
                print(key,r["scenario_id"],r["K"],r["N"],r["threshold_met"],r["changes"].get("lost"),
                      r["changes"].get("groups_rescued"),flush=True)
