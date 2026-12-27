"""One prospective run per closure. Compare to v1 only AFTER new witnesses are saved."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from time import monotonic
from pathlib import Path
import subprocess

from .audit import require
from .calendar import HERE
from .decompose import schedule
from .ledger import ARCHIVE
from .move import MODES, events
from .run import (prepare, replay, digest, seal, inspect, load, read, save, environment,
                  peak_mib, within, aggregate)

FOLLOW = read(HERE/"followup.json")
OUTPUT = HERE/"paired-results.json"


def fingerprint(base):
    return dict(prior_rules=base, code=digest({n:(HERE/n).read_text("utf8")
                for n in ("paired.py","decompose.py","ledger.py","followup.json")}),
                protocol=digest(FOLLOW), name=FOLLOW["id"])


def compare(first, second):
    require(digest(first)==FOLLOW["predecessor"]==ARCHIVE,"Different comparison population")
    require(digest(first["observations"])==digest(second["observations"]),"Changed inputs")
    comparison = {}
    for x,y in zip(first["trials"],second["trials"],strict=True):
        require(x["scenario"]==y["scenario"] and x["closed"]==y["closed"],"Event list changed")
        for a,b in zip(x["plans"],y["plans"],strict=True):
            require(a["mode"]==b["mode"],"Policy mismatch")
            fields = ("affected_blocks","affected_min","affected_ug_min","available_choices",
                      "pending","individually_possible","upper_min","upper_ug_min")
            require(all(a["audit"][k]==b["audit"][k] for k in fields),"Resource change")
            require(b["reduction"]["initial"]==a["audit"]["available_choices"],"Changed domain")
            require(b["reduction"]["initial"]>=b["reduction"]["retained"]>=0,"Impossible pruning")
            g = comparison.setdefault(x["scenario"].split("/")[0]+"/"+a["mode"],Counter())
            g["pairs"] += 1
            g["coverage_proved"] += int(b["coverage_proved"])
            g["initial"] += b["reduction"]["initial"]
            g["retained"] += b["reduction"]["retained"]
            for trial, label in ((a,"v1"),(b,"v2")):
                g[label+"_late"] += int(not within(trial))
                g[label+"_incomplete"] += int(trial["status"] not in ("OPTIMAL","DIRECT"))
                if within(trial):
                    g[label+"_on_time_ug"] += trial["objectives"][0]
                    g[label+"_on_time_total"] += trial["objectives"][1]
            for i,key in enumerate(("ug","total","moves","waste")):
                change = b["objectives"][i]-a["objectives"][i]
                g[key+"_delta"] += change
                g[key+"_worse"] += int(change<0 if i<2 else change>0)
                g[key+"_better"] += int(change>0 if i<2 else change<0)
            g["longer"] += int(b["search_seconds"] > a["search_seconds"])
    return {k:dict(c) for k,c in sorted(comparison.items())}


def scheduled(campus, check, options, event, mode):
    start = monotonic()
    plan = schedule(campus, options, event, mode)
    plan["audit"] = check.review(event.name, mode, plan)
    plan["peak_mib"] = peak_mib()
    plan["total_seconds"] = round(monotonic()-start,6)
    plan["within_limits"] = within(plan)
    return plan


def run(folder, path):
    folder.mkdir(parents=True, exist_ok=True)
    c, check, available, version, prepared = prepare()
    spec = fingerprint(version)
    receipt = folder/"registration.json"
    if not receipt.exists():
        dirty = subprocess.check_output(["git","status","--porcelain","--","university/champaign"],
                                        cwd=HERE.parents[1],text=True)
        save(receipt,seal(dict(registration=spec,environment=environment(),dirty=bool(dirty.strip()),
                               prepared_s=prepared,prepared_mib=peak_mib(),
                               utc=datetime.now(timezone.utc).isoformat())))
    study = load(receipt)
    require(study["registration"]==spec and study["environment"]==environment(),
            "Source or environment changed during the run")
    trials = []
    for i,event in enumerate(events(c),1):
        checkpoint = folder/f"{i:04d}.json"
        if not checkpoint.exists():
            cases = [scheduled(c,check,available,event,mode) for mode in MODES]
            save(checkpoint,seal(dict(study=digest(study),scenario=event.name,closed=list(event.closed),
                                      plans=cases)))
        trial = load(checkpoint)
        require(trial["study"]==digest(study),"Different study")
        replay(event,trial,check)
        trials.append(trial)
        if i%50==0:
            print(i,event.name,flush=True)
    result = dict(study=study,trials=trials,observations=c.inventory)
    result["summary"] = aggregate(result)
    result["paired"] = compare(inspect(),result)
    save(path,seal(result))
    return result


def verify(path=OUTPUT, *, full=True):
    result = load(path)
    first = inspect(full=False)
    expected = fingerprint(first["study"]["registration"])
    require(result["study"]["registration"]==expected,"Runner binding changed")
    require(result["paired"]==compare(first,result),"Pairing changed")
    require(result["summary"]==aggregate(result),"Incorrect event totals")
    if full:
        c, checker, _, version, _ = prepare()
        require(expected==fingerprint(version),"Different source")
        for e,a,b in zip(events(c),first["trials"],result["trials"],strict=True):
            require(b["study"]==digest(result["study"]),"Checkpoint mismatch")
            replay(e,a,checker)
            replay(e,b,checker)
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("run","verify"))
    parser.add_argument("--folder",type=Path)
    parser.add_argument("--archive",type=Path)
    args = parser.parse_args()
    if args.action=="run":
        if not args.folder or not args.archive or args.archive.exists():
            parser.error("Choose --folder and a new --archive")
        record = run(args.folder,args.archive)
    else:
        record = verify(args.archive or OUTPUT)
    print(record["paired"]["building/campus"])
