"""Close outstanding v6 room bounds without relabeling original classroom capacity."""
from __future__ import annotations

import argparse
from time import monotonic
from pathlib import Path
from collections import Counter

from ..campus.runner import read,save,environment,peak_mib
from ..campus.protocol import digest
from .band_trial import context,check_parent
from .color_repair import DESIGN,recover
from .reserve_refine import ARCHIVE as RANK,PREVIOUS,PRIOR,validate as ranked
from .reserve_check import independent,occupancy
from .observation import BASE

ARCHIVE=BASE/"color_results.json"


def identity():
    return dict(protocol=digest(DESIGN),source=digest({k:(BASE/k).read_text("utf8") for k in
           ("color_trial.py","color_repair.py","reserve_refine.py","reserve_check.py","verify_restore.py",
            "fixed_rooms.py","restore.py","reserve_plan.py")}))


def evidence():
    refined,archive,prior=read(RANK),read(PREVIOUS),read(PRIOR)
    data=ranked(refined,archive,prior)
    if (archive["hash"]!=DESIGN["v5"] or refined["hash"]!=DESIGN["v6"]
          or len(data["rows"])!=DESIGN["closures"]):
        raise ValueError("Prior results changed")
    trials={}
    for a,b in zip(data["rows"],archive["payload"]["rows"],strict=True):
        key=a["scenario_id"]
        for label,c in a["targets"].items():
            s=b["score"]
            old=s["targets"][label]
            minimum=c["lower"]
            extra=old["additional_rooms"]
            if extra!=minimum:
                if not extra==minimum+1 or label!="95":
                    raise ValueError("Not the registered one-room residual")
                trials[key]=dict(lower=minimum,prior_upper=extra,affected=s["affected"],
                    original=b["prior"],allow=old["proof"]["allowance"],required=old["minimum_required"],
                    prior_missing=s["preexisting_missing"],directly_restored=s["directly_restored"],
                    previous_assignment=old["assigned"]["assignment_hash"])
    if len(trials)!=9:
        raise ValueError("Do not drop failed cases")
    return prior,trials


def confirm(result,actual,rooms,original,task):
    if result is None:
        return None
    base,options=independent(actual,rooms,original)
    plan,sizes=result["plan"],result["required"]
    if (len(plan)!=len(actual) or len(options)!=task["affected"] or len(sizes)!=task["lower"]
        or any(type(c) is not int or not 0<c<=460 for c in sizes)
        or any(plan[i]!=r for i,r in enumerate(original) if i not in options)):
        raise ValueError("Wrong budget or changed undamaged period")
    additional={f"hypothetical-reserve-{i:03d}":v for i,v in enumerate(sizes,1)}
    used=Counter()
    for i,available in options.items():
        target=plan[i]
        if target in additional:
            used[target]=max(used[target],actual[i]["amount"])
        elif target is not None and target not in available:
            raise ValueError("Unexpected placement")
    if used!=additional:
        raise ValueError("Unneeded or misreported extra room")
    full=occupancy(actual,rooms+[dict(room_id=k,capacity=c) for k,c in additional.items()],plan)
    recovered=sum(plan[i] is not None for i in options)
    if (recovered<task["required"] or full["missing"]!=base["missing"]-recovered
        or full["missing"]!=task["prior_missing"]+len(options)-recovered):
        raise ValueError("Changed recovery numerator")
    return dict(**full,recovered=recovered,capacities=sizes,additional_rooms=len(sizes))


def validate(report):
    payload=report["payload"]
    _,trials=evidence()
    if digest(payload)!=report["hash"] or payload["identity"]!=identity() or len(payload["rows"])!=len(trials):
        raise ValueError("Different v7 comparison")
    for row in payload["rows"]:
        tag=row["arm"]["scenario_id"]
        task=trials.pop(tag)
        s=row["score"]
        if row["task"]!=task or not row["log"]:
            raise ValueError("Modified target or missing attempt")
        if s is not None and (len(s["capacities"])!=task["lower"] or s["additional_rooms"]!=task["lower"]
               or not task["required"]<=s["recovered"]<=task["affected"] or
               s["missing"]!=task["prior_missing"]+task["affected"]-s["recovered"]):
            raise ValueError("Wrong restored amount or cost")
    return payload


def process(action,source,baseline,folder,archive):
    prior,tasks=evidence()
    entries={r["arm"]["scenario_id"]:r for r in prior["payload"]["rows"]}
    start={}
    spec=identity()
    if action=="run" and not (folder/"registration.json").exists():
        save(folder/"registration.json",spec)
    if read(folder/"registration.json")!=spec:
        raise ValueError("Different work folder")
    rows=[]
    for graph,_,actual,arm,rooms in context(source,entries):
        tag=arm["scenario_id"]
        ref=arm["demand"],arm["identity"],arm["capacity"]
        if not arm["closed"]:
            start[ref]=check_parent(baseline,entries[tag])["plans"]["global"]
        if tag not in tasks:
            continue
        task=tasks[tag]
        initial=start[ref]
        key=digest([spec,task,arm,initial])
        if task["original"]!=digest(entries[tag]):
            raise ValueError("Changed original closure")
        path=folder/(tag+".json")
        fresh=action=="run" and not path.exists()
        if fresh:
            t=monotonic()
            plan,log=recover(graph,rooms,initial,task["allow"],task["lower"])
            elapsed=monotonic()-t
        else:
            old=read(path)
            row,plan=old["record"],old["plan"]
            if old["hash"]!=digest(row) or row["key"]!=key:
                raise ValueError("Changed input")
        t=monotonic()
        score=confirm(plan,actual,rooms,initial,task)
        check_s=monotonic()-t
        if fresh:
            row=dict(arm=arm,key=key,task=task,score=score,log=log,elapsed_s=elapsed,check_s=check_s,
                     peak_mib=peak_mib(),environment=environment())
            save(path,dict(record=row,plan=plan,hash=digest(row)))
        elif row["score"]!=score or row["task"]!=task:
            raise ValueError("Changed recovered placement")
        rows.append(row)
        print(tag,task["lower"],"recovered",score["recovered"] if score else "unresolved",
             round(row["elapsed_s"],2),flush=True)
    payload=dict(rows=rows,identity=spec)
    report=dict(payload=payload,hash=digest(payload))
    validate(report)
    if action=="collect":
        save(archive,report)
    elif action=="verify" and report!=read(archive):
        raise ValueError("Report mismatch")
    print(action,report["hash"],flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("run","collect","verify"))
    for arg in ("source","baseline","folder"):
        parser.add_argument("--"+arg,type=Path,required=True)
    parser.add_argument("--archive",type=Path,default=ARCHIVE)
    a=parser.parse_args()
    process(a.action,a.source,a.baseline,a.folder,a.archive)
