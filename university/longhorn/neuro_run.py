"""Replay and pack one UT CNS advising term on a frozen factorial grid."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime,timezone
from itertools import product,groupby
from math import isfinite
import os
from pathlib import Path
from time import monotonic

from ..campus.protocol import digest
from ..campus.runner import read,save,environment,peak_mib
from ..berkeley.econ_check import compare
from .neuro_data import BASE,CFG,PLUS,EDITIONS,read_local,prepare,diagram,edition_rows
from .neuro_pack import Paths,score
from .neuro_audit import Audit
from .neuro_fixed import Commitments,LaterEvents

ARCHIVE=BASE/"neuro_results.json"
QUOTAS=CFG["simulated_net_seats_per_number_and_shared_room_interval"]
MODES=("first","protected")


def sources():
    files=[BASE/(f+".py") for f in ("diagram","holds","neuro_data","neuro_audit","neuro_pack",
                                    "neuro_run","neuro_fixed")]
    files+=[BASE.parent/"policies"/("austin"+f+".py") for f in (
            "","_notes","_hb","_rotation","_neuro","_revisions","_cs312","_tip","_finals","_updates","_events")]
    files.extend([BASE.parent/"berkeley"/"econ_check.py"])
    return dict(protocol=digest([CFG,PLUS]),analysis=digest({p.name:p.read_text("utf8") for p in files}))


def keys():
    yield from product(EDITIONS,CFG["rotation"],CFG["transfer_after_printed_end"])


def cohorts():
    yield from product(CFG["cohort_sizes"],QUOTAS)


def pack(plan):
    return [[sum(1 for _ in g),list(k)] for k,g in groupby(plan)]


def restore(encoded,n):
    result=[]
    for count,path in encoded:
        if (type(count) is not int or count<=0 or count+len(result)>n or type(path) is not list
                or (path and (len(path)!=len(CFG["slots"]) or len(set(path))!=len(path)))
                or any(type(u) is not str or not u.isdigit() or len(u)!=5 for u in path)):
            raise ValueError("Invalid ordinal allocation")
        result.extend([tuple(path)]*count)
    if len(result)!=n or pack(result)!=encoded:
        raise ValueError("Missing demand or noncanonical groups")
    return result


def current(log,peak):
    return (log["status"]!="TIMEOUT" and log["elapsed"]<=CFG["seconds_per_solve"]
            and peak is not None and peak<=CFG["memory_mib"])


def recount(audit,commitments,events,n,q,paths,old=None):
    record,loads=audit.verify(n,q,paths,old)
    held=commitments.check(v for path in paths for v in path)
    return dict(audit=record,held=held,later_events=events.report(paths)),loads


def solve_pair(study,engine,audit,commitments,events,n,q):
    start=monotonic()
    base,active,log=engine.initial_plan(n,q,CFG["seconds_per_solve"])
    first,loads=recount(audit,commitments,events,n,q,base)
    revised,info=engine.protect(base,active,q,CFG["seconds_per_solve"])
    protected,new=recount(audit,commitments,events,n,q,revised,loads)
    for plan,metrics in ((base,loads),(revised,new)):
        pairs,_=score(study,plan)
        if {i:pairs[row] for i,row in enumerate(plan) if row}!=metrics:
            raise ValueError("Sweep differs from direct workload calculation")
    objective=tuple(sum(s[k] for s in new.values()) for k in ("peak","adjacent"))
    if objective!=info["objective"]:
        raise ValueError("Changed load total")
    return dict(N=n,q=q,first=dict(plan=pack(base),log=log,**first),
                protected=dict(plan=pack(revised),log=info,**protected),
                paired=compare(loads,new,guarded=True),elapsed=monotonic()-start)


def prepare_panel(rows,docs,settings,commitments,full):
    t=monotonic()
    study=prepare(rows,docs,*settings)
    audit=Audit(rows,docs,*settings)
    events=LaterEvents(audit.raw)
    total=audit.crosscheck(study)
    counted=monotonic()-t
    first=dict(source=study.source,admitted=len(audit.time),excluded=len(study.exclusions),
               excluded_reasons=dict(sorted(Counter(r for reasons in study.exclusions.values() for r in reasons).items())),
               exclusion_digest=digest(study.exclusions),domain_sizes=list(map(len,study.domains)),
               complete=total,fixed=commitments.baseline,personal_bound=audit.daily_certificate())
    if not full:
        return audit,events,first
    graph=diagram(study)
    report=graph.report()
    if report["complete"]!=total:
        raise ValueError("Independent route totals disagree")
    for rank in sorted({0,total//2,total-1}) if total else []:
        audit.test_number_set(graph.route(rank))
    del graph
    t2=monotonic()
    engine=Paths(study)
    if engine.floor!=first["personal_bound"]["peak_lower"]:
        raise ValueError("Peak lower bounds disagree")
    timing=dict(input_and_independent_count=counted,diagram_s=t2-t-counted,conflict_pools_s=monotonic()-t2)
    return study,audit,events,first,engine,report,timing


def path_at(folder,i):
    return folder/f"panel-{i:02d}.json"


def run(folder,rows,docs):
    inputs=sources()
    env=environment()
    env["base_commit"]=env.pop("commit")
    env.pop("dirty",None)
    env.pop("code_sha256",None)
    previous=None
    for i,settings in enumerate(keys()):
        destination=path_at(folder,i)
        if destination.exists():
            validated(read(destination),settings)
            continue
        t=monotonic()
        started=datetime.now(timezone.utc).isoformat()
        if previous!=settings[:2]:
            fixed=Commitments(edition_rows(rows,docs,settings[0]),settings[1])
            previous=settings[:2]
        setup=monotonic()-t
        study,audit,events,metadata,engine,report,clock=prepare_panel(rows,docs,settings,fixed,True)
        cases=[solve_pair(study,engine,audit,fixed,events,n,q) for n,q in cohorts()]
        panel=dict(inputs=inputs,environment=env,key=list(settings),started=started,setup_s=setup,
                   clock=clock,summary=metadata,graph=report,cases=cases,visits=engine.visits,
                   peak_mib=peak_mib(),elapsed=monotonic()-t)
        record=dict(payload=panel,sha256=digest(panel))
        validated(record,settings)
        save(destination,record)
        print(i,settings,report,metadata["personal_bound"]["peak_lower"],panel["peak_mib"],
              "K",[r["first"]["audit"]["K"] for r in cases],"s",round(panel["elapsed"],3),flush=True)
        del engine,study,audit,events


def finite(value):
    return type(value) in (int,float) and isfinite(value) and value>=0


def validated(record,settings):
    p=record["payload"]
    if (digest(p)!=record["sha256"] or p["inputs"]!=sources() or tuple(p["key"])!=settings
            or not finite(p["elapsed"]) or not finite(p["peak_mib"])):
        raise ValueError("Different panel, protocol, analysis code or checksum")
    m=p["summary"]
    graph=p["graph"]
    if (m["complete"]!=graph["complete"] or m["admitted"]+m["excluded"]!=703
            or sum(m["domain_sizes"])!=m["admitted"] or graph["raw"]<m["complete"]
            or not 0<=graph["no_support"]<=m["admitted"]):
        raise ValueError("Mismatched intake or route count")
    lb=m["personal_bound"]
    if (sum(lb["slot_minimum_minutes"])!=lb["minimum_total"] or lb["adjacent_lower"]!=0 or
            not (lb["peak_lower"]-lb["step"])*lb["date_count"]<lb["minimum_total"]<=lb["peak_lower"]*lb["date_count"]):
        raise ValueError("Invalid peak certificate")
    for case,(n,q) in zip(p["cases"],cohorts(),strict=True):
        if (case["N"],case["q"])!=(n,q) or not finite(case["elapsed"]):
            raise ValueError("Different demand or net budget")
        prev=None
        for mode in MODES:
            v=case[mode]
            audit=v["audit"]
            plan=restore(v["plan"],n)
            complete={i for i,path in enumerate(plan) if path}
            k=len(complete)
            upper=min(n,q*len(audit["room_cut"]))
            counts=Counter(x for path in plan for x in path)
            if (audit["N"]!=n or audit["K"]!=k or audit["assignment_hash"]!=digest(plan)
                    or audit["simulated_threshold"]!=(100*k>=95*n) or audit["hard_violations"]!=0
                    or not finite(v["log"]["elapsed"]) or audit["credit_total"]!=17*k or
                    audit["coverage_upper"]!=upper or k>upper or max(counts.values(),default=0)>q
                    or audit["max_pool_use"]>q or audit["distinct_numbers"]!=len(counts)
                    or audit["known_finals"]+audit["missing_finals"]!=6*k
                    or v["held"]["numbers"]!=len(counts) or v["held"]["modified_periods"]!=0):
                raise ValueError("Invalid seat or completion record")
            if (v["log"]["status"]=="OPTIMAL" and upper!=k) or (prev is not None and prev!=complete):
                raise ValueError("Invalid proof or changed protected identities")
            prev=complete
        compare_info=case["paired"]
        if (compare_info["common"]!=k or compare_info["lost"] or compare_info["newly_complete"]
                or any(data["before"]["n"]!=k or data["after"]["n"]!=k or data["delta"]["n"]!=k
                       for data in compare_info["metrics"].values())):
            raise ValueError("Unmatched histories")
        metrics=compare_info["metrics"]
        log=case["protected"]["log"]
        objective=[round(metrics[s]["after"]["mean"]*k) if k else 0 for s in ("peak","adjacent")]
        if (any(k and metrics[s]["worse"] for s in ("peak","adjacent"))
                or list(log["objective"])!=objective or
                log["status"]=="BOUND_MATCHED" and (list(log["lower"])!=objective
                    or objective!=[lb["peak_lower"]*k,0])):
            raise ValueError("Invalid protected objective or uncertified lower bound")
    return p


def replay(p,rows,docs,fixed):
    audit,events,metadata=prepare_panel(rows,docs,p["key"],fixed,False)
    if metadata!=p["summary"]:
        raise ValueError("Evidence or independent route total changed")
    for case in p["cases"]:
        n,q=case["N"],case["q"]
        loads=[]
        for mode in MODES:
            record=case[mode]
            decoded=restore(record["plan"],n)
            verified,profile=recount(audit,fixed,events,n,q,decoded,loads[0] if loads else None)
            if any(record[key]!=v for key,v in verified.items()):
                raise ValueError("Invalid dated assignment, staffing or later-event audit")
            loads.append(profile)
        if compare(*loads,guarded=True)!=case["paired"]:
            raise ValueError("Changed paired metrics")


def collect(folder,path):
    records=[]
    for i,settings in enumerate(keys()):
        panel=read(path_at(folder,i))
        validated(panel,settings)
        records.append(panel)
    save(path,dict(panels=records,sha256=digest(records)))


def load(path=ARCHIVE,raw=None):
    data=read(path)
    if data["sha256"]!=digest(data["panels"]):
        raise ValueError("Archive changed")
    result=[]
    previous=None
    for settings,record in zip(keys(),data["panels"],strict=True):
        panel=validated(record,settings)
        if raw is not None:
            if previous!=settings[:2]:
                fixed=Commitments(edition_rows(*raw,settings[0]),settings[1])
                previous=settings[:2]
            replay(panel,*raw,fixed)
            print("Independent",settings,flush=True)
        result.append(panel)
    return result


def arguments():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("action",choices=("run","collect","check","verify"))
    a.add_argument("--folder",type=Path)
    a.add_argument("--archive",type=Path,default=ARCHIVE)
    a.add_argument("--projection",default=os.environ.get("WFLA_AUSTIN_PRINT"))
    a.add_argument("--notes",default=os.environ.get("WFLA_AUSTIN_NOTES"))
    a.add_argument("--index",default=os.environ.get("WFLA_AUSTIN_HB"))
    args=a.parse_args()
    if args.action in ("run","collect") and not args.folder:
        a.error("Supply --folder for exclusive checkpoints")
    raw=None
    if args.action in ("run","verify"):
        if not all((args.projection,args.notes,args.index)):
            a.error("Supply --projection, --notes and --index for this replay")
        raw=read_local(args.projection,args.notes,args.index)
    if args.action=="run":
        run(args.folder,*raw)
        return
    if args.action=="collect":
        collect(args.folder,args.archive)
    panels=load(args.archive,raw)
    cases=[c for p in panels for c in p["cases"]]
    print(dict(panels=len(panels),pairs=len(cases),
               reaches=sum(c["protected"]["audit"]["simulated_threshold"] for c in cases),
               upper_matched=sum(c["first"]["audit"]["K"]==c["first"]["audit"]["coverage_upper"] for c in cases),
               load_bound=sum(c["protected"]["log"]["status"]=="BOUND_MATCHED" for c in cases),
               within_limits=sum(current(c[m]["log"],p["peak_mib"]) for p in panels for c in p["cases"] for m in MODES),
               authentic_full_campus_verified=None))


if __name__=="__main__":
    arguments()
