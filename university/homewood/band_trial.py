"""One registered pass across all assignment baselines; private plans stay in a local directory."""
from __future__ import annotations

import argparse
from datetime import datetime,timezone
from pathlib import Path
from time import monotonic

from ..campus.protocol import digest
from ..campus.runner import read,save,environment,peak_mib
from .band_grid import DESIGN
from .band_search import optimize
from .band_verify import verify
from .observation import BASE,STUDY
from .continuity import ARCHIVE as PRIOR,registration as original,normalized,SOURCES
from .pressure import periods,layers
from .check import check_mapping
from .fixed_rooms import construct
from .review import amendments,panels

ARCHIVE=BASE/"block_results.json"
CODE=SOURCES+("band_search.py","blocks.py","safe_bounds.py","band_verify.py","band_trial.py")


def head(report):
    if (report["payload"]["registration"]!=DESIGN["reference_registration"] or
        original()!=DESIGN["reference_registration"]):
        raise ValueError("Use the registered v3 comparison")
    return dict(prior=report["hash"],protocol=digest(DESIGN),
                code=digest({k:(BASE/k).read_text("utf8") for k in CODE}))


def validate(report,prior):
    d=report["payload"]
    earlier=normalized(prior)
    h=d["registration"]
    if (digest(d)!=report["hash"] or h["protocol"]!=digest(DESIGN) or h["prior"]!=prior["hash"]
      or len(d["rows"])!=DESIGN["cells"] or earlier["registration"]!=DESIGN["reference_registration"]):
        raise ValueError("Missing or changed grid")
    for row,base in zip(d["rows"],earlier["rows"],strict=True):
        old=base["score"]
        initial=old["policies"]
        score=row["score"]
        new=score["policies"]
        closed=bool(row["arm"]["closed"])
        if (row["arm"]!=base["arm"] or row["parent"]!=digest(base)
            or score["unrestricted"]!=old["proof"] or
            set(new)!=({"protected","recovery","global"} if closed else {"global"})):
            raise ValueError("Invalid comparison")
        if new["global"]["missing"]>initial["global"]["missing"]:
            raise ValueError("Dropped earlier comparator")
        if closed:
            a=score["protected"]
            before=initial["withdrawn"]
            affected=before["affected"]
            if (new["protected"]["missing"]>initial["protected"]["missing"]
                or new["global"]["missing"]>new["protected"]["missing"]
                or new["recovery"]["recovered"]<initial["protected"]["recovered"]
                or new["recovery"]["recovered"]<new["protected"]["recovered"]
                or a["recovery_ceiling"]!=affected-a["lost_affected"]):
                raise ValueError("Different recovery order")
        for key,r in new.items():
            if (r["requested"]!=initial["global"]["requested"] or r["gap"]!=r["missing"]-r["lower"]
                or r["gap"]<0 or r["exact_global"]!=(r["missing"]==old["proof"]["lower"])):
                raise ValueError("Invalid claimed lower bound")
            if closed:
                if (r["affected"]!=affected or not 0<=r["recovered"]<=affected or
                    r["missing"]!=before["missing"]-r["recovered"]+r["unrelated_lost"]-r["newly_placed"]
                    or (key!="global" and r["unrelated_lost"])
                    or (not r["unrelated_lost"] and (r["recovered"]>a["recovery_ceiling"]
                        or r["missing"]<a["minimum_total"]))):
                    raise ValueError("Incident ledger changed")
    return d


def context(source,table):
    views,_=amendments(source)
    order=list(panels())
    for demand,rows in views.items():
        for identity in STUDY["scenarios"]:
            items=periods(rows,identity)
            groups,_=layers(items)
            actual=check_mapping(rows,items,groups,identity)
            graph=construct(items,groups)
            for arm,rooms in order:
                if (arm["demand"],arm["identity"])!=(demand,identity):
                    continue
                tag=arm["scenario_id"]
                if table[tag]["arm"]!=arm:
                    raise ValueError("Original space observations differ")
                yield graph,groups,actual,arm,rooms


def check_parent(baseline,parent):
    # Local v3 plan hash has to match the published v3 record in every arm.
    saved=read(baseline/(parent["arm"]["scenario_id"]+".json"))
    proof=saved["solution"]
    expected=parent["score"]["policies"]
    if (saved["record"]!=parent or saved["hash"]!=digest(parent) or
        digest(proof["dual"])!=parent["dual_hash"] or set(proof["plans"])!=set(expected)
        or any(digest(p)!=expected[k]["assignment_hash"] for k,p in proof["plans"].items())):
        raise ValueError("Different frozen assignment")
    return proof


def process(action,source,baseline,folder,dst):
    report=read(PRIOR)
    registration=head(report)
    previous=normalized(report)
    table={r["arm"]["scenario_id"]:r for r in previous["rows"]}
    if action=="run":
        folder.mkdir(exist_ok=False,parents=True)
        save(folder/"registration.json",registration)
    if read(folder/"registration.json")!=registration:
        raise ValueError("Different code or enrollment basis")
    originals={}
    results=[]
    begin=monotonic()
    host=environment()
    for graph,groups,actual,arm,rooms in context(source,table):
        tag=arm["scenario_id"]
        parent=table[tag]
        old=check_parent(baseline,parent)
        ref=arm["demand"],arm["identity"],arm["capacity"]
        prior=originals[ref] if arm["closed"] else None
        if prior is None:
            originals[ref]=old["plans"]["global"]
        key=digest([registration,arm,digest(prior),digest(parent)])
        path=folder/(tag+".json")
        new=action=="run" or (action=="resume" and not path.exists())
        if new:
            timestamp=datetime.now(timezone.utc).isoformat()
            start=monotonic()
            result,log=optimize(graph,groups,actual,rooms,prior,old)
            elapsed=monotonic()-start
        else:
            saved=read(path)
            if saved["key"]!=key:
                raise ValueError("Different baseline")
            result,log=saved["result"],saved["log"]
        check_at=monotonic()
        score=verify(actual,rooms,prior,old,result,log)
        checked=monotonic()-check_at
        if new:
            record=dict(arm=arm,parent=digest(parent),key=key,score=score,proof_hash=digest(result["proof"]),
                 log=log,started_utc=timestamp,runtime_s=elapsed,check_s=checked,peak_mib=peak_mib(),
                 environment=host)
            save(path,dict(key=key,result=result,record=record,log=log,hash=digest(record)))
        else:
            record=saved["record"]
            if (record["score"]!=score or record["key"]!=key or record["arm"]!=arm or
                record["log"]!=log or record["proof_hash"]!=digest(result["proof"]) or digest(record)!=saved["hash"]):
                raise ValueError("Changed witness")
        results.append(record)
        if not arm["closed"] or len(results)%8==0:
            print(len(results),tag,parent["score"]["policies"]["global"]["missing"],
              {k:r["missing"] for k,r in score["policies"].items()},
              score["unrestricted"]["lower"],round(record["runtime_s"],2),flush=True)
    data=dict(registration=registration,rows=results)
    archive=dict(payload=data,hash=digest(data))
    validate(archive,report)
    if action=="collect":
        save(dst,archive)
    elif action=="verify" and read(dst)!=archive:
        raise ValueError("Wrong report")
    print(action,len(results),archive["hash"],round(monotonic()-begin,2),flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("run","resume","collect","verify"))
    cli.add_argument("--folder",type=Path,required=True)
    cli.add_argument("--baseline",type=Path,required=True)
    cli.add_argument("--source",type=Path,required=True)
    cli.add_argument("--archive",type=Path,default=ARCHIVE)
    args=cli.parse_args()
    process(args.action,args.source,args.baseline,args.folder,args.archive)
