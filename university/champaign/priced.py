"""Run all v3 closures once and then compare both prior releases, without importing prior plans into search."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic
import subprocess

from .audit import require
from .calendar import HERE
from .move import events, MODES
from .paired import compare, fingerprint
from .paired_ledger import reviewed
from .price_review import review
from .price_search import schedule
from .run import (inspect, read, load, save, seal, within, digest, prepare, aggregate,
                  replay, peak_mib, environment)

RULE = read(HERE / "cliques.json")
OUTPUT = HERE / "priced-results.json"
FILES = ("dual.py", "relax.py", "price_search.py", "price_review.py",
         "priced.py", "cliques.json", "paired_ledger.py")


def seal_runner(version):
    return dict(prior=fingerprint(version), protocol=digest(RULE),
                code=digest({name:(HERE/name).read_text("utf8") for name in FILES}))


def intervention(campus, checker, available, event, mode):
    clock = monotonic()
    result = schedule(campus, available, event, mode)
    result["audit"] = checker.review(event.name, mode, result)
    result["bound_check"] = review(checker, event.name, mode, result)
    result["peak_mib"] = peak_mib()
    result["total_seconds"] = round(monotonic() - clock, 6)
    result["within_limits"] = within(result)
    return result


def comparison(old, new):
    require(digest(old) == RULE["second"], "Different prior study")
    require(digest(old["observations"]) == digest(new["observations"]), "Different posting data")
    rows = {}
    for before, after in zip(old["trials"], new["trials"], strict=True):
        require(before["scenario"] == after["scenario"] and before["closed"] == after["closed"],
                "Different outage")
        area = before["scenario"].split("/")[0]
        for a,b in zip(before["plans"], after["plans"], strict=True):
            require(a["mode"] == b["mode"], "Different mode")
            require(a["reduction"] == b["reduction"], "Eligibility or dominance rule differs")
            v = rows.setdefault(area + "/" + a["mode"], Counter())
            v["cases"] += 1
            v["coverage_exact"] += int(b["bound_check"]["coverage_exact"])
            v["all_exact"] += int(b["bound_check"]["all_exact"])
            v["dual_open_components"] += len(b["bound_check"]["unresolved"])
            v["cliques"] += sum(e["cliques"] for e in b["stages"])
            v["pairwise_exclusions"] += sum(e["conflicts"] for e in b["stages"])
            v["slower"] += int(a["search_seconds"] < b["search_seconds"])
            for r, name in ((a,"v2"),(b,"v3")):
                v[name+"_overruns"] += int(not within(r))
                v[name+"_unknown"] += int(r["status"] not in ("DIRECT","OPTIMAL"))
                if within(r):
                    v[name+"_timely_ug"] += r["objectives"][0]
                    v[name+"_timely_total"] += r["objectives"][1]
            for i,name in enumerate(("undergraduate", "total", "different_building", "excess")):
                change = b["objectives"][i] - a["objectives"][i]
                v[name+"_delta"] += change
                v[name+"_better"] += int(change>0 if i<2 else change<0)
                v[name+"_worse"] += int(change<0 if i<2 else change>0)
    return {name:dict(c) for name,c in sorted(rows.items())}


def run(folder, output):
    folder.mkdir(exist_ok=True, parents=True)
    campus, checker, options, version, took = prepare()
    config = seal_runner(version)
    receipt = folder/"registration.json"
    if not receipt.exists():
        dirty = subprocess.check_output(["git", "status", "--porcelain", "--", "university/champaign"],
                                        cwd=HERE.parents[1], text=True)
        save(receipt,seal(dict(registration=config, environment=environment(),
                               dirty=bool(dirty.strip()), prepared_s=took, prepared_mib=peak_mib(),
                               utc=datetime.now(timezone.utc).isoformat())))
    study = load(receipt)
    require(study["registration"] == config and study["environment"] == environment(),
            "Study, implementation or environment changed")
    trials = []
    for i,event in enumerate(events(campus), 1):
        target = folder / f"{i:04d}.json"
        if not target.exists():
            answers = [intervention(campus, checker, options, event, mode) for mode in MODES]
            save(target, seal(dict(study=digest(study), scenario=event.name,
                                   closed=list(event.closed), plans=answers)))
        trial = load(target)
        require(trial["study"] == digest(study), "Wrong registration")
        replay(event, trial, checker)
        trials.append(trial)
        if i % 50 == 0:
            print(i, event.name, flush=True)
    result = dict(study=study, trials=trials, observations=campus.inventory)
    # No historical archive is read until the last intervention has already been saved.
    result["summary"] = aggregate(result)
    result["against_first"] = compare(inspect(), result)
    result["against_second"] = comparison(reviewed(), result)
    save(output, seal(result))
    return result


def verify(path=OUTPUT, *, full=True):
    result = load(path)
    first = inspect()
    require(digest(first) == RULE["first"], "Changed first study")
    require(result["study"]["registration"] == seal_runner(first["study"]["registration"]),
            "Changed source")
    require(result["against_first"] == compare(first,result) and
            result["against_second"] == comparison(reviewed(), result) and
            result["summary"] == aggregate(result), "Changed comparison")
    if full:
        campus, checker, _, version, _ = prepare()
        require(result["study"]["registration"] == seal_runner(version), "Changed inputs")
        for event, trial in zip(events(campus), result["trials"], strict=True):
            require(trial["study"] == digest(result["study"]), "Foreign trial")
            replay(event,trial,checker)
            for case in trial["plans"]:
                check = review(checker,event.name,case["mode"],case)
                require(digest(check) == digest(case["bound_check"]), "Incorrect independent certificate")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run","verify"))
    parser.add_argument("--folder", type=Path)
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    if args.action == "run":
        if not args.folder or not args.archive or args.archive.exists():
            parser.error("Give --folder and a new --archive")
        data = run(args.folder,args.archive)
    else:
        data = verify(args.archive or OUTPUT)
    print(data["against_second"]["building/campus"])
