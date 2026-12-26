"""Compare fully reproducible workload repairs on the same displaced people and seat bill."""
from __future__ import annotations

import argparse
from pathlib import Path
from time import monotonic

from ..campus.runner import read, save, environment, peak_mib
from ..campus.protocol import digest
from .econ_grid import BASE
from .cancel_audit import Replay
from .headroom_run import ARCHIVE as PARENT, verify
from .headroom_check import domain
from .burden_check import check

ARCHIVE=BASE/"burden_results.json"
CFG=read(BASE/"burden.json")
SUMMARY=("K","recovered","added","student_p95","instructor_p95","peak_worse",
         "adjacent_worse","shifted_approvals","below","worst","worst_K","worst_N")


def identity(parent):
    if parent["hash"]!=CFG["prior"] or CFG["targets"]!=[95,100] or CFG["policies"]!=["same_limits","same_budget"]:
        raise ValueError("Wrong comparison")
    files=["burden_check","burden_model","burden_run"]
    return dict(protocol=digest(CFG),fields=list(SUMMARY),
                code=digest({k:(BASE/(k+".py")).read_text("utf8") for k in files}))


def vector(score):
    paired=score["against_v2a"]
    return [score[k] for k in SUMMARY]+[score["starting_cost"],score["cost"],paired["peak"],paired["adjacent"]]


def patch(original, changes):
    final=original.copy()
    previous=-1
    for i,k in changes:
        if (type(i) is not int or not previous<i or i not in original or k==original[i] or type(k) is not str):
            raise ValueError("Invalid assignment changes")
        previous=i
        final[i]=k
    return final


def evaluate(audit, ccn, base, parts, mode):
    from .burden_model import optimize
    t=monotonic()
    new,log=optimize(audit,base,*parts,mode)
    changes=[[i,new[i]] for i in sorted(new) if new[i]!=base[i]]
    t1=monotonic()
    result=check(audit,ccn,base,patch(base,changes),parts,mode)
    seal=digest(result)
    values=vector(result)
    end=monotonic()
    return [changes,values,seal,log["status"],log["edges"],end-t1,end-t]


def panel(case, prior, parent):
    start=monotonic()
    audit=Replay(case,prior)
    out=dict(tag=case["scenario_id"],input=digest(parent),runs=[])
    setup=monotonic()-start
    for ccn,plan,*_ in parent["runs"]:
        t=monotonic()
        parts=domain(audit,ccn)
        setup+=monotonic()-t
        results=[evaluate(audit,ccn,dict(plan[str(p)]),parts,mode)
                 for p in CFG["targets"] for mode in CFG["policies"]]
        out["runs"].append([ccn,results])
    return dict(**out,setup_s=setup,peak_mib=peak_mib())


def entries(case,prior,parent,record,*,full=False):
    if (record["tag"]!=case["scenario_id"] or record["input"]!=digest(parent)
            or not 0<=record["setup_s"]<float("inf")):
        raise ValueError("Wrong input")
    audit=Replay(case,prior) if full else None
    for (ccn,plan,metrics,*_), (key,items) in zip(parent["runs"],record["runs"],strict=True):
        if key!=ccn or len(items)!=4:
            raise ValueError("Unexpected registration")
        parts=domain(audit,ccn) if full else None
        for j,p in enumerate(CFG["targets"]):
            base=dict(plan[str(p)])
            old=metrics[3+j]
            previous=None
            for mode,r in zip(CFG["policies"],items[2*j:2*j+2],strict=True):
                changes,values,seal,status,edges,check_s,elapsed=r
                final=patch(base,changes)
                start,cost,peak,adj=values[-4:]
                summary=dict(zip(SUMMARY,values[:-4],strict=True))
                if (summary["K"]!=old[0] or summary["recovered"]!=len(base) or len(base)!=old[1]
                    or summary["added"]!=len(base)-metrics[1] or len(changes)!=cost[-1]
                    or not 0<=check_s<=elapsed<float("inf") or (not base and status!="EMPTY")
                    or (base and status!="OPTIMAL") or len(start)!=6 or len(cost)!=6 or cost>start
                    or (mode=="same_limits" and summary["shifted_approvals"]!=0)
                    or (previous is not None and cost>previous)):
                    raise ValueError("Lost baseline service, billing or comfort")
                previous=cost
                actual=None
                if full:
                    actual=check(audit,ccn,base,final,parts,mode)
                    if seal!=digest(actual) or digest(values)!=digest(vector(actual)):
                        raise ValueError("Changed optimality or assignment")
                row=dict(scenario_id=case["scenario_id"],N=case["N"],ccn=ccn,target=p,policy=mode,
                    affected=metrics[0],attainable=old[2],**summary,before_harmed=start[0],harmed=cost[0],
                    before_peak=start[1],before_min=start[2],after_min=cost[2],before_adjacencies=start[3],
                    after_adjacencies=cost[3],before_other=start[4],after_other=cost[4],changed=cost[-1],
                    less_peak=peak[0],more_peak=peak[1],delta_peak=peak[2],less_adjacent=adj[0],
                    more_adjacent=adj[1],delta_adjacent=adj[2],elapsed_s=elapsed,check_s=check_s,
                    setup_s=record["setup_s"],edges=edges,solver=status,
                    timely=elapsed<=CFG["policy_wall_seconds"],outcome_hash=seal)
                yield row,final,actual


def replay(archive,*,full=False):
    parent=read(PARENT)
    data=archive["payload"]
    if digest(data)!=archive["hash"] or data["header"]["inputs"]!=identity(parent):
        raise ValueError("Changed parent, protocol or data")
    for (case,prior,_,panel0,_),result in zip(verify(parent,full=full),data["panels"],strict=True):
        yield from entries(case,prior,panel0,result,full=full)


def run(action,folder,archive):
    if action=="verify":
        print("verified",sum(1 for _ in replay(read(archive),full=True)))
        return
    head=folder/"manifest.json"
    parent=read(PARENT)
    if action=="run" and not head.exists():
        save(head,dict(inputs=identity(parent),environment=environment()))
    spec=read(head)
    if spec["inputs"]!=identity(parent) or (action=="run" and any(
            spec["environment"][k]!=environment()[k] for k in ("python","ortools","logical_cpus","machine"))):
        raise ValueError("Changed protocol or environment")
    payload=dict(header=spec,panels=[])
    for case, prior, _, orig, _ in verify(parent,full=(action=="run")):
        tag=case["scenario_id"]
        path=folder/(tag+".json")
        fresh=action=="run" and not path.exists()
        if fresh:
            p=panel(case,prior,orig)
            save(path,dict(hash=digest([spec,p]),panel=p))
        record=read(path)
        current=record["panel"]
        if digest([spec,current])!=record["hash"]:
            raise ValueError("Different saved panel")
        results=[r for r,_,_ in entries(case,prior,orig,current,full=not fresh)]
        print(tag,len(results),sum(r["harmed"]<r["before_harmed"] for r in results),flush=True)
        payload["panels"].append(current)
    if len(payload["panels"])!=len(list(folder.glob("econ-*.json"))):
        raise ValueError("Missing or duplicate panel")
    if action=="collect":
        save(archive,dict(payload=payload,hash=digest(payload)))
    print(action,digest(payload),flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("run","collect","verify"))
    cli.add_argument("--folder",type=Path,default=Path("output/research/econ-burden"))
    cli.add_argument("--archive",type=Path,default=ARCHIVE)
    args=cli.parse_args()
    run(args.action,args.folder,args.archive)
