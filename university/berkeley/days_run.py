"""All four prespecified class-day protections. Replay linked releases before comparison."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from time import monotonic
from math import isfinite

from ..campus.protocol import digest
from ..campus.runner import read, save, environment, peak_mib
from . import guard_run as parent
from .econ_grid import BASE
from .headroom_check import domain
from .days_policy import solve, examine, order

ARCHIVE=BASE/"days_results.json"
CFG=read(BASE/"days.json")
MODES=tuple(CFG["modes"])


def linked():
    a,b,c=map(read,(parent.room.ARCHIVE,parent.prior.ARCHIVE,parent.ARCHIVE))
    if (c["hash"]!=CFG["prior"] or digest(c["payload"])!=c["hash"] or
            c["payload"]["header"]["inputs"]!=parent.identity(a,b) or
            CFG["targets"]!=parent.CFG["targets"] or CFG["day_increase"]!={
                "protect_days":0,"eight":None,"eight_one_day":1,"eight_14_days":14} or
            set(MODES)!=set(CFG["day_increase"])):
        raise ValueError("Inconsistent linked runs or protocol")
    return a,b,c


def identity():
    return dict(files=digest({f:(BASE/(f+".py")).read_text("utf8")
                         for f in ("days_policy","days_run")}),registration=digest(CFG),prior=CFG["prior"])


def panels(sources,full):
    a,b,c=sources
    for (case,plan,context,rows),past in zip(parent.panels(a,b,full),c["payload"]["panels"],strict=True):
        scores={(r["ccn"],r["target"],r["policy"]):r
                for r,_,_ in parent.entries(plan,rows,past,context if full else None)}
        if len(scores)!=4*len(plan["runs"]):
            raise ValueError("Missing parent runs")
        yield case,plan,context,past,scores


def summary(result):
    hist=result["paired"]["approval"]["days"]
    days=[sum(n for v,n in hist if v<0),sum(n for v,n in hist if v>0),
          sum(v*n for v,n in hist),min((v for v,_ in hist),default=None),max((v for v,_ in hist),default=None)]
    return [*parent.changes(result),days]


def fit(audit,ccn,original,network,mode):
    start=monotonic()
    args=CFG["modes"][mode],CFG["day_increase"][mode]
    allocation,log=solve(audit,original,network,*args)
    changed=[[i,k] for i,k in sorted(allocation.items()) if original[i]!=k]
    solver_s=monotonic()-start
    verified=examine(audit,ccn,original,parent.prior.patch(original,changed),network,*args)
    return [changed,summary(verified),digest(verified),log,solver_s,monotonic()-start]


def compute(audit,plan):
    runs=[]
    overhead=0.0
    for ccn,choices,*_ in plan["runs"]:
        t=monotonic()
        network=domain(audit,ccn)
        overhead+=monotonic()-t
        trials=[fit(audit,ccn,dict(choices[str(p)]),network,m) for p in CFG["targets"] for m in MODES]
        runs.append([ccn,trials])
    return dict(tag=plan["tag"],parent=digest(plan),runs=runs,setup_s=overhead,peak_mib=peak_mib())


def check_one(original,network,audit,lower,upper,mode,trial):
    edits,values,checksum,log,solve_s,total_s=trial
    fields,before,cost,peak,adj,days=values
    fewer,more,delta,least,most=days
    final=parent.prior.patch(original,edits)
    score=dict(zip(parent.FIELDS,fields,strict=True))
    margin=CFG["day_increase"][mode]
    if (not 0<=solve_s<=total_s<float("inf") or cost>before or cost[-1]!=len(edits)
         or before[0]!=lower["before_harmed"] or len(original)!=score["recovered"]
         or peak[1] or adj[1] or before[5]+peak[2]!=cost[5] or before[6]+adj[2]!=cost[6]
         or log["status"]!=("OPTIMAL" if original else "EMPTY") or not 0<=log["batches"]<=len(original)
         or not 0<=fewer+more<=len(original) or bool(original)!=(least is not None and most is not None)
         or original and (least>most or margin is not None and most>margin)
         or any(score[k]!=lower[k] or score[k]!=upper[k] for k in
                ("added","recovered","K","instructor_p95","below","worst","worst_K","worst_N"))):
        raise ValueError("Changed work, registration, or day protection")
    result=None
    if audit is not None:
        result=examine(audit,lower["ccn"],original,final,network,CFG["modes"][mode],margin)
        if digest(result)!=checksum or digest(summary(result))!=digest(values):
            raise ValueError("Reconstructed cost or assignment differs")
    data={k:lower[k] for k in ("scenario_id","N","ccn","target","affected","attainable","unprotected","before_harmed")}
    row=dict(**data,**score,policy=mode,day_limit=margin,two_harmed=lower["harmed"],nine_harmed=upper["harmed"],
             harmed=cost[0],changed=len(edits),less_peak=peak[0],more_peak=peak[1],delta_peak=peak[2],
             less_adjacent=adj[0],more_adjacent=adj[1],delta_adjacent=adj[2],fewer_days=fewer,more_days=more,
             net_days=delta,minimum_change=least,maximum_change=most,
             batches=log["batches"],edges=log["edges"],solver=log["status"],solve_s=solve_s,elapsed_s=total_s,
             timely=total_s<=CFG["seconds_per_run"],outcome_hash=checksum)
    return row,final,result


def entries(plan,past,scores,record,audit=None):
    if (plan["tag"]!=record["tag"] or digest(plan)!=record["parent"] or
            not isfinite(record["setup_s"]) or record["setup_s"]<0):
        raise ValueError("Mismatched references")
    for (ccn,choices,*_),(previous,items),(key,trials) in zip(plan["runs"],past["runs"],record["runs"],strict=True):
        if ccn!=key or ccn!=previous or len(trials)!=len(MODES)*2:
            raise ValueError("Changed order or omitted incident")
        network=domain(audit,ccn) if audit is not None else None
        for i,p in enumerate(CFG["targets"]):
            original=dict(choices[str(p)])
            variants=trials[len(MODES)*i:len(MODES)*(i+1)]
            costs={m:v[1][2] for m,v in zip(MODES,variants,strict=True)}
            order(items[2*i][1][2],items[2*i+1][1][2],costs)
            for mode,trial in zip(MODES,variants,strict=True):
                yield check_one(original,network,audit,scores[ccn,p,"two"],scores[ccn,p,"nine"],mode,trial)


def replay(archive,*,full=False):
    data=archive["payload"]
    if digest(data)!=archive["hash"] or data["header"]["inputs"]!=identity():
        raise ValueError("Archive or inputs changed")
    for (_,plan,audit,past,scores),record in zip(panels(linked(),full),data["panels"],strict=True):
        yield from entries(plan,past,scores,record,audit if full else None)


def execute(action,folder,archive):
    if action=="verify":
        print("verified",sum(1 for _ in replay(read(archive),full=True)),flush=True)
        return
    path=folder/"manifest.json"
    if action=="run" and not path.exists():
        save(path,dict(inputs=identity(),environment=environment()))
    header=read(path)
    if (header["inputs"]!=identity() or action=="run" and any(header["environment"][k]!=environment()[k]
            for k in ("machine","python","ortools","logical_cpus"))):
        raise ValueError("Changed inputs or machine")
    data=dict(header=header,panels=[])
    for case,plan,audit,past,scores in panels(linked(),True):
        file=folder/(case["scenario_id"]+".json")
        fresh=action=="run" and not file.exists()
        if fresh:
            panel=compute(audit,plan)
            save(file,dict(hash=digest([header,panel]),panel=panel))
        item=read(file)
        panel=item["panel"]
        if item["hash"]!=digest([header,panel]):
            raise ValueError("Changed recovery panel")
        rows=list(entries(plan,past,scores,panel,None if fresh else audit))
        print(case["scenario_id"],len(rows),Counter(r["policy"] for r,_,_ in rows if r["harmed"]<r["before_harmed"]),
              panel["peak_mib"],flush=True)
        data["panels"].append(panel)
    if len(list(folder.glob("econ-*.json")))!=len(data["panels"]):
        raise ValueError("Unexpected experiment folder")
    if action=="collect":
        save(archive,dict(hash=digest(data),payload=data))
    print(action,digest(data),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("run","collect","verify"))
    parser.add_argument("--archive",type=Path,default=ARCHIVE)
    parser.add_argument("--folder",type=Path,default=Path("output/research/econ-days"))
    args=parser.parse_args()
    execute(args.action,args.folder,args.archive)
