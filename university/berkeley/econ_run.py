"""Reproducible fixed-class comparison. Archived routes replay without invoking the solver."""
from __future__ import annotations

import argparse
from collections import Counter
from itertools import groupby
from math import isfinite
from pathlib import Path
from time import monotonic

from ..campus.protocol import digest
from ..campus.runner import environment, read, save
from .econ_grid import BASE, DESIGN, cases, evidence
from .econ_check import inspect, compare

ARCHIVE = BASE / "econ_results.json"


def inputs():
    paths = [BASE/f"econ_{x}.py" for x in ("grid", "solver", "check", "run")]
    paths += [BASE.parent/"policies"/(x+".py") for x in ("__init__", "berkeley_staff", "berkeley_booking")]
    paths.append(BASE.parent/"census"/"faculty_detail"/"extension"/"berkeley_econ_current.py")
    from ..policies import load_profiles, berkeley_staff
    return dict(version=DESIGN["version"], protocol=digest(DESIGN), data=digest(evidence()),
                calendar=digest(load_profiles()[DESIGN["school_id"]]),
                credits=digest([r for r in berkeley_staff.credits() if r["pool"] == "econ"]),
                source=digest({p.relative_to(BASE.parent).as_posix():p.read_text("utf8") for p in paths}),
                grid=list(cases()))


def encode(plan):
    return [[key,len(list(items))] for key,items in groupby(plan)]


def decode(runs,n):
    plan = []
    for key,size in runs:
        if (type(key) is not str or type(size) is not int or not 0<size<=n-len(plan)
                or (plan and key==plan[-1])):
            raise ValueError("Invalid allocation run")
        plan.extend([key]*size)
    if len(plan) != n:
        raise ValueError("Truncated allocation")
    return plan


def objective(method, score, now, previous):
    if method == "coverage":
        return score["K"]
    if len(previous) != score["K"]:
        raise ValueError("Coverage lost or changed")
    if method == "balance":
        scale = max(g["N"] for g in score["groups"])**2 + 1
        return min(scale*g["K"]//g["N"] for g in score["groups"])*(score["N"]+1)+score["pairs_complete"]
    return ((1+sum(x["adjacent"] for x in previous.values()))*sum(x["peak"] for x in now.values())+
            sum(x["adjacent"] for x in now.values()))


def review(case, method, plan, previous, log):
    start = monotonic()
    score, current, _ = inspect(case,plan)
    delta = compare(previous,current,method=="protected") if previous is not None else None
    value = objective(method,score,current,previous)
    if (log["status"] not in ("OPTIMAL","FEASIBLE","UNKNOWN") or
            log["fallback"] is not (log["status"]=="UNKNOWN") or
            not all(type(log[x]) in (float,int) and isfinite(log[x]) and log[x]>=0
                    for x in ("engine_s","build_s","total_s"))):
        raise ValueError("Invalid solver metadata")
    if not log["fallback"]:
        if type(log["objective"]) is not int or value!=log["objective"] or not isfinite(log["bound"]):
            raise ValueError("Wrong objective")
        if ((method=="protected" and value<log["bound"]-1e-5) or
                (method!="protected" and value>log["bound"]+1e-5) or
                (log["status"]=="OPTIMAL" and abs(log["bound"]-value)>1e-5)):
            raise ValueError("Inconsistent reported bound")
    elif log["objective"] is not None or log["bound"] is not None:
        raise ValueError("Unknown result must be labelled as fallback")
    return dict(score=score,delta=delta),current,monotonic()-start


def run_case(case,registration):
    from .econ_solver import pack
    previous = current_plan = None
    rows = []
    for method in DESIGN["normal_policies"]:
        plan,log = pack(case,method,current_plan)
        metrics,previous,check = review(case,method,plan,previous,log)
        current_plan = plan
        rows.append(dict(method=method, plan=encode(plan), log=log, check_s=check, **metrics))
        score = metrics["score"]
        print(case["scenario_id"],method,log["status"],score["K"],score["N"],score["pairs_complete"],
              score["groups_below"],round(log["total_s"]+check,3),flush=True)
    return dict(scenario_id=case["scenario_id"],registration=digest(registration),runs=rows)


def replay_case(entry, case, registration):
    if (entry["registration"] != digest(registration) or entry["scenario_id"]!=case["scenario_id"] or
            [r["method"] for r in entry["runs"]] != DESIGN["normal_policies"]):
        raise ValueError("Scenario, model or method order changed")
    previous = None
    for r in entry["runs"]:
        plan = decode(r["plan"],case["N"])
        metrics,previous,_ = review(case,r["method"],plan,previous,r["log"])
        if (digest(metrics)!=digest({k:r[k] for k in metrics}) or
                type(r["check_s"]) not in (int,float) or not isfinite(r["check_s"]) or r["check_s"]<0):
            raise ValueError("Reconstruction failed")


def validate(archive, *, full=True):
    payload=archive["payload"]
    reg=payload["registration"]
    if (archive["hash"]!=digest(payload) or digest(reg["inputs"])!=digest(inputs()) or
            not reg["environment"]["python"] or not reg["environment"]["ortools"]):
        raise ValueError("Changed archive or inputs")
    for item,case in zip(payload["cases"],reg["inputs"]["grid"],strict=True):
        if full:
            replay_case(item,case,reg)
        elif (item["scenario_id"]!=case["scenario_id"] or item["registration"]!=digest(reg) or
              [r["method"] for r in item["runs"]]!=DESIGN["normal_policies"]):
            raise ValueError("Changed experiment grid")
    return payload


def run(root):
    root=Path(root)
    path=root/"registration.json"
    if not path.exists():
        save(path,dict(inputs=inputs(),environment=environment()))
    reg=read(path)
    if (digest(inputs())!=digest(reg["inputs"]) or
          any(environment()[k]!=reg["environment"][k] for k in ("python","machine","ortools","logical_cpus"))):
        raise ValueError("Cannot pool different environments")
    for case in reg["inputs"]["grid"]:
        file=root/(case["scenario_id"]+".json")
        if file.exists():
            replay_case(read(file),case,reg)
            continue
        save(file,run_case(case,reg))


def collect(root):
    root=Path(root)
    reg=read(root/"registration.json")
    records=[read(root/(c["scenario_id"]+".json")) for c in reg["inputs"]["grid"]]
    if len(list(root.glob("econ-*.json")))!=len(records):
        raise ValueError("Extra or missing comparison")
    payload=dict(registration=reg,cases=records)
    archive=dict(hash=digest(payload),payload=payload)
    validate(archive)
    return archive


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("run","collect","verify"))
    parser.add_argument("--root",type=Path)
    parser.add_argument("--archive",type=Path,default=ARCHIVE)
    args=parser.parse_args()
    if args.action!="verify" and not args.root:
        parser.error("Set --root to a new or matching working directory")
    if args.action=="run":
        run(args.root)
        return
    if args.action=="collect":
        archive=collect(args.root)
        save(args.archive,archive)
    else:
        archive=read(args.archive)
        validate(archive)
    print(archive["hash"],Counter(r["log"]["status"] for x in archive["payload"]["cases"] for r in x["runs"]))


if __name__=="__main__":
    main()
