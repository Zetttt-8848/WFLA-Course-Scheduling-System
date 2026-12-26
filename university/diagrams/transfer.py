"""Trade complete verified packages while freezing all instruction and prior eligibility."""
from __future__ import annotations

import argparse
from fractions import Fraction
from pathlib import Path
import subprocess
import sys

from ..campus.exchange import verify as verify_exchange
from ..campus.protocol import digest,freeze
from ..campus.runner import environment,execute,read,save,signpost
from .design import HERE,SPEC,build,identity
from .equity import DEST as FIRST,inputs,comparison_row,validated
from .equity_ledger import EXCHANGE
from .run import compress,expand,metrics

DEST=HERE/"transfers.json"


def grid():
    base,templates,source=inputs()
    if (EXCHANGE["source"]!=base or EXCHANGE["attempts"]!=1
        or SPEC["seed"]!=EXCHANGE["seed"] or SPEC["limits"]!=EXCHANGE["limits"]):
        raise ValueError("Mismatched reference or budget")
    prior=read(FIRST)
    pairs={r["case"]:r for r in validated(prior)["rows"]}
    if set(pairs)!=set(source):
        raise ValueError("Missing earlier alternative")
    return templates,source,pairs


def registration():
    return dict(policy=digest(EXCHANGE),second=read(FIRST)["hash"],engine=environment()["code_sha256"],
                driver=digest({k:(HERE/k).read_text("utf8") for k in ("design.py","run.py","equity.py","transfer.py")}))


def work(folder,label):
    head=read(folder/"design.json")
    if head!=registration():
        raise ValueError("Use the same code when resuming")
    templates,base,prior=grid()
    source=base[label]
    i=next(i for i,c in enumerate(SPEC["cases"]) if c["id"]==label)
    case=SPEC["cases"][i]
    doc=build(case)
    if identity(case,doc)!=templates[i]:
        raise ValueError("Roster differs")
    m=freeze(doc,variant=SPEC["variant"])
    original=expand(source["packed"],m["member_ids"])
    bundle=execute(doc,variant=SPEC["variant"],manifest=m,mode="exchange",before=original,protect=False)
    log=bundle["solver"]
    solution=compress(log.pop("plan"),m["member_ids"])
    pair=comparison_row(doc,source,bundle["audit"])
    # Protection fixes all complete people. A second independent replay
    # verifies that the unchanged starting assignment is still valid.
    strict=verify_exchange(doc,original,original,protect=True)
    result=dict(case=label,registration=digest(head),raw=log,summary=bundle["summary"],packed=solution,
                comparison=pair,strict=strict,metrics=metrics(doc,bundle["audit"]),
                started_utc=bundle["started_utc"],environment=bundle["environment"],audit_s=bundle["audit_s"])
    save(folder/(label+".json"),result)
    print(label,log["status"],pair and pair["minimum"],pair and pair["below"],pair and pair["counts"],flush=True)


def validate(report,deep=False):
    data=report["payload"]
    templates,base,prior=grid()
    head=data["registration"]
    if (digest(data)!=report["hash"] or head["policy"]!=digest(EXCHANGE) or head["second"]!=read(FIRST)["hash"]
            or len(data["rows"])!=len(SPEC["cases"])):
        raise ValueError("Missing row or changed study")
    for c,t,row in zip(SPEC["cases"],templates,data["rows"],strict=True):
        k=c["id"]
        raw=row["raw"]
        s=row["summary"]
        p=row["comparison"]
        if (row["case"]!=k or row["registration"]!=digest(head) or raw["mode"]!="exchange" or raw["protect"]
            or any(raw[key]!=v for key,v in EXCHANGE["limits"].items()) or raw["seed"]!=EXCHANGE["seed"]
            or row["environment"]["code_sha256"]!=head["engine"] or s["N"]!=c["N"] or s["pass_95"] is not None
            or row["strict"]["changed"]):
            raise ValueError("Different enrollment or resource limits")
        if p is not None:
            trace=raw["exchange_audit"]
            if (trace["lost"]!=p["counts"]["lost"] or trace["gained"]!=p["counts"]["gained"]
                or trace["changed"]!=2*trace["lost"] or s["hard_violations"] or s["K"]!=c["limit"]
                or s["required_met"]!=base[k]["summary"]["required_met"] or p["below"]!=trace["below"]
                or Fraction(p["minimum"])<Fraction(p["prior_min"])
                or row["packed"]["open"]!=base[k]["packed"]["open"]):
                raise ValueError("Not a fixed-resource service exchange")
            if raw["complete_search"] and raw["stages"]:
                values=[x["value"] for x in raw["stages"]]
                if values!=[-int(Fraction(p["minimum"])*raw["ratio_scale"]),trace["below"],trace["lost"]]:
                    raise ValueError("Objective is inconsistent with the decoded plan")
            for role,r in p["paired"].items():
                if (r["all_before"]!=r["all_after"] or any(r["paired"][q]["worse"]
                        for q in ("peak","adjacent_high","longest_run","travel_minutes"))):
                    raise ValueError("An equivalent identical allocation distribution changed")
        elif s["K"] is not None or row["packed"] is not None:
            raise ValueError("Missing ledger for claimed score")
        if deep:
            doc=build(c)
            if identity(c,doc)!=t:
                raise ValueError("Different source timetable")
            m=freeze(doc,variant=SPEC["variant"])
            before=expand(base[k]["packed"],m["member_ids"])
            plan=expand(row["packed"],m["member_ids"])
            checked,summary=signpost(doc,m,dict(raw,plan=plan))
            if plan and verify_exchange(doc,before,plan,review=checked)!=raw["exchange_audit"]:
                raise ValueError("Raw package check failed")
            if (verify_exchange(doc,before,before,protect=True)!=row["strict"] or summary!=s
                or metrics(doc,checked)!=row["metrics"] or comparison_row(doc,base[k],checked)!=p):
                raise ValueError("Reconstructed transfer does not match evidence")
    return data


def process(action,folder,dst):
    if action=="verify":
        print(len(validate(read(dst),True)["rows"]),"verified")
        return
    head=registration()
    if action=="run":
        folder.mkdir(exist_ok=False,parents=True)
        save(folder/"design.json",head)
    if read(folder/"design.json")!=head:
        raise ValueError("Different run")
    rows=[]
    for c in SPEC["cases"]:
        path=folder/(c["id"]+".json")
        if action!="collect" and not path.exists():
            subprocess.run([sys.executable,"-m","university.diagrams.transfer","worker","--label",c["id"],
                            "--folder",str(folder)],check=True,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        record=read(path)
        if record["case"]!=c["id"] or record["registration"]!=digest(head):
            raise ValueError("Wrong checkpoint")
        rows.append(record)
    if action=="collect":
        data=dict(registration=head,rows=rows)
        report=dict(payload=data,hash=digest(data))
        validate(report,True)
        save(dst,report)
        print(len(rows),report["hash"])


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("run","resume","worker","collect","verify"))
    cli.add_argument("--folder",type=Path)
    cli.add_argument("--label")
    cli.add_argument("--archive",type=Path,default=DEST)
    args=cli.parse_args()
    if args.action!="verify" and not args.folder:
        cli.error("Choose a new local folder")
    if args.action=="worker":
        work(args.folder,args.label)
    else:
        process(args.action,args.folder,args.archive)
