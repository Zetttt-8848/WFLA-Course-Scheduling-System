"""Checkpoint, verify and deliver one attempt per historical projection case."""
from __future__ import annotations

import argparse
from datetime import datetime
from math import isfinite
from pathlib import Path
from time import monotonic_ns

from . import second, resolve
from .audit import ensure, fingerprint
from .study import CSV_SHA, HERE, MEMORY, SCOPES, clock, environment, peak_mib, prepare, read, save, source

UNSCORED = dict(N=None,K=None,pass_95=None,hard_violations=None)
CORE = (*resolve.CODE, "release.py", "second.py", "projection.py", "protocol.json")


def registry(module):
    first = resolve.OBSERVED
    expect = dict(first=first,second=second.OBSERVED,scopes=list(SCOPES),
                  intervals=[[24,31],[15,21]])
    spec = module.SPEC
    ensure(spec["basis"]==expect and spec["evidence_type"]=="public_simulation" and
           all(spec[k] is None for k in UNSCORED), "Changed historical basis")
    code = {name:(HERE/name).read_text("utf8") for name in (*CORE,*module.FILES)}
    return dict(study=spec["id"],protocol=fingerprint(spec),sha256=CSV_SHA,basis=expect,
                code=fingerprint(code), cases=list(module.cases()), ns=module.SECONDS*10**9,
                max_mib=MEMORY, workers=1,seed=module.SEED, evidence_type="public_simulation",**UNSCORED)


def previous():
    data=second.load()
    ensure([list(second.limits(data,s)) for s in SCOPES]==[[24,31],[15,21]],
           "The recorded endpoints must agree with both checked projections")
    return data


def build(people,flags,scope,data):
    start=monotonic_ns()
    g,ref,stats=prepare(people,flags,scope)
    ensure(stats["counts"]==data["graphs"][scope],"Different scope or incidence")
    row,=[t for t in data["results"] if t["case"]=={"scope":scope,"slots":None}]
    ensure(row["in_time"] and not row["error"],"Missing accepted reference clique")
    basis=resolve.verification(g,ref,row["case"],row,None)
    stats.update(clique=row["result"]["certificate"]["digest"],total_ns=monotonic_ns()-start,
                 peak_mib=peak_mib())
    return g,ref,basis,stats


def status(row,case,module):
    ensure(row["case"]==case and all(row[k] is None for k in UNSCORED), "Misidentified or scored case")
    if row["error"] is not None:
        ensure(not row["in_time"] and "result" not in row and "receipt" not in row, "False credit")
        return
    result=row["result"]
    total=row["elapsed_ns"]
    peak=row["peak_mib"]
    child=result.get("worker_mib",0)
    ensure((type(total) is int and 0<total and type(peak) in (int,float) and isfinite(peak)
            and 0<row["parent_mib"]<=peak and peak==row["parent_mib"]+child and child>=0
            and row["receipt"]==fingerprint(result) and
            row["in_time"] is (total<=module.SECONDS*10**9 and peak<=MEMORY)),
            "Invalid receipt or budget")
    module.check(result,case)


def timed(module,g,ref,basis,case):
    record=dict(case=case,stamp=clock(),**UNSCORED)
    start=monotonic_ns()
    try:
        result=module.execute(g,ref,basis,case,start=start)
        module.check(result,case)
        receipt=fingerprint(result)
        # Deliver the aggregate payload in memory. Disk archival happens outside the clock.
        parent=peak_mib()
        high=parent+result.get("worker_mib",0)
        finished=monotonic_ns()-start
        ensure(isfinite(high) and parent>0,"Bad memory sample")
    except (ValueError,TypeError,ArithmeticError,RuntimeError,OSError,TimeoutError,
            IndexError,KeyError,MemoryError,AssertionError) as err:
        return dict(**record,elapsed_ns=monotonic_ns()-start,error=type(err).__name__,in_time=False)
    return dict(**record,result=result,error=None,receipt=receipt,elapsed_ns=finished,
                peak_mib=high,parent_mib=parent,in_time=finished<=module.SECONDS*10**9 and high<=MEMORY)


def validate(module,data):
    ensure(data["registration"]==registry(module), "Registration drift")
    original=previous()
    ensure(data["graphs"]==original["graphs"],"Changed class or enrollment totals")
    for j,s in enumerate(data["sessions"]):
        ensure(s["number"]==j and min(s["download_ns"],s["parsing_ns"])>=0 and s["host"]["ortools"],
               "Invalid acquisition")
    for row,case in zip(data["results"],module.cases(),strict=True):
        status(row,case,module)
        scope=case["scope"]
        tag=row["session"]
        mark=data["preparation"][f"{scope}/{tag}"]
        old,=[t for t in original["results"] if t["case"]=={"scope":scope,"slots":None}]
        ensure(type(tag) is int and 0<=tag<len(data["sessions"]) and mark["counts"]==data["graphs"][scope]
               and 0<mark["preparation_ns"]<=mark["total_ns"] and mark["peak_mib"]>0
               and old["result"]["certificate"]["digest"]==mark["clique"], "Changed preparation")
        if not row["error"]:
            ensure(datetime.fromisoformat(row["stamp"])>=datetime.fromisoformat(data["stamp"]),
                   "Measurement predates registration")
    return data


def collect(module,directory):
    root=read(directory/"registration.json")
    sessions=[read(path) for path in directory.glob("session-*.json")]
    root.update(results=[],graphs={},preparation={},sessions=sorted(sessions,key=lambda t:t["number"]))
    for i,case in enumerate(module.cases()):
        flag=read(directory/f"{i:03}.started")
        ensure(flag["case"]==case,"Changed trial sequence")
        scope=case["scope"]
        tag=flag["session"]
        graph=read(directory/f"{scope}-{tag}.json")
        ensure(root["graphs"].setdefault(scope,graph["counts"])==graph["counts"],"Lost incidence")
        root["preparation"][f"{scope}/{tag}"]=graph
        path=directory/f"{i:03}.json"
        record=read(path) if path.exists() else dict(case=case,**UNSCORED,error="interrupted",in_time=False)
        root["results"].append(dict(**record,session=tag))
    return validate(module,root)


def run(module,directory):
    directory.mkdir(parents=True,exist_ok=True)
    path=directory/"registration.json"
    if path.exists():
        ensure(read(path)["registration"]==registry(module),"Cannot mix two versions of a study")
    else:
        ensure(not any(directory.iterdir()),"Use a new directory")
        save(path,dict(registration=registry(module),host=environment(),stamp=clock()))
    base=previous()
    people,flags,periods=source()
    tag=len(list(directory.glob("session-*.json")))
    save(directory/f"session-{tag}.json",dict(number=tag,host=environment(),**periods))
    for scope in SCOPES:
        g,ref,basis,stats=build(people,flags,scope,base)
        save(directory/f"{scope}-{tag}.json",stats)
        for i,case in enumerate(module.cases()):
            if case["scope"]!=scope:
                continue
            flag=directory/f"{i:03}.started"
            dest=directory/f"{i:03}.json"
            if flag.exists():
                ensure(read(flag)["case"]==case,"Different interrupted attempt")
                if dest.exists():
                    status(read(dest),case,module)
                continue
            ensure(not dest.exists(),"Unregistered previous solution")
            save(flag,dict(case=case,session=tag,stamp=clock()))
            record=timed(module,g,ref,basis,case)
            save(dest,record)
            status(record,case,module)
            print(i,case,record["error"] or module.summary(record["result"]),record["in_time"],
                  round(record["elapsed_ns"]/1e9,3),flush=True)
        del g,ref,basis
    return collect(module,directory)


def replay(module,data):
    validate(module,data)
    base=previous()
    people,flags,_=source()
    for scope in SCOPES:
        g,ref,basis,stats=build(people,flags,scope,base)
        for row in data["results"]:
            case=row["case"]
            if case["scope"]!=scope or row["error"]:
                continue
            recomputed=module.execute(g,ref,basis,case,record=row["result"])
            module.check(recomputed,case)
            # Child high-water marks depend on the host. Compare all decisions and outcomes.
            a,b=(dict(x) for x in (recomputed,row["result"]))
            for item in (a,b):
                item.pop("worker_mib",None)
            ensure(fingerprint(a)==fingerprint(b),"Independent repeat differs")
            print(case,"reproduced",flush=True)
        del g,ref,basis


def main(module):
    cli=argparse.ArgumentParser(description=module.__doc__)
    cli.add_argument("mode",choices=("run","export","check","replay"))
    cli.add_argument("--out",type=Path)
    cli.add_argument("--archive",type=Path,default=module.ARCHIVE)
    args=cli.parse_args()
    if args.mode in ("run","export") and not args.out:
        cli.error("Please give a checkpoint path")
    if args.mode=="run":
        data=run(module,args.out)
    elif args.mode=="export":
        data=collect(module,args.out)
        save(args.archive,data)
    else:
        data=validate(module,read(args.archive))
        if args.mode=="replay":
            replay(module,data)
    print(module.SPEC["id"],fingerprint(data),sum(x["in_time"] for x in data["results"]),
          "on time of",len(data["results"]))
