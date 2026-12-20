"""Recompute every recorded allocation without solving, then index the observations.

Only our registered artificial policy experiment may be published here. An imported
timetable, raw student record or unregistered solver configuration is refused.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from ..campus.disrupt import impact
from ..campus.metrics import comparison,measure
from ..campus.protocol import digest,freeze,SPEC
from ..campus.recovery import changes,_limits,_targets
from ..campus.runner import read,save
from ..campus.schema import Invalid
from ..campus.witness import replay,line
from .profile import generate
from .registry import DESIGN,schools,variant
from .run import event_for,incidents,normal_methods,verify_registration

VERSION=DESIGN["id"]
SOURCE="e07fcd3f67ca38503774967c25c18d5ff46954d7"
ROOT=Path(__file__).resolve().parents[2]
DIRECTORY=ROOT/"university"/"trials"/"evidence"/VERSION
BASE="balanced-1-1"
SHOCK_FIELDS=("affected","entrants","intact","staff","displaced","touched")


def require(condition,explanation):
    if not condition:
        raise Invalid(explanation)


def collect(key,folder):
    """Read exactly the enrolled trials. Never scan additional files into the release."""
    require(key in schools(),"Unrecognized profile")
    folder=Path(folder)/key
    require(generate(key)==read(folder/"instance.json"),"Regenerated input differs")
    normal={label:read(folder/("normal-"+label+".json")) for label in DESIGN["roles"]}
    events={}
    for name in incidents():
        r=read(folder/(name+".json"))
        if "skip" not in r:
            require(r["incident_hash"]==digest(read(folder/"events"/(name+".json"))),"Incident changed")
        events[name]=r
    return dict(school_id=key,registration=read(folder/"registration.json"),normal=normal,events=events)


def _check_meta(payload,doc):
    key=payload["school_id"]
    reg=payload["registration"]
    require(key==doc["school_id"] and reg["variant"]==variant(key),"Wrong school or split")
    try:
        verify_registration(doc,reg)
    except ValueError as error:
        raise Invalid(str(error)) from error
    env=reg["environment"]
    require(env["commit"]==SOURCE and env["dirty"] is False,"Experiment requires the frozen checkout")
    require(reg["config"]=={} and reg["strategies"]==SPEC["repairs"] and
            reg["events"]==incidents(),"Changed experiment")
    require(set(payload["normal"])==set(DESIGN["roles"]) and
            set(payload["events"])==set(incidents()),"Missing or extraneous method or incident")


def _budget(r,m,mode,weights):
    x=r["log"]
    require(x["mode"]==mode and x.get("weights")==weights,"Method label and solver differ")
    require(0<=x["seconds"]<=m["limits"]["seconds"] and
            x["memory_mib"]==m["limits"]["memory_mib"] and x["workers"]==m["limits"]["workers"],
            "Unregistered solver budget")
    require(0<=x["runtime_s"] and (x["candidate_s"] is None or
            0<=x["candidate_s"]<=x["runtime_s"]+1e-6),"Inconsistent timestamps")


def _item(doc,w,label,a,loads,delta=None):
    key=doc["school_id"]
    path=f"university/trials/evidence/{VERSION}/{key}.json"
    info=dict(split=variant(key),method=label,required=doc["scenario_id"]!=SPEC["extreme"]["id"],
              groups_hash=digest(a["groups"]) if a and a.get("valid") else None)
    if delta:
        info.update({k:delta.get(k) for k in (
            "combined_threshold","recovery_s","within_deadline","within_change_limit","victim_threshold",
            "new_N","new_K","incumbent_K","incumbent_N","previously_unaffected_students_changed",
            "previously_unaffected_instructors_changed","restored_late")})
    row=line(doc,w,VERSION+"-"+label,path,loads=loads,changes=delta,extra=info)
    if delta and not delta["combined_threshold"] and row["status"]=="observed_only":
        row.update(status="recovery_failed",blocker="victims_or_collateral_or_change_or_time_limit")
    if row["status"]=="observed_only":
        row.update(blocker="synthetic_only")
    if not info["required"]:
        row.update(blocker="outside_guarantee_extreme")
    return row


def _locality(context,plan,strategy):
    if not plan or strategy!="local":
        return
    fixed,people=_targets(context,strategy)
    require(all(plan["open"].get(s)==op for s,op in fixed.items()),"Changed frozen section")
    require(all(plan["assignments"][u]==context["baseline"]["assignments"][u] for u in people),
            "Changed frozen student")


def observations(payload):
    """Yield each certificate, its verified school summary and full rederived evidence."""
    key=payload["school_id"]
    require(key in schools(),"Unknown school ID")
    doc=generate(key)
    _check_meta(payload,doc)
    m=payload["registration"]["frozen"]
    normal={}
    for label,mode,weights in normal_methods():
        w=payload["normal"][label]
        _budget(w,m,mode,list(weights))
        p,a=replay(doc,m,w)
        loads=measure(doc,a) if a and a["valid"] else None
        normal[label]=(p,a,loads)
        compared={}
        if loads:
            for ref in ("published","coverage"):
                if ref==label or ref not in normal or not normal[ref][2]:
                    continue
                _,other,old=normal[ref]
                compared[ref]=comparison(other,a,old,loads)
        yield _item(doc,w,label,a,loads),dict(document=doc,certificate=w,plan=p,audit=a,
                                               loads=loads,compared=compared)
    p0,original,old_loads=normal[BASE]
    for name in incidents():
        data=payload["events"][name]
        require(data["scenario"]==name,"Incorrect event label")
        if not p0 or not original["valid"]:
            require(data.get("skip")=="no_verified_incumbent","Missing reason for skipped replay")
            for strategy in SPEC["repairs"]:
                yield dict(school_id=key,term=doc["term"],scenario_id=name,run_id=VERSION+"-"+strategy,
                           evidence_type="synthetic",coverage=dict(split=variant(key),method=strategy),
                           status="skipped",blocker=data["skip"],
                           artifact_path=f"university/trials/evidence/{VERSION}/{key}.json"),{}
            continue
        e=event_for(doc,p0,name,m["seed"])
        require(data["incident_hash"]==digest(e),"Shock severity or affected resources changed")
        context=impact(doc,p0,e)
        live=context["changed"]
        require(live["scenario_id"]==name,"Projection changed scenario")
        require(digest({k:sorted(context[k]) for k in SHOCK_FIELDS})==data["impact_hash"],
                "Fixed victim list differs")
        updated=freeze(live,variant=m["variant"])
        require(updated["N"]==m["N"]+len(context["entrants"]),"Roster changed")
        require(set(data["methods"])==set(SPEC["repairs"]),"Incomplete incident panel")
        for strategy in SPEC["repairs"]:
            entry=data["methods"][strategy]
            w=entry["certificate"]
            _budget(w,updated,"none" if strategy=="none" else "coverage",None if strategy=="none" else [1,1])
            require(0<=data["detection_s"]<=entry["recovery_s"] and entry["recovery_s"]+1e-5>=
                    data["detection_s"]+w["audit_s"]+w["log"]["runtime_s"],"Incorrect recovery time")
            p,a=replay(live,updated,w,affected=context["affected"])
            _locality(context,p,strategy)
            state=dict(audit=a,summary=w["summary"],solver={**w["log"],"plan":p})
            delta=changes(context,e,state,old_loads,_limits(e),entry["recovery_s"])
            require(digest(delta)==entry["change_hash"],"Repair metrics changed")
            loads=measure(live,a) if a and a["valid"] else None
            yield _item(live,w,strategy,a,loads,delta),dict(document=live,certificate=w,plan=p,audit=a,
                      loads=loads,change=delta,event=e,context=context)


def validate_index(key,rows):
    keys=[("normal",s) for s in DESIGN["roles"]]+[(s,r) for s in incidents() for r in SPEC["repairs"]]
    require([(r["scenario_id"],r["coverage"]["method"]) for r in rows]==keys,"Inconsistent case count")
    require(all(r["school_id"]==key and r["evidence_type"]=="synthetic" and
                r.get("pass_95") is None for r in rows),"Evidence gate")
    return rows


def build(key,source,destination):
    path=Path(destination)/(key+".json")
    payload=collect(key,source) if source else read(path)["experiment"]
    require(payload["school_id"]==key,"Cross-school substitution")
    results=validate_index(key,[row for row,_ in observations(payload)])
    out=dict(experiment=payload,rows=results,checksum=digest([payload,results]))
    if path.exists():
        require(read(path)==out,"Index or experiment changed. Keep old version.")
    else:
        save(path,out)
    return key,len(results),sum(r.get("K") is not None for r in results),path.stat().st_size


def stored(key,directory=DIRECTORY):
    """Fast CI integrity path. Use the archive CLI for independent per-person replay."""
    obj=read(Path(directory)/(key+".json"))
    data,rows=obj["experiment"],obj["rows"]
    require(data["school_id"]==key and obj["checksum"]==digest([data,rows]),"Archive checksum failure")
    _check_meta(data,generate(key))
    return data,validate_index(key,rows)


def progress_rows(directory=DIRECTORY):
    for file in sorted(Path(directory).glob("*.edu.json")):
        yield from stored(file.stem,directory)[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-runs",type=Path)
    parser.add_argument("--directory",type=Path,default=DIRECTORY)
    parser.add_argument("--split",choices=("development","transfer"))
    parser.add_argument("--school",action="append")
    parser.add_argument("--workers",type=int,default=1)
    a=parser.parse_args()
    selected=schools(a.split)
    if a.school and set(a.school)-set(selected):
        parser.error("Unknown school or split")
    keys=a.school or selected
    if a.workers<1 or a.workers>6:
        parser.error("Use 1..6 workers")
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        jobs=[pool.submit(build,k,a.from_runs,a.directory) for k in keys]
        for job in jobs:
            print(*job.result(),flush=True)


if __name__=="__main__":
    main()
