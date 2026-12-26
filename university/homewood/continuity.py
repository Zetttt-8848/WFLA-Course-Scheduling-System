"""Replay all original room budgets, every closure and each recovery ledger."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
from time import monotonic

from ..campus.protocol import digest
from ..campus.runner import environment,read,save,peak_mib
from .check import check_mapping
from .fixed_rooms import construct
from .loss_bounds import DESIGN
from .observation import BASE,STUDY
from .pressure import periods,layers
from .restore import rebuild
from .review import amendments,panels
from .semester import ARCHIVE as PRIOR,CODE,validate
from .verify_restore import verify

ARCHIVE=BASE/"recovery.json"
SOURCES=(*CODE,"loss_bounds.py","restore.py","verify_restore.py","continuity.py")


def registration():
    return dict(study=digest(DESIGN),code=digest({k:(BASE/k).read_text("utf8") for k in SOURCES}))


def normalized(report):
    data=report["payload"]
    if digest(data)!=report["hash"] or data["registration"]["study"]!=digest(DESIGN):
        raise ValueError("Changed recovery study")
    prior=read(PRIOR)
    if prior["hash"]!=DESIGN["prior"]:
        raise ValueError("Different prior reference")
    references={r["data"]["arm"]["scenario_id"]:r["data"] for r in validate(prior)["results"]}
    known={}
    count=Counter()
    for row in data["rows"]:
        arm=row["arm"]
        name=arm["scenario_id"]
        previous=references.pop(name)
        score=row["score"]
        original=previous["checked"]["zero"]
        if (arm!=previous["arm"] or score["old"]["assignment_hash"]!=original["assignment_hash"]
                or score["old"]["missing_minutes"]!=original["missing_room_minutes"]
                or score["old"]["missing_keys"]!=original["keys_with_unplaced_meetings"]):
            raise ValueError("Unexpected v2 comparator")
        if score["old"]["missing"]!=previous["checked"]["zero"]["missed_periods"]:
            raise ValueError("Prior losses disagree")
        proof=score["proof"]
        denominator=DESIGN["denominator_precision"]
        if (proof["unit"]!=denominator or proof["lower"]!=max(0,
             (proof["weighted_sum"]-proof["overcount"]+denominator-1)//denominator)):
            raise ValueError("Arithmetic of the lower bound does not reconcile")
        policies=score["policies"]
        key=(arm["demand"],arm["capacity"],arm["identity"])
        if arm["closed"] is None:
            known[key]=policies["global"]
            count["normal"]+=1
            if set(policies)!={"global"}:
                raise ValueError("Invalid normal policy")
        else:
            count["closures"]+=1
            baseline=known[key]
            withdrawn=policies["withdrawn"]
            if (set(policies)!={"withdrawn","local","protected","global"}
                    or withdrawn["missing"]!=baseline["missing"]+withdrawn["affected"]
                    or policies["local"]["recovered"]>withdrawn["affected"]-score["local_cut"]["no_option"]
                    or policies["protected"]["unrelated_lost"]):
                raise ValueError("Invalid continuity totals")
            for k,item in policies.items():
                if (item["affected"]!=withdrawn["affected"] or not 0<=item["recovered"]<=item["affected"]
                    or item["missing"]!=withdrawn["missing"]-item["recovered"]-item["newly_placed"]+item["unrelated_lost"]
                    or k in ("withdrawn","local") and any(item[f] for f in ("unrelated_moved","unrelated_lost","newly_placed"))):
                    raise ValueError("Incident groups changed")
            if not (policies["global"]["missing"]<=policies["protected"]["missing"]
                    <=policies["local"]["missing"]<=withdrawn["missing"]):
                raise ValueError("Missing fallback")
        if policies["global"]["missing"]>score["old"]["missing"]:
            raise ValueError("Worse than compulsory comparator")
        for value in policies.values():
            if (value["requested"]!=previous["checked"]["zero"]["requested_periods"]
                or value["missing"]<proof["lower"] or value["exact_count"]!=(value["missing"]==proof["lower"])):
                raise ValueError("Unproved optimality claim or denominator change")
    if references or any(count[k]!=DESIGN[k] for k in ("normal","closures")) or len(data["rows"])!=DESIGN["cells"]:
        raise ValueError("Incorrect grid")
    return data


def process(action,source,baseline,folder,dst):
    head=registration()
    if action=="run":
        folder.mkdir(exist_ok=False,parents=True)
        save(folder/"registration.json",head)
    elif read(folder/"registration.json")!=head:
        raise ValueError("Use the original selection and validation code")
    started=monotonic()
    prior=read(PRIOR)
    if prior["hash"]!=DESIGN["prior"]:
        raise ValueError("Prior signed results changed")
    original=validate(prior)
    index={r["data"]["arm"]["scenario_id"]:r["data"] for r in original["results"]}
    views,review=amendments(source)
    if review!=original["review"]:
        raise ValueError("Different source projection")
    order=list(panels())
    env=environment()
    observations=[]
    for demand,rows in views.items():
        for identity in STUDY["scenarios"]:
            items=periods(rows,identity)
            groups,_=layers(items)
            actual=check_mapping(rows,items,groups,identity)
            graph=construct(items,groups)
            normal={}
            for arm,rooms in order:
                if (arm["demand"],arm["identity"])!=(demand,identity):
                    continue
                reference=normal[arm["capacity"]] if arm["closed"] else None
                name=arm["scenario_id"]
                old=read(baseline/(name+".json"))["assignments"]["zero"]
                if digest(old)!=index[name]["checked"]["zero"]["assignment_hash"]:
                    raise ValueError("Different original room plan")
                ticket=digest([head,arm,digest(old),digest(reference)])
                path=folder/(name+".json")
                fresh=action=="run" or (action=="resume" and not path.exists())
                if fresh:
                    start=datetime.now(timezone.utc).isoformat()
                    clock=monotonic()
                    solution,log=rebuild(graph,groups,actual,rooms,old,reference)
                    elapsed=monotonic()-clock
                else:
                    saved=read(path)
                    if ticket!=saved["ticket"]:
                        raise ValueError("Wrong incident or baseline")
                    solution,log=saved["solution"],saved["record"]["log"]
                clock=monotonic()
                stats=verify(actual,rooms,old,reference,solution,log)
                elapsed_check=monotonic()-clock
                if fresh:
                    record=dict(arm=arm,ticket=ticket,score=stats,dual_hash=digest(solution["dual"]),
                                log=log,started_utc=start,runtime_s=elapsed,check_s=elapsed_check,
                                peak_mib=peak_mib(),environment=env)
                    save(path,dict(ticket=ticket,solution=solution,record=record,hash=digest(record)))
                else:
                    record=saved["record"]
                    if (record["score"]!=stats or record["arm"]!=arm or record["ticket"]!=ticket
                         or saved["hash"]!=digest(record) or record["dual_hash"]!=digest(solution["dual"])):
                        raise ValueError("Saved room ledger differs from independent audit")
                if not arm["closed"]:
                    normal[arm["capacity"]]=solution["plans"]["global"]
                observations.append(record)
                if not arm["closed"] or len(observations)%8==0:
                    print(len(observations),name,stats["old"]["missing"],stats["proof"]["lower"],
                          {k:v["missing"] for k,v in stats["policies"].items()},round(record["runtime_s"],2),
                          flush=True)
    data=dict(registration=head,rows=observations)
    report=dict(payload=data,hash=digest(data))
    normalized(report)
    if action=="collect":
        save(dst,report)
    elif action=="verify" and read(dst)!=report:
        raise ValueError("Different archived witnesses")
    print(action,len(observations),report["hash"],round(monotonic()-started,2),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("run","resume","collect","verify"))
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--baseline",type=Path,required=True)
    parser.add_argument("--folder",type=Path,required=True)
    parser.add_argument("--archive",type=Path,default=ARCHIVE)
    args=parser.parse_args()
    process(args.action,args.source,args.baseline,args.folder,args.archive)
