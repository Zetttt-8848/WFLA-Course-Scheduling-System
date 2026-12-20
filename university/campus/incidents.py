"""Offline event generation, complete emergency exports and independent replay."""
from __future__ import annotations
import argparse
from pathlib import Path
from .disrupt import design,impact
from .recovery import _limits,changes,repair,rollback
from .runner import read,save,verify_run,signpost,execute,environment
from .metrics import measure
from .protocol import SPEC,freeze,digest
from .fixtures import hidden_group
from .witness import compact,replay,line
from .schema import Invalid

FOLDER=Path(__file__).resolve().parents[1]/"evidence"/"minority"


def _old_loads(doc,plan,context,event):
    if not context["changed"].get("history"):
        return measure(doc,context["before"])
    from .audit import audit
    from .horizon import remaining_term
    rest=remaining_term(doc,plan,event["cutoff"],context["before"])
    return measure(rest,audit(rest,{**plan,"input_hash":digest(rest)}))


def write_event(doc,plan,event,target,*,variant="development",mode="coverage"):
    directory=Path(target)
    directory.mkdir(parents=True,exist_ok=False)
    save(directory/"original.json",doc)
    save(directory/"incumbent.json",plan)
    save(directory/"incident.json",event)
    r=repair(doc,plan,event,variant=variant,mode=mode)
    save(directory/"projected.json",r["changed"])
    save(directory/"manifest.json",r["manifest"])
    save(directory/"rollback.json",r["rollback"])
    save(directory/"victims.json",r["impact"])
    save(directory/"diagnostics.json",r["raw_errors"])
    for key,b in r["methods"].items():
        output={k:v for k,v in b.items() if k not in ("manifest","audit","solver")}
        # Failed/hard-invalid candidates are never materialized as operating timetables.
        output["log"]={k:v for k,v in b["solver"].items() if k!="plan"}
        output["detection_s"]=r["detection_s"]
        if b["audit"] and b["audit"]["valid"]:
            save(directory/key/"timetable.json",b["solver"]["plan"])
            save(directory/key/"audit.json",b["audit"])
            save(directory/key/"workloads.json",measure(r["changed"],b["audit"],daily=True))
        else:
            output["invalid"]=b["audit"]
        save(directory/key/"run.json",output,pretty=True)
    return check_event(directory)


def check_event(folder):
    folder=Path(folder)
    doc=read(folder/"original.json")
    p=read(folder/"incumbent.json")
    event=read(folder/"incident.json")
    m=read(folder/"manifest.json")
    c=impact(doc,p,event)
    victims={k:sorted(c[k]) for k in ("affected","entrants","intact","staff","displaced","touched")}
    if (victims!=read(folder/"victims.json") or digest(c["changed"])!=digest(read(folder/"projected.json"))
            or digest(c["diagnostic"]["errors"])!=digest(read(folder/"diagnostics.json"))):
        raise Invalid("Different victims, event, or prior teaching history")
    baseline=_old_loads(doc,p,c,event)
    report=[]
    for k in SPEC["repairs"]:
        path=folder/k
        r=read(path/"run.json")
        delivered=(path/"timetable.json").exists()
        raw={**r["log"],"plan":read(path/"timetable.json") if delivered else None}
        audit,summary=signpost(c["changed"],m,raw,affected=c["affected"])
        if summary!=r["summary"]:
            raise Invalid("Inconsistent rescue result")
        if delivered:
            if (not audit["valid"] or digest(audit)!=digest(read(path/"audit.json"))
                    or digest(measure(c["changed"],audit,daily=True))!=digest(read(path/"workloads.json"))):
                raise Invalid("Invalid timetable, audit or workload certificate")
        delta=changes(c,event,dict(audit=audit,summary=summary,solver=raw),
                      baseline,_limits(event),r["change"]["recovery_s"])
        if digest(delta)!=digest(r["change"]):
            raise Invalid("Repair metrics changed")
        report.append(dict(strategy=k,N=summary["N"],K=summary["K"],status=summary["status"],
                           **{name:delta[name] for name in ("affected","recovered","newly_unserved",
                              "changed_sections","combined_threshold","recovery_s")}))
    return report


def produce_minority(path):
    d=hidden_group()
    b=execute(d,mode="published",variant="stress")
    p=b["solver"]["plan"]
    event=design(d,p,"lab_closure","light",seed=SPEC["seeds"]["stress"])
    event.update(rooms=["LAB"],basis="specific minority test, largest unaffected group 9900")
    r=repair(d,p,event,variant="stress")
    save(path,dict(baseline=compact(b),event=event,methods={
        k:dict(witness=compact(v),change=v["change"]) for k,v in r["methods"].items()},
        environment=environment()))


def review_minority(path):
    path=Path(path)
    stored=read(path)
    d=hidden_group()
    m=freeze(d,variant="stress")
    p,original=replay(d,m,stored["baseline"])
    original_load=measure(d,original)
    source="university/evidence/minority/"+path.name
    yield line(d,stored["baseline"],path.stem+"-normal",source,loads=original_load)
    e=stored["event"]
    c=impact(d,p,e)
    live=c["changed"]
    updated=freeze(live,variant="stress")
    if set(stored["methods"])!=set(SPEC["repairs"]) or len(c["affected"])!=100:
        raise Invalid("Incomplete diagnostic panel")
    for key,row in stored["methods"].items():
        w=row["witness"]
        plan,a=replay(live,updated,w,affected=c["affected"])
        current=dict(audit=a,summary=w["summary"],solver={**w["log"],"plan":plan})
        change=changes(c,e,current,original_load,_limits(e),row["change"]["recovery_s"])
        if digest(change)!=digest(row["change"]):
            raise Invalid("Disagreement in recovery accounting")
        lab=next((g for g in a["groups"] if g["axis"]=="major" and
                  g["labels"]==["Lab"]),None) if a else None
        entry=line(live,w,path.stem+"-"+key,source,loads=measure(live,a) if a else None,
                   changes=change,extra=dict(major=lab,combined_threshold=change["combined_threshold"],
                                             recovery_s=change["recovery_s"]))
        if not change["combined_threshold"]:
            entry.update(status="recovery_failed",blocker="unrecovered_or_disruption_limit")
        yield entry


def progress_rows():
    for path in sorted(FOLDER.glob("*.json")):
        yield from review_minority(path)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    commands=cli.add_subparsers(dest="op",required=True)
    check=commands.add_parser("verify")
    check.add_argument("folder",type=Path)
    restore=commands.add_parser("rollback")
    restore.add_argument("folder",type=Path)
    restore.add_argument("--restored-input",required=True,type=Path)
    restore.add_argument("--out",required=True,type=Path)
    sample=commands.add_parser("minority")
    sample.add_argument("--new",type=Path)
    start=commands.add_parser("inject")
    start.add_argument("folder",type=Path)
    start.add_argument("--event",choices=[*SPEC["events"],SPEC["extreme"]["id"]])
    start.add_argument("--severity",choices=SPEC["levels"],default="light")
    start.add_argument("--cutoff")
    start.add_argument("--actual",type=Path,help="Explicit authorized incident file instead of a generated shock")
    start.add_argument("--out",type=Path,required=True)
    args=cli.parse_args()
    if args.op=="minority":
        if args.new:
            produce_minority(args.new)
        for path in [args.new] if args.new else sorted(FOLDER.glob("*.json")):
            for row in review_minority(path):
                print(row["run_id"],row["K"],row["N"],row.get("recovered"),row["status"])
        return
    if args.op=="rollback":
        check_event(args.folder)
        plan=rollback(read(args.restored_input),read(args.folder/"incumbent.json"),
                      read(args.folder/"rollback.json"),restored=True)
        save(args.out,plan)
        return
    if args.op=="verify":
        rows=check_event(args.folder)
    else:
        verify_run(args.folder)
        d=read(args.folder/"instance.json")
        p=read(args.folder/"timetable.json")
        if bool(args.event)==bool(args.actual):
            cli.error("Specify exactly one incident source")
        event=read(args.actual) if args.actual else design(d,p,args.event,args.severity,cutoff=args.cutoff)
        rows=write_event(d,p,event,args.out)
    for row in rows:
        print(row)


if __name__=="__main__":
    main()
