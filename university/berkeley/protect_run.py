"""Post-v1 personal guard comparison, with ledger reconstruction from decoded registration IDs."""
from __future__ import annotations

from time import monotonic
from math import isfinite
import argparse
from pathlib import Path

from ..campus.protocol import digest
from ..campus.runner import read,save,environment,peak_mib
from .econ_grid import BASE
from .econ_run import ARCHIVE as PRIOR,encode,decode,inspect,compare
from .econ_follow import PROTECTION as CFG,grid

ARCHIVE=BASE/"protection_results.json"


def ticket():
    return dict(source=digest({p:(BASE/p).read_text("utf8") for p in (
           "econ_follow.py","protect_model.py","protect_run.py")}),design=digest(CFG),prior=CFG["prior"])


def baseline(case,run):
    old=decode(run["plan"],case["N"])
    score,current,_=inspect(case,old)
    if digest(score)!=digest(run["score"]):
        raise ValueError("Original student or teaching roster has changed")
    return old,score,current


def audit(case,guard,objective,start,solution,log):
    old,ref,previous=start
    score,current,_=inspect(case,solution)
    if (score["teaching"]!=ref["teaching"] or score["groups"]!=ref["groups"]
        or score["requested"]!=ref["requested"] or score["served_registrations"]!=ref["served_registrations"]):
        raise ValueError("Workload allocation changed who completed")
    paired=compare(previous,current,guarded=True)
    if any(paired["metrics"][k]["worse"] for k in CFG["guards"][guard]):
        raise ValueError("Guarded personal cost went up")
    names=list(dict.fromkeys([objective,"peak","adjacent","moves"]))
    actual={name:sum(v[name] for v in current.values()) for name in names[:-1]}
    actual["moves"]=sum(a!=b for a,b in zip(old,solution,strict=True))
    stages=log["stages"]
    if (not 1<=len(stages)<=len(names) or (len(stages)<len(names) and stages[-1]["status"]=="OPTIMAL") or
        not isfinite(log["total_s"]) or log["total_s"]<0):
        raise ValueError("Invalid stage list")
    for j,stage in enumerate(stages):
        value=actual[names[j]]
        if (names[j]!=stage["criterion"] or stage["status"] not in ("OPTIMAL","FEASIBLE","UNKNOWN") or
             j<len(stages)-1 and stage["status"]!="OPTIMAL"):
            raise ValueError("Invalid priority order")
        if stage["status"]!="UNKNOWN":
            if (not isfinite(stage["bound"]) or stage["bound"]>value+1e-6 or
                (stage.get("retained",False) and stage["objective"]<=value) or
                (not stage.get("retained",False) and value!=stage["objective"]) or
                (stage["status"]=="OPTIMAL" and abs(value-stage["bound"])>1e-6)):
                raise ValueError("Incorrect optimization value")
    paired_stats={key:dict(better=x["better"],worse=x["worse"],after=x["after"],delta=x["delta"])
                        for key,x in paired["metrics"].items()}
    return dict(N=score["N"],K=score["K"],teacher_p95=score["teaching"]["workload"]["peak"]["p95"],
            score_hash=digest(score),assignment_hash=digest(solution),matched_hash=digest(paired),
            moved=actual["moves"],hard_violations=score["hard_violations"],measures=paired_stats)


def execute(case,rows,head):
    from .protect_model import optimize
    original=baseline(case,rows["balance"])
    result=[]
    for guard,name in CFG["tests"]:
        plan,log=optimize(case,original[0],guard,name)
        a=monotonic()
        score=audit(case,guard,name,original,plan,log)
        result.append(dict(guards=guard,priority=name,score=score,log=log,plan=encode(plan),check_s=monotonic()-a))
        print(case["scenario_id"],guard,name,score["K"],score["moved"],
              [v["status"] for v in log["stages"]],score["measures"]["peak"]["better"],
              round(log["total_s"],3),flush=True)
    return dict(scenario_id=case["scenario_id"],ticket=digest(head),runs=result,peak_mib=peak_mib())


def replay(case,runs,record,head,full):
    if (case["scenario_id"]!=record["scenario_id"] or record["ticket"]!=digest(head) or
        [[v["guards"],v["priority"]] for v in record["runs"]]!=CFG["tests"]):
        raise ValueError("Changed cohort or outcome set")
    if full:
        orig=baseline(case,runs["balance"])
    for row in record["runs"]:
        score=row["score"]
        plan=decode(row["plan"],case["N"])
        if (digest(plan)!=score["assignment_hash"] or score["K"]!=runs["balance"]["score"]["K"] or
            score["N"]!=case["N"] or score["hard_violations"]!=0 or
            any(score["measures"][k]["worse"] for k in CFG["guards"][row["guards"]])):
            raise ValueError("Lost a covered person or broke a personal guard")
        if full and digest(score)!=digest(audit(case,row["guards"],row["priority"],orig,plan,row["log"])):
            raise ValueError("Different replay")


def validate(report,prior,full=False):
    payload=report["payload"]
    head=payload["header"]
    if digest(payload)!=report["hash"] or head["inputs"]!=ticket():
        raise ValueError("Different trial")
    for (case,rows),record in zip(grid(prior),payload["records"],strict=True):
        replay(case,rows,record,head,full)
    return payload


def trial(root,prior,solving):
    headfile=root/"header.json"
    if solving and not headfile.exists():
        save(headfile,dict(inputs=ticket(),environment=environment()))
    head=read(headfile)
    if head["inputs"]!=ticket() or solving and any(environment()[k]!=head["environment"][k] for k in
            ("ortools","python","machine","logical_cpus")):
        raise ValueError("Different trial code or environment")
    entries=[]
    for case,rows in grid(prior):
        path=root/(case["scenario_id"]+".json")
        if solving and not path.exists():
            save(path,execute(case,rows,head))
        else:
            replay(case,rows,read(path),head,True)
        entries.append(read(path))
    if len(list(root.glob("econ-*.json")))!=len(entries):
        raise ValueError("Unexpected case")
    payload=dict(header=head,records=entries)
    report=dict(payload=payload,hash=digest(payload))
    validate(report,prior)
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("run","collect","verify"))
    parser.add_argument("--root",type=Path)
    parser.add_argument("--archive",type=Path,default=ARCHIVE)
    args=parser.parse_args()
    parent=read(PRIOR)
    if args.action=="verify":
        report=read(args.archive)
        validate(report,parent,full=True)
    else:
        if not args.root:
            parser.error("--root required")
        report=trial(args.root,parent,args.action=="run")
        if args.action=="collect":
            save(args.archive,report)
    print(args.action,report["hash"],len(report["payload"]["records"]))
