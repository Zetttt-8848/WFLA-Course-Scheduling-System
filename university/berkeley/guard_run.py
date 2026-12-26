"""Reconstruct every equal-budget repair and compare strict individual protections."""
from __future__ import annotations

import argparse
from pathlib import Path
from time import monotonic

from ..campus.protocol import digest
from ..campus.runner import read,save,environment,peak_mib
from . import headroom_run as room, burden_run as prior
from .econ_grid import BASE
from .headroom_check import domain
from .guard_check import review

ARCHIVE=BASE/"guard_results.json"
CFG=read(BASE/"no_regress.json")
MODES=("two","nine")
FIELDS=("K","recovered","added","student_p95","instructor_p95","below","worst","worst_K","worst_N",
        "shifted_approvals","peak_worse","adjacent_worse","peak_better","adjacent_better")


def identity(approvals,comparison):
    data=comparison["payload"]
    if (comparison["hash"]!=CFG["prior"] or digest(data)!=comparison["hash"]
        or data["header"]["inputs"]!=prior.identity(approvals) or CFG["targets"]!=[95,100]
        or set(CFG["modes"])!=set(MODES) or not set(CFG["modes"]["two"])<set(CFG["modes"]["nine"])):
        raise ValueError("Wrong comparison or protected indicators")
    return dict(files=digest({f:(BASE/(f+".py")).read_text("utf8") for f in
                ("guard_model","guard_check","guard_run")}),registration=digest(CFG),fields=list(FIELDS))


def panels(approvals,comparison,full):
    for (case,source,_,plan,audit),old in zip(room.verify(approvals,full=full),
                                              comparison["payload"]["panels"],strict=True):
        rows={(r["ccn"],r["target"]):r for r,_,_ in prior.entries(case,source,plan,old,full=full)
              if r["policy"]=="same_budget"}
        if len(rows)!=2*len(plan["runs"]):
            raise ValueError("Missing parent")
        if full and set(audit.keys)!=set(CFG["modes"]["nine"]):
            raise ValueError("Changed metric definitions")
        yield case,plan,audit,rows


def changes(result):
    def compare(k):
        hist=result["paired"]["approval"][k]
        return [sum(n for d,n in hist if d<0),sum(n for d,n in hist if d>0),sum(n*d for d,n in hist)]
    return [[result[k] for k in FIELDS],result["before"],result["cost"],compare("peak"),compare("adjacent")]


def single(audit,ccn,original,network,mode):
    from .guard_model import optimize
    start=monotonic()
    keys=CFG["modes"][mode]
    final,log=optimize(audit,original,network,keys)
    amended=[[i,k] for i,k in sorted(final.items()) if original[i]!=k]
    solving=monotonic()-start
    result=review(audit,ccn,original,prior.patch(original,amended),network,keys)
    values=changes(result)
    checksum=digest(result)
    return [amended,values,checksum,log["status"],log["edges"],log["batches"],solving,monotonic()-start]


def compute(audit,plan):
    runs=[]
    setup=0.0
    for ccn,choices,*_ in plan["runs"]:
        t=monotonic()
        network=domain(audit,ccn)
        setup+=monotonic()-t
        results=[single(audit,ccn,dict(choices[str(target)]),network,mode)
                 for target in CFG["targets"] for mode in MODES]
        runs.append([ccn,results])
    return dict(tag=plan["tag"],parent=digest(plan),runs=runs,setup_s=setup,peak_mib=peak_mib())


def audit_event(original,network,base,items,context=None):
    minimum=base["harmed"]
    for mode,entry in zip(MODES,items,strict=True):
        amended,values,seal,status,edges,batches,solving,elapsed=entry
        fields,before,after,peak,adj=values
        totals=dict(zip(FIELDS,fields,strict=True))
        final=prior.patch(original,amended)
        if (len(after)!=8 or len(before)!=8 or before[0]!=base["before_harmed"] or
                not minimum<=after[0]<=before[0] or after>before or len(amended)!=after[-1] or
                any(totals[k]!=base[k] for k in ("K","recovered","added","below","worst","worst_K",
                                                  "worst_N","instructor_p95")) or
                len(original)!=totals["recovered"] or not 0<=solving<=elapsed<float("inf")
                or peak[1] or adj[1] or before[5]+peak[2]!=after[5] or before[6]+adj[2]!=after[6]
                or status!=("OPTIMAL" if original else "EMPTY") or not 0<=batches<=len(original)):
            raise ValueError("Protection, elapsed time or matching invariant failed")
        minimum=after[0]
        actual=None
        if context is not None:
            actual=review(context,base["ccn"],original,final,network,CFG["modes"][mode])
            if digest(actual)!=seal or digest(changes(actual))!=digest(values):
                raise ValueError("Replayed witness does not agree")
        data={k:base[k] for k in ("scenario_id","N","ccn","target","affected","attainable")}
        row=dict(**data,**totals,policy=mode,before_harmed=before[0],unprotected=base["harmed"],
             harmed=after[0],unprotected_peak_up=base["more_peak"],unprotected_adjacent_up=base["more_adjacent"],
             changed=len(amended),less_peak=peak[0],more_peak=peak[1],delta_peak=peak[2],
             less_adjacent=adj[0],more_adjacent=adj[1],delta_adjacent=adj[2],
             solver=status,edges=edges,batches=batches,solve_s=solving,elapsed_s=elapsed,
             timely=elapsed<=CFG["seconds_per_run"],outcome_hash=seal)
        yield row,final,actual


def entries(plan,rows,record,audit=None):
    if (plan["tag"]!=record["tag"] or digest(plan)!=record["parent"]
            or not 0<=record["setup_s"]<float("inf")):
        raise ValueError("Changed scenario or input")
    for (ccn,choices,*_), (key,items) in zip(plan["runs"],record["runs"],strict=True):
        if ccn!=key or len(items)!=4:
            raise ValueError("Changed order or missing runs")
        parts=domain(audit,ccn) if audit is not None else None
        for i,p in enumerate(CFG["targets"]):
            yield from audit_event(dict(choices[str(p)]),parts,rows[ccn,p],items[2*i:2*i+2],audit)


def replay(archive,*,full=False):
    approvals,comparison=read(room.ARCHIVE),read(prior.ARCHIVE)
    data=archive["payload"]
    if digest(data)!=archive["hash"] or data["header"]["inputs"]!=identity(approvals,comparison):
        raise ValueError("Incorrect inputs or recorded outcome")
    for (_,plan,audit,rows),result in zip(panels(approvals,comparison,full),data["panels"],strict=True):
        yield from entries(plan,rows,result,audit)


def run(action,folder,archive):
    if action=="verify":
        print("verified",sum(1 for _ in replay(read(archive),full=True)),flush=True)
        return
    approvals,comparison=read(room.ARCHIVE),read(prior.ARCHIVE)
    header=folder/"manifest.json"
    settings=identity(approvals,comparison)
    if action=="run" and not header.exists():
        save(header,dict(inputs=settings,environment=environment()))
    spec=read(header)
    if spec["inputs"]!=settings or (action=="run" and any(spec["environment"][k]!=environment()[k]
                                            for k in ("python","ortools","logical_cpus","machine"))):
        raise ValueError("Different inputs or environment")
    payload=dict(header=spec,panels=[])
    for case,plan,audit,rows in panels(approvals,comparison,True):
        path=folder/(case["scenario_id"]+".json")
        fresh=action=="run" and not path.exists()
        if fresh:
            result=compute(audit,plan)
            save(path,dict(hash=digest([spec,result]),result=result))
        saved=read(path)
        result=saved["result"]
        if digest([spec,result])!=saved["hash"]:
            raise ValueError("Changed checkpoint")
        scores=[r for r,_,_ in entries(plan,rows,result,None if fresh else audit)]
        print(case["scenario_id"],len(scores),sum(r["before_harmed"]>r["harmed"] for r in scores),flush=True)
        payload["panels"].append(result)
    if len(list(folder.glob("econ-*.json")))!=len(payload["panels"]):
        raise ValueError("Unexpected extra panels")
    if action=="collect":
        save(archive,dict(payload=payload,hash=digest(payload)))
    print(action,digest(payload),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("run","collect","verify"))
    parser.add_argument("--folder",type=Path,default=Path("output/research/econ-guard"))
    parser.add_argument("--archive",type=Path,default=ARCHIVE)
    args=parser.parse_args()
    run(args.action,args.folder,args.archive)
