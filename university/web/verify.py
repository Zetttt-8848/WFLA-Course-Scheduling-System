"""Rebuild individual allocations from an exported archive, without optimizing."""
from __future__ import annotations
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile,BadZipFile
import json
import argparse

from ..exchange import read_json
from ..campus.protocol import digest,freeze
from ..campus.audit import audit
from ..campus.metrics import measure
from ..campus.disrupt import impact
from ..campus.schema import Invalid


def check(ok,reason):
    if not ok:
        raise Invalid(reason)


def verify(data):
    with ZipFile(BytesIO(data)) as f:
        names=set(f.namelist())
        required={"input.json","plan.json","report.json","manifest.json"}
        emergency={"original.json","baseline.json","event.json","changes.json"}
        increments={"issued.json","additions.json","receipt.json"}
        check(len(names)==len(f.filelist) and names in (required,required|emergency,required|increments),
              "Unexpected files")
        check(sum(x.file_size for x in f.filelist)<=256*1024**2,"Oversized archive")
        docs={k[:-5]:read_json(f.read(k)) for k in sorted(names)}
    report=docs.pop("report")
    check(report["schema"]=="wfla-desk-1" and report["pass_95"] is None,"Only local results are supported")
    check(report["hashes"]=={k:digest(v) for k,v in docs.items()},"Changed data")
    d,m,plan=(docs[k] for k in ("input","manifest","plan"))
    check(m==freeze(d,variant=m["variant"]),"Denominator or input mismatch")
    incident="event" in docs
    additions="issued" in docs
    check(additions == (report["method"]=="fill"), "Missing or unexpected original enrollment")
    if incident:
        original=docs["original"]
        old=docs["baseline"]
        check(audit(original,old)["valid"],"Bad baseline")
        x=impact(original,old,docs["event"])
        check(digest(x["changed"])==digest(d),"Wrong incident")
        affected=x["affected"]
    else:
        check(not set(d).intersection({"history","incident","event_hash"}),"Missing pre-event inputs")
        affected=()
    review=audit(d,plan,m,affected)
    check(review["valid"] and not review["hard_violations"] and
          all(review[k]==report[k] for k in ("N","K","hard_violations")) and
          digest(review["groups"])==report["groups"],"Independent replay failed")
    if incident:
        from ..campus.recovery import changes,_limits
        if d.get("history"):
            from ..campus.horizon import remaining_term
            residual=remaining_term(original,old,docs["event"]["cutoff"],x["before"])
            loads=measure(residual,audit(residual,dict(old,input_hash=digest(residual))))
        else:
            loads=measure(original,x["before"])
        b=dict(audit=review,solver=dict(plan=plan),summary=dict(within_memory=report["within_memory"],
                threshold_met=report["arithmetic_budget_threshold"]))
        expected=changes(x,docs["event"],b,loads,_limits(docs["event"]),docs["changes"]["recovery_s"])
        check(digest(docs["changes"])==digest(expected),"Effects mismatch")
    filled = {}
    if additions:
        from .fill import checked
        delta = checked(d, plan, m, docs)
        receipt = docs["receipt"]
        check(report["log"]["status"] == receipt["status"] and
              report["log"]["runtime_s"] == receipt["elapsed_s"], "Addition run mismatch")
        filled = dict(first_service=delta["first_service"], new_complete=delta["new_complete"],
                      zero_before=delta["before"]["zero"], zero_after=delta["after"]["zero"],
                      newly_unserved=delta["newly_unserved"], previous_awards_preserved=True)
    return dict(valid=True,school_id=d["school_id"],term=d["term"],evidence_type=d["evidence_type"], **filled,
                N=review["N"],K=review["K"],hard_violations=review["hard_violations"],
                affected=len(affected) if incident else None,pass_95=None,
                scope="replay only, does not certify authority, completeness or recorded timing")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    args=cli.parse_args()
    try:
        print(json.dumps(verify(args.archive.read_bytes()),ensure_ascii=False,indent=2))
    except (ValueError,KeyError,BadZipFile,OSError,TypeError) as exc:
        cli.error(str(exc))
