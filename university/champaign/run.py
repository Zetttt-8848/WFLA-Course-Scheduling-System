"""Reproducible campus room-shock trials. This model has no student success rate."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import math
from pathlib import Path
import subprocess
from time import monotonic

from ..campus.protocol import digest
from ..campus.runner import environment, peak_mib, read, save
from .calendar import HERE, RULE, SCHOOL, TERM, Calendar
from .audit import Independent, require
from .move import events, MODES, TIME, TOTAL, MEMORY, SEED, schedule, fitting

RELEASE = HERE / "results.json"
FILES = ("__init__.py","calendar.py","audit.py","move.py","run.py","protocol.json",
         "../policies/__init__.py","../policies/offerings.py")
LABEL = "public_simulation"


def code_hash():
    return digest({f:(HERE/f).read_text("utf8") for f in FILES})


def seal(data):
    return dict(record=data, sha256=digest(data))


def load(path):
    packet = read(path)
    require(set(packet)=={"record","sha256"} and digest(packet["record"])==packet["sha256"],
            "Invalid or damaged checkpoint")
    return packet["record"]


def prepare():
    started = monotonic()
    c = Calendar()
    check = Independent()
    check.check_calendar(c.inventory)
    possibilities = fitting(c)
    require(check.reasons==c.reasons and check.block=={k:b.claimants for k,b in c.bundles.items()},
            "Clock rules or grouping disagree")
    require(check.opportunities=={k:set(v) for k,v in possibilities.items()},
            "Substitution opportunities disagree")
    closures = check.closures()
    require(list(closures)==[e.name for e in events(c)],"Event coverage")
    require(all(closures[e.name]==set(e.closed) for e in events(c)), "Closure membership")
    registration = dict(id=RULE["id"],school_id=SCHOOL,term=TERM,evidence=LABEL,
                        rules=digest(RULE),code=code_hash(),inputs=check.input_hash,
                        limits=dict(search=TIME,total=TOTAL,memory_mib=MEMORY,workers=1,seed=SEED),
                        calendar=digest(c.inventory),closures=digest(list(closures)),modes=list(MODES))
    return c, check, possibilities, registration, monotonic()-started


def within(plan):
    seconds, end, memory = (plan[k] for k in ("search_seconds","total_seconds","peak_mib"))
    for t in (seconds,end,memory):
        require(type(t) in (int,float) and math.isfinite(t) and t >= 0,"Bad resource record")
    require(seconds<=end and memory>0,"Impossible clock or memory")
    return seconds<=TIME and end<=TOTAL and memory<=MEMORY


def evaluate(event, mode, cal, audit, possibilities):
    started = monotonic()
    plan = schedule(cal,possibilities,event,mode)
    plan["audit"] = audit.review(event.name,mode,plan)
    plan["peak_mib"] = peak_mib()
    plan["total_seconds"] = round(monotonic()-started,6)
    plan["within_limits"] = within(plan)
    return plan


def replay(event, data, audit):
    require(data["scenario"]==event.name and data["closed"]==list(event.closed),"Closure mismatch")
    require(len(data["plans"])==len(MODES),"Missing comparison")
    for mode, plan in zip(MODES,data["plans"],strict=True):
        require(plan["status"] in {"DIRECT","BUDGET","INCUMBENT","OPTIMAL"},"Unknown solver status")
        require(within(plan) is plan["within_limits"],"Edited resource indicator")
        summary = audit.review(event.name,mode,plan)
        require(digest(summary)==digest(plan["audit"]),"Changed recovery quantities")
        require(0<=summary["score"][0]<=summary["upper_ug_min"]<=summary["affected_ug_min"],
                "Primary bound inconsistency")
        require(0<=summary["score"][1]<=summary["upper_min"]<=summary["affected_min"],
                "Physical upper bound inconsistency")
        if plan["status"]=="DIRECT":
            require(summary["score"][:2]==[summary["upper_ug_min"],summary["upper_min"]],
                    "Missing unconstrained optimum")


def aggregate(archive):
    """Event sums are exposure across repeated shocks and never unique supply."""
    table = {}
    for unit in archive["trials"]:
        for p in unit["plans"]:
            a = p["audit"]
            b = table.setdefault(unit["scenario"].split("/")[0]+"/"+p["mode"], Counter())
            b["cases"] += 1
            for k in ("affected_min","affected_ug_min","upper_min","upper_ug_min","moved",
                      "individually_possible","pending","affected_blocks"):
                b[k] += a[k]
            b["ug_min"] += a["score"][0]
            b["recovered_min"] += a["score"][1]
            b["different_building"] += a["score"][2]
            b["excess"] += a["score"][3]
            b["nonempty"] += int(a["affected_min"]>0)
            b["all_known_restored"] += int(a["affected_min"]>0 and a["score"][1]==a["affected_min"])
            b["upper_met"] += int(a["score"][0]==a["upper_ug_min"] and a["score"][1]==a["upper_min"])
            b["within_limits"] += int(p["within_limits"])
            b["solver_"+p["status"]] += 1
            for reason,n in a["missing"].items():
                b["missing_"+reason] += n
    return {k:dict(v) for k,v in sorted(table.items())}


def run(folder, path):
    folder = Path(folder)
    folder.mkdir(exist_ok=True,parents=True)
    cal, audit, available, registration, elapsed = prepare()
    frozen = folder/"frozen.json"
    if not frozen.exists():
        changes = subprocess.check_output(
            ["git","status","--porcelain","--","university/champaign",
             "university/policies/__init__.py","university/policies/offerings.py"],
            cwd=HERE.parents[1],text=True)
        save(frozen,seal(dict(registration=registration, environment=environment(),
                              dirty_module=bool(changes.strip()),prepared_s=elapsed,
                              prepared_mib=peak_mib(),utc=datetime.now(timezone.utc).isoformat())))
    study = load(frozen)
    require(study["registration"]==registration,"Cannot resume with different inputs or code")
    require(study["environment"]==environment(),"Use the same frozen environment to resume")
    trials = []
    for i,e in enumerate(events(cal),1):
        checkpoint = folder/f"{i:04d}.json"
        if not checkpoint.exists():
            plans = [evaluate(e,method,cal,audit,available) for method in MODES]
            save(checkpoint,seal(dict(study=digest(study),scenario=e.name,
                                      closed=list(e.closed),plans=plans)))
        data = load(checkpoint)
        require(data["study"]==digest(study),"Foreign checkpoint")
        replay(e,data,audit)
        trials.append(data)
        if i%50==0:
            print(i,e.name,flush=True)
    archive = dict(study=study,trials=trials,observations=cal.inventory)
    archive["summary"] = aggregate(archive)
    save(path,seal(archive))
    return archive


def inspect(path=RELEASE, full=False):
    archive = load(path)
    reg = archive["study"]["registration"]
    require(reg["id"]==RULE["id"] and reg["code"]==code_hash() and reg["rules"]==digest(RULE),
            "Study version or source code changed")
    require(reg["calendar"]==digest(archive["observations"]),"Calendar digest changed")
    require(digest(archive["summary"])==digest(aggregate(archive)),"Summary changed")
    ids = [t["scenario"] for t in archive["trials"]]
    require(len(set(ids))==len(ids) and digest(ids)==reg["closures"],"Dropped or repeated event")
    for t in archive["trials"]:
        require(t["study"]==digest(archive["study"]),"Trial from a different study")
        require([p["mode"] for p in t["plans"]]==list(MODES),"Wrong policy set")
    if full:
        campus, audit, _, registration, _ = prepare()
        require(reg==registration,"Frozen settings do not match the campus inputs")
        for event,trial in zip(events(campus),archive["trials"],strict=True):
            replay(event,trial,audit)
    return archive


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",choices=("run","verify","check","preflight"))
    parser.add_argument("--folder",type=Path)
    parser.add_argument("--archive",type=Path)
    args = parser.parse_args()
    if args.command=="preflight":
        cal, _, _, reg, elapsed = prepare()
        print(reg, "preparation", elapsed, "peak", peak_mib(), "bundles", len(cal.bundles))
        return
    if args.command=="run":
        if not args.folder or not args.archive or args.archive.exists():
            parser.error("Use --folder and a new --archive path")
        archive = run(args.folder,args.archive)
    else:
        archive = inspect(args.archive or RELEASE,full=args.command=="verify")
    print("Verified structural checks",len(archive["trials"]),"events")
    for k,group in archive["summary"].items():
        print(k, group["cases"], group["ug_min"], group["recovered_min"],group["within_limits"])


if __name__=="__main__":
    main()
