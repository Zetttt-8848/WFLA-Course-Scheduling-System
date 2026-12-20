"""Registered experiments after observing failures of policy-grid-v1, never pooled."""
from __future__ import annotations
import argparse
from pathlib import Path

from ..campus.runner import execute,environment,read,save
from ..campus.protocol import digest,freeze,SPEC
from ..campus.metrics import measure
from ..campus.recovery import repair,changes,_limits
from ..campus.disrupt import impact
from ..campus.witness import replay,compact,line
from .archive import stored,BASE,require,SHOCK_FIELDS
from .profile import generate
from .registry import schools
from .run import incidents,event_for,save_once
from .cuts import Relaxation

DESIGN=read(Path(__file__).with_name("remeasure.json"))
TAG=DESIGN["id"]
RELEASE=Path(__file__).parent/"evidence"/TAG
CAPTURE=read(Path(__file__).with_name("capture.json"))
RETAINED=RELEASE.parent/CAPTURE["id"]
TRANSFER=read(Path(__file__).with_name("transfer.json"))
TRANSFERRED=RELEASE.parent/TRANSFER["id"]


def revision(key,retain,transfer):
    if transfer:
        require(retain and key in schools("transfer"),"Use frozen retention for transfer schools")
        return TRANSFER,"transfer"
    require(key in schools("development"),"No transfer data in development")
    return (CAPTURE if retain else DESIGN),"development"


def registered():
    for key in schools("transfer"):
        yield dict(school_id=key,term=SPEC["term"],scenario_id="registered_transfer",
            run_id=TRANSFER["id"],evidence_type="synthetic",coverage=dict(incidents=len(incidents()),design=digest(TRANSFER)),
            status="registered",blocker="synthetic_only",artifact_path="university/trials/transfer.json")
    for key in schools("development"):
        yield dict(school_id=key,term=SPEC["term"],scenario_id="registered_remediation",
            run_id=TAG,evidence_type="synthetic",coverage=dict(incidents=len(incidents()),design=digest(DESIGN)),
            status="registered",blocker="unsealed_development_only",artifact_path="university/trials/remeasure.json")


def increments(d):
    """New resource scenarios only. Original options and every person remain untouched."""
    proof=Relaxation(d).certificate()
    if proof["proof"]!="conflict_or_capacity":
        return
    key=proof["units"][0]
    bounds={x["section"]:x["upper"] for x in key["classes"]}
    if set(bounds)!={"Core-A","Core-B"} or key["K_limit"]!=proof["K_upper"]:
        return
    stats,rows=stored(d["school_id"])
    baseline=next(x for x in rows if x["coverage"]["method"]==BASE)
    if proof["K_upper"]!=baseline["K"]:
        return
    short=proof["target"]-proof["K_upper"]
    for seats in dict.fromkeys((0,short-1,short,proof["N"]-proof["K_upper"])):
        yield seats


def enlarged(d,additional):
    from copy import deepcopy
    result=deepcopy(d)
    s=next(r for r in result["sections"] if r["id"]=="Core-B")
    room=min(d["rooms"],key=lambda r:(-r["capacity"],r["id"]))
    new={**s["options"][0],"room":room["id"],"id":"alternate_hall",
         "capacity":s["options"][0]["capacity"]+additional}
    require(new["capacity"]<=room["capacity"],"Physical capacity cannot be invented")
    s["options"].append(new)
    result["scenario_id"]=f"alternate_hall_plus_{additional}"
    result["provenance"]["counterfactual"]=dict(added_seats=additional,option=new,
        assumption="additional authorization only; same existing hall, time and instructor")
    return result


def run(key,out,*,retain=False,transfer=False):
    design,split=revision(key,retain,transfer)
    d=generate(key)
    m=freeze(d,variant=split)
    v1,rows=stored(key)
    p,a=replay(d,m,v1["normal"][BASE])
    require(transfer or (a and a["valid"]),"No valid starting plan")
    env=environment()
    require(env["commit"] and env["dirty"] is False,"Use the frozen clean development checkout")
    folder=Path(out)/key
    folder.mkdir(exist_ok=True,parents=True)
    additions=[] if retain else list(increments(d))
    save_once(folder/"register.json",dict(school=key,environment=env,design=design,initial=digest(p),
                manifest_hash=digest(m),increments=additions,events=incidents()))
    if not a or not a["valid"]:
        for name in incidents():
            save_once(folder/(name+".json"),dict(scenario=name,skip="no_verified_incumbent"))
        return
    for extra in additions:
        case=enlarged(d,extra)
        path=folder/(case["scenario_id"]+".json")
        if not path.exists():
            save(path,compact(execute(case,mode="coverage")))
        result=read(path)
        replay(case,freeze(case),result)
        print(key,case["scenario_id"],result["summary"]["K"],flush=True)
    for name in incidents():
        event=event_for(d,p,name,m["seed"])
        before=v1["events"][name]
        require(digest(event)==before["incident_hash"],"Incident drift")
        path=folder/(name+".json")
        if path.exists():
            continue
        r=repair(d,p,event,strategies=["global"],service_first=True,retain=retain,variant=split)
        require(digest(r["impact"])==before["impact_hash"],"Victim list drift")
        new=r["methods"]["global"]
        stats=new["change"]
        save(path,dict(cert=compact(new),recovery_s=stats["recovery_s"],detection_s=r["detection_s"],
                      changes_hash=digest(stats),incident_hash=digest(event),impact_hash=digest(r["impact"])))
        print(key,name,new["summary"]["K"],stats["combined_threshold"],flush=True)


def collect(key,out):
    base=Path(out)/key
    meta=read(base/"register.json")
    return dict(meta=meta,events={s:read(base/(s+".json")) for s in incidents()},
                variants={str(n):read(base/f"alternate_hall_plus_{n}.json") for n in meta["increments"]})


def recheck(key,obj,*,retain=False,transfer=False):
    design,split=revision(key,retain,transfer)
    meta=obj["meta"]
    d=generate(key)
    m=freeze(d,variant=split)
    v1,rows=stored(key)
    p,a=replay(d,m,v1["normal"][BASE])
    require(meta["school"]==key and meta["initial"]==digest(p) and meta["design"]==design and
            meta["manifest_hash"]==digest(m) and meta["events"]==incidents() and
            meta["increments"]==([] if retain else list(increments(d))) and meta["environment"]["dirty"] is False,
            "Registration drift")
    require(set(obj["variants"])==set(map(str,meta["increments"])) and
            set(obj["events"])==set(incidents()),"Incomplete panel")
    source=f"university/trials/evidence/{design['id']}/{key}.json"
    if not a or not a["valid"]:
        require(transfer and all(obj["events"][s]==dict(scenario=s,skip="no_verified_incumbent")
                                 for s in incidents()),"Suppressed baseline or event")
        for name in incidents():
            yield dict(school_id=key,term=d["term"],scenario_id=name,
                       run_id=design["id"]+"-coordinated",evidence_type="synthetic",
                       status="not_run",pass_95=None,blocker="no_verified_incumbent",
                       coverage=dict(split=split),artifact_path=source)
        return
    old=measure(d,a)
    first=read(RELEASE/(key+".json"))["rows"] if retain and not transfer else None
    for extra in meta["increments"]:
        case=enlarged(d,extra)
        frozen=freeze(case)
        require(frozen["demand_hash"]==m["demand_hash"],"Changed resource-sensitivity cohort")
        w=obj["variants"][str(extra)]
        _,check=replay(case,frozen,w)
        cut=Relaxation(case).certificate()
        require(w["summary"]["K"] is None or w["summary"]["K"]<=cut["K_upper"],"Contradictory upper bound")
        result=line(case,w,TAG+"-coverage",source,loads=measure(case,check) if check else None,
                    extra=dict(added_seats=extra,K_upper=cut["K_upper"],proof=digest(cut),
                               counterfactual="additional_authorization"))
        if result["status"]=="observed_only":
            result["blocker"]="alternative_synthetic_resources_only"
        yield result
    for name in incidents():
        e=event_for(d,p,name,m["seed"])
        x=impact(d,p,e)
        live=x["changed"]
        w=obj["events"][name]
        previous=v1["events"][name]
        require(digest(e)==w["incident_hash"]==previous["incident_hash"] and
                digest({k:sorted(x[k]) for k in SHOCK_FIELDS})==w["impact_hash"]==previous["impact_hash"],
                "Reconstruction of fixed incident failed")
        cert=w["cert"]
        frozen=freeze(live,variant=split)
        plan,a2=replay(live,frozen,cert,affected=x["affected"])
        cap=round(100*_limits(e)["max_changed_share"])*len(p["open"])//100
        log=cert["log"]
        require(log.get("retain_incumbents",False) is retain,"Incumbent capture setting changed")
        require(log["change_ceiling"]==cap and log["mode"]=="coverage" and
                0<=w["detection_s"]<=w["recovery_s"] and
                w["recovery_s"]+1e-5>=w["detection_s"]+cert["audit_s"]+log["runtime_s"],"Budget error")
        current=dict(audit=a2,summary=cert["summary"],solver={**log,"plan":plan})
        delta=changes(x,e,current,old,_limits(e),w["recovery_s"])
        require(digest(delta)==w["changes_hash"],"Repair accounting drift")
        prev=next(r for r in rows if r["scenario_id"]==name and r["coverage"]["method"]=="global")
        fields={k:delta.get(k) for k in ("combined_threshold","victim_threshold","within_deadline",
            "within_change_limit","recovery_s","incumbent_N","incumbent_K","new_N","new_K",
            "previously_unaffected_students_changed","previously_unaffected_instructors_changed")}
        fields.update(previous_K=prev["K"],previous_met=prev["coverage"]["combined_threshold"],
            previous_edits=prev["coverage"]["changed_sections"],ceiling=cap,required=e["level"]!="extreme",
            groups_hash=digest(a2["groups"]) if a2 and a2["valid"] else None)
        if transfer:
            require(log["workers"]==frozen["limits"]["workers"] and
                    log["memory_mib"]==frozen["limits"]["memory_mib"] and
                    log["seconds"]<=frozen["limits"]["seconds"],"Modified transfer limits")
            fields.update(split="transfer",saved=sum(q.get("saved",0) for q in log["stages"]))
        elif retain:
            prev_retest=next(r for r in first if r["scenario_id"]==name)
            fields.update(first_retest_K=prev_retest["K"],first_retest_met=prev_retest["coverage"]["combined_threshold"],
                          saved=sum(q.get("saved",0) for q in log["stages"]))
        result=line(live,cert,design["id"]+"-coordinated",source,loads=measure(live,a2) if a2 and a2["valid"] else None,
                    changes=delta,extra=fields)
        if not delta["combined_threshold"] and result["status"]=="observed_only":
            result.update(status="recovery_failed",blocker="change_or_victim_or_time")
        yield result


def release(key,out,folder=RELEASE,*,retain=False,transfer=False):
    obj=collect(key,out)
    rows=list(recheck(key,obj,retain=retain,transfer=transfer))
    save_once(Path(folder)/(key+".json"),dict(case=obj,rows=rows,digest=digest([obj,rows])))
    print(key,len(rows),flush=True)


def progress_rows(folder=RELEASE):
    yield from registered()
    for path in (sorted(Path(folder).glob("*.edu.json"))+sorted(RETAINED.glob("*.edu.json"))
                 +sorted(TRANSFERRED.glob("*.edu.json"))):
        stored_case=read(path)
        rows=stored_case["rows"]
        require(digest([stored_case["case"],rows])==stored_case["digest"],"Tampered remediation")
        for row in rows:
            require(row["school_id"]==path.stem and row["pass_95"] is None,"Evidence gate")
            yield row


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("run","release","verify"))
    cli.add_argument("--out",type=Path)
    cli.add_argument("--partition",type=int,default=0)
    cli.add_argument("--parts",type=int,default=1)
    cli.add_argument("--school",action="append")
    cli.add_argument("--retain",action="store_true")
    cli.add_argument("--transfer",action="store_true")
    cfg=cli.parse_args()
    keys=schools("transfer" if cfg.transfer else "development")
    if cfg.transfer and not cfg.retain:
        cli.error("Transfer follow-up requires --retain")
    if (not 0<=cfg.partition<cfg.parts or set(cfg.school or ())-set(keys)
            or cfg.out is None and cfg.action!="verify"):
        cli.error("Check output directory, split and school")
    release_dir=TRANSFERRED if cfg.transfer else RETAINED if cfg.retain else RELEASE
    for i,key in enumerate(keys):
        if i%cfg.parts!=cfg.partition or cfg.school and key not in cfg.school:
            continue
        if cfg.action=="run":
            run(key,cfg.out,retain=cfg.retain,transfer=cfg.transfer)
        elif cfg.action=="release":
            release(key,cfg.out,release_dir,retain=cfg.retain,transfer=cfg.transfer)
        else:
            observed=read(release_dir/(key+".json"))
            require(observed["rows"]==list(recheck(key,observed["case"],retain=cfg.retain,
                                                   transfer=cfg.transfer)),"Results differ")
            print(key,len(observed["rows"]),flush=True)


if __name__=="__main__":
    main()
