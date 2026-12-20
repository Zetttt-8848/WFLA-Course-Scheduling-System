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
from . import personal
from ..campus.protocol import digest
from ..campus.runner import environment,peak_mib

DEST=HERE/VERSION


def registration(d,ref,protected=None):
    design=personal.DESIGN if protected else DESIGN
    check(OLD["id"]==design["comparison"] and d["scenario_id"] in design["arms"],"Unregistered setting")
    fields=dict(study=design["id"],design=digest(design),manifest=manifest(d),source_hash=digest(ref["witness"]))
    if protected:
        fields["protected_hash"]=digest(protected)
    return fields


def _prior(d,ref):
    from .intervene import released as redesign,decode
    prior=redesign(d["school_id"])[d["scenario_id"]]
    reg=prior["registration"]
    check(reg["manifest"]==manifest(d) and reg["reference_hash"]==digest(ref["witness"]),"Mismatched prior")
    result=prior["result"]
    p=decode(d,ref["witness"]["assignments"],result["certificate"])
    a=audit(d,p)
    check(a["valid"] and digest(a)==result["audit_hash"] and digest(p)==result["plan_hash"] and
          digest(compare(d,ref,p,a,result["log"],result["timing"]))==digest(result["summary"]),"Invalid prior plan")
    return p


def metrics(d,ref,p,a,equity,log,perf,protected=None):
    stats=compare(d,ref,p,a,log,perf)
    base=dict(witness=protected) if protected else ref
    stats["comfort"]=summary(d,base,p,a,log,equity,TARGET)
    if protected and a["valid"]:
        check(log["protected_hot"]==log["capacity"]["forced_protected_peak"],"Voluntary excess")
        bounds=log["personal"]
        personal.check_ceiling(d,protected["assignments"],log["capacity"],bounds,p)
        stats["comfort"].update(restricted_upper=bounds["protected_upper"],
                                reached_restricted_upper=a["K"]==bounds["protected_upper"],
                                constrained_slots=bounds["reserved"],prior_lost=0)
    if log["optimization_s"]>SPEC["limits"]["search_seconds"]:
        stats.update(status="search_budget_exceeded",within_time=False,threshold_met=False if a["valid"] else None)
    return stats


def run(key,arm,folder,guard=False):
    meta=environment()
    check(meta["commit"] and not meta["dirty"],"Start from clean code")
    ref=reference(key,arm)
    protected=_prior(adapt(ref["input"],arm),ref) if guard else None
    started=datetime.now(timezone.utc).isoformat()
    start=monotonic()
    d=adapt(ref["input"],arm)
    header=dict(environment=meta,registration=registration(d,ref,protected))
    write(folder/"manifest.json",header)
    before=(protected or ref["witness"])["assignments"]
    first=monotonic()
    cert,log=(personal.solve if guard else solve)(d,before)
    p,eq=replay_plan(d,before,cert)
    second=monotonic()
    a=audit(d,p)
    end=monotonic()
    perf=dict(prepare_s=first-start,solve_decode_s=second-first,audit_s=end-second,total_s=end-start,
              peak_mib=peak_mib())
    output=metrics(d,ref,p,a,eq,log,perf,protected)
    packet=dict(started_utc=started,log=log,timing=perf,plan_hash=digest(p),audit_hash=digest(a),
                certificate=cert,summary=output)
    write(folder/"result.json",packet)
    return output


def inspect(key,arm,item,guard=False):
    ref=reference(key,arm)
    d=adapt(ref["input"],arm)
    reg=item["manifest"]
    protected=_prior(d,ref) if guard else None
    meta=reg["environment"]
    check(meta["commit"] and meta["dirty"] is False and reg["registration"]==registration(d,ref,protected),
          "Registration has changed")
    result=item["result"]
    p,eq=replay_plan(d,(protected or ref["witness"])["assignments"],result["certificate"])
    a=audit(d,p)
    output=metrics(d,ref,p,a,eq,result["log"],result["timing"],protected)
    check(digest(p)==result["plan_hash"] and digest(a)==result["audit_hash"] and
          digest(output)==digest(result["summary"]),"Differences on replay")
    return output,d,ref,p,a


def released(key,guard=False):
    design=personal.DESIGN if guard else DESIGN
    archived=_load(HERE/design["id"]/(key+".json"))
    items=archived["arms"]
    check(archived["digest"]==digest(items) and set(items)==set(design["arms"]) and
          all(v["manifest"]["registration"]["study"]==design["id"] for v in items.values()),"Archive mismatch")
    return items


def process(key,op,out,guard=False):
    design=personal.DESIGN if guard else DESIGN
    all_arms={} if op!="verify" else released(key,guard)
    for arm in design["arms"]:
        if op!="verify":
            folder=out/key/arm
            if op=="run" and not (folder/"result.json").exists():
                yield run(key,arm,folder,guard)
                continue
            all_arms[arm]={k:_load(folder/(k+".json")) for k in ("manifest","result")}
        yield inspect(key,arm,all_arms[arm],guard)[0]
    if op=="release":
        write(HERE/design["id"]/(key+".json"),dict(arms=all_arms,digest=digest(all_arms)))


def progress_rows():
    yield from _progress(False)
    yield from _progress(True)


def _progress(guard):
    version=personal.DESIGN["id"] if guard else VERSION
    for key in schools():
        if not (HERE/version/(key+".json")).exists():
            continue
        for arm,item in released(key,guard).items():
            x=item["result"]["summary"]
            check(x["school_id"]==key and x["scenario_id"]==arm and x["pass_95"] is None and
                  x["evidence_type"]=="synthetic","Classification drift")
            yield dict(school_id=key,term=SPEC["term"],scenario_id="scale_"+arm,run_id=version,
                       evidence_type="synthetic",pass_95=None,blocker="counterfactual_synthetic_only",
                       artifact_path="university/scale/"+version+"/"+key+".json",
                       coverage=dict(comfort=x["comfort"],threshold_met=x["threshold_met"],
                                     solver=x["solver_status"],groups_below=x["groups_below"],
                                     lost=x["changes"].get("lost"),added_rooms=x["changes"]["added_rooms"]),
                       **{k:x[k] for k in ("N","K","hard_violations","runtime_s","student_load_p95",
                                          "instructor_load_p95","status")})


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation",choices=("run","release","verify"))
    cli.add_argument("--out",type=Path)
    cli.add_argument("--guard",action="store_true")
    cli.add_argument("--parts",type=int,default=1)
    cli.add_argument("--partition",type=int,default=0)
    args=cli.parse_args()
    if not 0<=args.partition<args.parts or (args.operation!="verify" and not args.out):
        cli.error("Use distinct partitions and an explicit output directory")
    for i,key in enumerate(schools()):
        if i%args.parts==args.partition:
            for r in process(key,args.operation,args.out,args.guard):
                print(key,r["scenario_id"],r["K"],r["N"],r["threshold_met"],r["solver_status"],
                      r["student_load_p95"],r["comfort"].get("hot"),round(r["runtime_s"],3),flush=True)
