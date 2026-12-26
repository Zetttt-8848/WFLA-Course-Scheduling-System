"""One deterministic pass per v2 contingency, with a solver-independent audit."""
from __future__ import annotations

import argparse
from math import isfinite
from pathlib import Path
from time import monotonic

from ..campus.protocol import digest
from ..campus.runner import read, save, environment, peak_mib
from .cancel_audit import Replay
from .cancel_bounds import source
from .cancel_run import FOLDER as PRIOR
from .econ_grid import BASE
from .headroom_check import certify

CFG = read(BASE/"headroom.json")
ARCHIVE = BASE/"headroom_results.json"
FIELDS = ("K", "recovered", "attainable", "minimum_added", "student_p95", "instructor_p95",
          "below", "worst", "worst_K", "worst_N", "peak_better", "peak_worse",
          "adjacent_better", "adjacent_worse")


def registration():
    files = ["headroom_"+x+".py" for x in ("run","check","model")]
    files += ["cancel_audit.py", "cancel_bounds.py"]
    if read(PRIOR/"checks.json")["seal"] != CFG["prior"] or CFG["targets"] != [95,100]:
        raise ValueError("Unregistered input change")
    return dict(files=digest({x:(BASE/x).read_text("utf8") for x in files}),
                protocol=digest(CFG), fields=list(FIELDS))


def columns(data):
    return [data["affected"], data["base"], data["expanded"],
            *[[data["scores"][str(p)][k] for k in FIELDS] for p in CFG["targets"]]]


def event(audit, model, ccn):
    from .headroom_model import choices, two_pass, restrict
    start = monotonic()
    links, free, expanded = choices(model, ccn, audit.case["policy"])
    plan = two_pass(links, free, expanded)
    for p in CFG["targets"]:
        plan[str(p)] = restrict(plan, free, (p*len(links)+99)//100)
    checked = monotonic()
    answer = certify(audit, ccn, plan, CFG["targets"])
    values, seal = columns(answer), digest(answer)
    end = monotonic()
    return [ccn, plan, values, seal, end-checked, end-start]


def compute(case, prior, grid):
    from .cancel_model import Indexed
    start = monotonic()
    audit = Replay(case, prior)
    model = Indexed(case, audit.plan)
    setup = monotonic()-start
    entries = [event(audit, model, ccn) for ccn, _ in grid["runs"]]
    return dict(tag=case["scenario_id"], prior=digest(grid), setup_s=setup,
                runs=entries, peak_mib=peak_mib())


def validate(case, prior, grid, payload, full):
    if (payload["tag"] != case["scenario_id"] or payload["prior"] != digest(grid)
            or not 0 <= payload["setup_s"] < float("inf")):
        raise ValueError("Wrong baseline or incident panel")
    audit = Replay(case,prior) if full else None
    for (ccn, plan, v, seal, check, elapsed), (key, methods) in zip(
            payload["runs"], grid["runs"], strict=True):
        a, lo, hi, t95, t100 = v
        affected, local, full_recovery = methods[0][1][1],methods[1][1][2],methods[-1][1][2]
        if (ccn != key or not 0 <= check <= elapsed or not isfinite(elapsed)
                or a != affected or not 0 <= lo <= local <= full_recovery <= a
                or not lo <= hi <= a or lo != len(plan["base"]) or hi != len(plan["expanded"])):
            raise ValueError("Wrong order, cost, eligible set or bound")
        for p, entry in zip(CFG["targets"],(t95,t100),strict=True):
            r = dict(zip(FIELDS,entry,strict=True))
            need = (p*a+99)//100
            n = min(max(need,lo),hi)
            if (len(plan[str(p)]) != n or r["recovered"] != n or r["K"] != prior["score"]["K"]-a+n
                    or r["attainable"] is not (hi >= need if a else None)
                    or r["minimum_added"] != (n-lo if a and hi >= need else None)):
                raise ValueError("Wrong cost or target")
        if full:
            actual = certify(audit, ccn, plan, CFG["targets"])
            if digest(actual) != seal or digest(columns(actual)) != digest(v):
                raise ValueError("Assignment, upper bound or cost failed")
    return audit


def verify(archive, *, full=True, verify_parent=False):
    result = archive["result"]
    if result["inputs"] != registration() or digest(result) != archive["hash"]:
        raise ValueError("Archive integrity or protocol mismatch")
    for (case, prior, grid), saved in zip(source(full=verify_parent), result["panels"], strict=True):
        audit = validate(case, prior, grid, saved, full)
        yield case, prior, grid, saved, audit


def trial(action, folder, archive):
    if action == "verify":
        panels = list(verify(read(archive),verify_parent=True))
        print("verified", len(panels), sum(len(p[3]["runs"]) for p in panels))
        return
    head = folder/"manifest.json"
    if action == "run" and not head.exists():
        save(head, dict(inputs=registration(), environment=environment()))
    result = read(head)
    if result["inputs"] != registration() or (action == "run" and any(
            result["environment"][k] != environment()[k] for k in ("python","ortools","machine","logical_cpus"))):
        raise ValueError("Changed code, prior results or environment")
    result["panels"] = []
    for case, prior, grid in source():
        path = folder/(case["scenario_id"]+".json")
        fresh = action == "run" and not path.exists()
        if fresh:
            data = compute(case, prior, grid)
            save(path,dict(hash=digest([result["inputs"],data]),data=data))
        saved = read(path)
        data = saved["data"]
        if saved["hash"] != digest([result["inputs"],data]):
            raise ValueError("Changed panel")
        validate(case, prior, grid, data, full=not fresh)
        result["panels"].append(data)
        vals = [r[2] for r in data["runs"] if r[2][0]]
        print(path.stem,len(vals),*(sum(100*r[i] >= 95*r[0] for r in vals) for i in (1,2)),flush=True)
    if action == "collect":
        if len(list(folder.glob("econ-*.json"))) != len(result["panels"]):
            raise ValueError("Unexpected extra incidents")
        save(archive,dict(hash=digest(result),result=result))
        print("sealed",digest(result),flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("run","collect","verify"))
    cli.add_argument("--folder", type=Path, default=Path("output/research/econ-room"))
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    args = cli.parse_args()
    trial(args.action, args.folder, args.archive)
