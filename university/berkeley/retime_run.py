"""Replay all v1 protected cohorts at surviving lecture clocks. Preserve failures and witnesses."""
from __future__ import annotations

import argparse
from collections import Counter
from itertools import product
from math import isfinite
from pathlib import Path
from time import monotonic

from ..campus.protocol import digest
from ..campus.runner import environment, peak_mib, read, save
from .econ_grid import BASE
from .econ_run import ARCHIVE as PARENT, decode
from .econ_follow import grid
from .econ_check import inspect
from .retime_grid import CFG, design, fingerprint
from .retime_review import check, teachers
from .retime_certificate import certify

ARCHIVE = BASE / "retime_results.json"


def inputs(prior):
    paths = [BASE/f"retime_{v}.py" for v in ("grid","model","review","certificate","run")]
    paths += [BASE.parent/"policies"/"berkeley_room_audit.py",
              BASE.parent/"census"/"faculty_detail"/"extension"/"berkeley_econ_finals.py"]
    return dict(source=digest({p.name:p.read_text("utf8") for p in paths}), version=CFG["version"],
                prior=prior["hash"], design=fingerprint(), admitted=trials(),
                cases=[case["scenario_id"] for case, _ in grid(prior)])


def trials():
    return [k for k, v in design().items() if v["admitted"]]


def baselines(prior, full):
    for case, variants in grid(prior):
        entry = variants["protected"]
        plan = decode(entry["plan"], case["N"])
        if full and digest(inspect(case, plan)[0]) != digest(entry["score"]):
            raise ValueError("Protected baseline mismatch")
        yield case, plan


def encode(original, schedule):
    if schedule is None:
        return None
    return [[i, b] for i, (a, b) in enumerate(zip(original, schedule, strict=True)) if a != b]


def restore(original, changes):
    if changes is None:
        return None
    result = list(original)
    prev = -1
    if type(changes) is not list:
        raise ValueError("Malformed change list")
    for i, item in changes:
        if (type(i) is not int or not prev < i < len(result) or type(item) is not str or not item
                or item == original[i]):
            raise ValueError("Malformed or repeated edit")
        result[i] = item
        prev = i
    return result


def audit(case, trial, mode, original, plan, meta, supplied=None):
    status = meta["status"]
    has = status in {"OPTIMAL","FEASIBLE"}
    if (has != (plan is not None) or status not in {"OPTIMAL","FEASIBLE","UNKNOWN","INFEASIBLE","BLOCKED"}
            or any(type(meta[k]) not in (int,float) or not isfinite(meta[k]) or meta[k]<0
                   for k in (("total_s",) if status=="BLOCKED" else ("total_s","build_s","elapsed_s")))):
        raise ValueError("Invalid solver record")
    teacher = teachers(case["policy"],case["gap"],trial)
    reason = ("known_instructor_clock" if teacher is None else
              "teacher_load" if mode=="load_guard" and teacher["harmed"] else None)
    if reason:
        if status!="BLOCKED" or reason!=meta.get("reason"):
            raise ValueError("Teacher constraint")
        return dict(score=None, proof={"blocked":reason}, teacher=teacher)
    if (status=="BLOCKED" or (not has and (meta["objective"] is not None or meta["bound"] is not None))):
        raise ValueError("Invalid failure report")
    score = check(case,trial,mode,original,plan) if has else None
    if has:
        if (type(meta["objective"]) is not int or meta["objective"]!=score["objective"]
             or not isfinite(meta["bound"]) or meta["bound"]+1e-5<score["objective"]
             or (status=="OPTIMAL" and abs(score["objective"]-meta["bound"])>1e-5)):
            raise ValueError("Inconsistent optimization data")
        if trial=="posted__posted" and score["objective"]<0:
            raise ValueError("Dominated by verified incumbent")
    proof = certify(case,trial,mode,original,score,supplied)
    return dict(score=score, proof=proof, teacher=teacher if not has else None)


def evaluate(case, original, trial, mode, registration):
    from .retime_model import solve
    plan, meta = solve(case,trial,mode,original)
    begin = monotonic()
    changes = encode(original,plan)
    report = audit(case,trial,mode,original,restore(original,changes),meta)
    elapsed = monotonic()-begin
    result = dict(case=case["scenario_id"], trial=trial, mode=mode, registration=digest(registration),
                changes=changes, log=meta, check_and_proof_s=elapsed, process_peak_mib=peak_mib(), **report)
    s = result["score"]
    print(result["case"],trial,mode,meta["status"],
          (s["K"],s["added"],s["student"]["harmed"],s["changed_discussions"]) if s else "-",
          {k:v.get("gap",v.get("impossible")) for k,v in report["proof"].items() if isinstance(v,dict)},
          round(elapsed+meta["total_s"],3),flush=True)
    return result


def verify_record(row, case, original, trial, mode, reg, full):
    if ((row["case"],row["trial"],row["mode"],row["registration"]) !=
           (case["scenario_id"],trial,mode,digest(reg)) or
           not isfinite(row["check_and_proof_s"]) or row["check_and_proof_s"]<0):
        raise ValueError("Changed schedule comparison")
    plan = restore(original,row["changes"])
    if plan is not None and digest(plan)!=row["score"]["assignment_hash"]:
        raise ValueError("Changed assignment")
    if full:
        if row["proof"] is None:
            raise ValueError("Missing proof")
        check_result = audit(case,trial,mode,original,plan,row["log"],row["proof"])
        if digest(check_result)!=digest({k:row[k] for k in check_result}):
            raise ValueError("Changed score or bound")


def panels(prior,full):
    for case, original in baselines(prior, full):
        for trial, mode in product(trials(),CFG["policies"]):
            yield case,original,trial,mode


def replay(archive, full=True):
    data = archive["payload"]
    reg = data["registration"]
    prior = read(PARENT)
    if (digest(data)!=archive["hash"] or digest(reg["inputs"])!=digest(inputs(prior))
            or digest(data["screen"])!=digest(design()) or not reg["environment"]["ortools"]):
        raise ValueError("Clock archive or inputs changed")
    for row, args in zip(data["rows"],panels(prior,full),strict=True):
        verify_record(row,*args,reg,full)
        yield row


def execute(action, folder):
    prior = read(PARENT)
    path = folder / "registration.json"
    if action=="run" and not path.exists():
        save(path,dict(inputs=inputs(prior),environment=environment()))
    reg = read(path)
    if (digest(reg["inputs"])!=digest(inputs(prior)) or
            any(reg["environment"][k]!=environment()[k] for k in ("python","machine","ortools","logical_cpus"))):
        raise ValueError("Cannot pool releases or machines")
    records=[]
    for i,args in enumerate(panels(prior,True)):
        file=folder/f"attempt-{i:04d}.json"
        if file.exists() or action=="collect":
            row=read(file)
            verify_record(row,*args,reg,True)
        else:
            row=evaluate(*args,reg)
            save(file,row)
        records.append(row)
    if len(list(folder.glob("attempt-*.json")))!=len(records):
        raise ValueError("Missing or extra attempt")
    payload=dict(registration=reg,screen=design(),rows=records)
    return dict(hash=digest(payload),payload=payload)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("run","collect","verify"))
    parser.add_argument("--folder",type=Path)
    parser.add_argument("--archive",type=Path,default=ARCHIVE)
    args=parser.parse_args()
    if args.action=="verify":
        archive=read(args.archive)
        rows=list(replay(archive))
    else:
        if not args.folder:
            parser.error("Set --folder")
        archive=execute(args.action,args.folder)
        rows=archive["payload"]["rows"]
        if args.action=="collect":
            save(args.archive,archive)
    print(archive["hash"],len(rows),Counter(x["log"]["status"] for x in rows))
