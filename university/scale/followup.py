"""Seal, run, release and independently replay the two delayed scheduling experiments."""
from __future__ import annotations
from datetime import datetime,timezone
from pathlib import Path
from time import monotonic
import argparse

from .intervene import reference,adapt,check,compare,DESIGN as OLD
from .model import HERE,SPEC,schools,manifest
from .runner import _load,write
from .balance import solve,replay_plan,DESIGN,VERSION,TARGET
from .audit import audit
from .paired import summary
from ..campus.protocol import digest
from ..campus.runner import environment,peak_mib

DEST=HERE/VERSION


def registration(d,ref):
    check(OLD["id"]==DESIGN["comparison"] and d["scenario_id"] in DESIGN["arms"],"Unregistered setting")
    return dict(study=VERSION,design=digest(DESIGN),manifest=manifest(d),source_hash=digest(ref["witness"]))


def metrics(d,ref,p,a,equity,log,perf):
    stats=compare(d,ref,p,a,log,perf)
    stats["comfort"]=summary(d,ref,p,a,log,equity,TARGET)
    if log["optimization_s"]>SPEC["limits"]["search_seconds"]:
        stats.update(status="search_budget_exceeded",within_time=False,threshold_met=False if a["valid"] else None)
    return stats


def run(key,arm,folder):
    meta=environment()
    check(meta["commit"] and not meta["dirty"],"Start from clean code")
    ref=reference(key,arm)
    started=datetime.now(timezone.utc).isoformat()
    start=monotonic()
    d=adapt(ref["input"],arm)
    header=dict(environment=meta,registration=registration(d,ref))
    write(folder/"manifest.json",header)
    before=ref["witness"]["assignments"]
    first=monotonic()
    cert,log=solve(d,before)
    p,eq=replay_plan(d,before,cert)
    second=monotonic()
    a=audit(d,p)
    end=monotonic()
    perf=dict(prepare_s=first-start,solve_decode_s=second-first,audit_s=end-second,total_s=end-start,
              peak_mib=peak_mib())
    output=metrics(d,ref,p,a,eq,log,perf)
    packet=dict(started_utc=started,log=log,timing=perf,plan_hash=digest(p),audit_hash=digest(a),
                certificate=cert,summary=output)
    write(folder/"result.json",packet)
    return output


def inspect(key,arm,item):
    ref=reference(key,arm)
    d=adapt(ref["input"],arm)
    reg=item["manifest"]
    meta=reg["environment"]
    check(meta["commit"] and meta["dirty"] is False and reg["registration"]==registration(d,ref),
          "Registration has changed")
    result=item["result"]
    p,eq=replay_plan(d,ref["witness"]["assignments"],result["certificate"])
    a=audit(d,p)
    output=metrics(d,ref,p,a,eq,result["log"],result["timing"])
    check(digest(p)==result["plan_hash"] and digest(a)==result["audit_hash"] and
          digest(output)==digest(result["summary"]),"Differences on replay")
    return output,d,ref,p,a


def released(key):
    archived=_load(DEST/(key+".json"))
    items=archived["arms"]
    check(archived["digest"]==digest(items) and set(items)==set(DESIGN["arms"]),"Archive mismatch")
    return items


def process(key,op,out):
    all_arms={} if op!="verify" else released(key)
    for arm in DESIGN["arms"]:
        if op!="verify":
            folder=out/key/arm
            if op=="run" and not (folder/"result.json").exists():
                yield run(key,arm,folder)
                continue
            all_arms[arm]={k:_load(folder/(k+".json")) for k in ("manifest","result")}
        yield inspect(key,arm,all_arms[arm])[0]
    if op=="release":
        write(DEST/(key+".json"),dict(arms=all_arms,digest=digest(all_arms)))


def progress_rows():
    for key in schools():
        if not (DEST/(key+".json")).exists():
            continue
        for arm,item in released(key).items():
            x=item["result"]["summary"]
            check(x["school_id"]==key and x["scenario_id"]==arm and x["pass_95"] is None and
                  x["evidence_type"]=="synthetic","Classification drift")
            yield dict(school_id=key,term=SPEC["term"],scenario_id="scale_"+arm,run_id=VERSION,
                       evidence_type="synthetic",pass_95=None,blocker="counterfactual_synthetic_only",
                       artifact_path="university/scale/"+VERSION+"/"+key+".json",
                       coverage=dict(comfort=x["comfort"],threshold_met=x["threshold_met"],
                                     solver=x["solver_status"],groups_below=x["groups_below"],
                                     lost=x["changes"].get("lost"),added_rooms=x["changes"]["added_rooms"]),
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
                print(key,r["scenario_id"],r["K"],r["N"],r["threshold_met"],r["solver_status"],
                      r["student_load_p95"],r["comfort"].get("hot"),round(r["runtime_s"],3),flush=True)
