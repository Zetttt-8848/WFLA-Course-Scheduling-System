"""Fixed-baseline room reservation trial. Never export section-level arrays to the repository."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic

from ..campus.protocol import digest
from ..campus.runner import environment, peak_mib, read, save
from .band_trial import context, check_parent
from .continuity import ARCHIVE as PRIOR, normalized, registration, SOURCES
from .observation import BASE
from .reserve_check import verify
from .reserve_grid import DESIGN
from .reserve_plan import propose

ARCHIVE = BASE / "reserve_results.json"
CODE = (*SOURCES, "band_trial.py", "reserve_grid.py", "reserve_cuts.py",
        "reserve_plan.py", "reserve_check.py", "reserve_trial.py")


def identity(prior):
    if prior["hash"] != DESIGN["prior"] or prior["payload"]["registration"] != registration():
        raise ValueError("Changed v3 source or plan")
    return dict(code=digest({k: (BASE/k).read_text("utf8") for k in CODE}), design=digest(DESIGN))


def validate(report, prior):
    data = report["payload"]
    parent = normalized(prior)
    base = [r for r in parent["rows"] if r["arm"]["closed"]]
    if (digest(data) != report["hash"] or data["registration"] != identity(prior)
        or len(data["rows"]) != len(base) or len(base) != DESIGN["closures"]):
        raise ValueError("Changed precommitment or missing scenarios")
    for record, old in zip(data["rows"], base, strict=True):
        summary = record["score"]
        initial = old["score"]["policies"]["local"]
        n = summary["affected"]
        earlier = summary["preexisting_missing"]
        if (record["arm"] != old["arm"] or record["prior"] != digest(old) or n != initial["affected"] or
            n <= 0 or n + earlier + summary["unchanged_placed"] != initial["requested"]
            or summary["periods"] != initial["requested"]
            or summary["no_local_room"] != old["score"]["local_cut"]["no_option"]
            or summary["directly_restored"] != initial["recovered"]
            or not summary["local"].items() <= initial.items()
            or set(summary["targets"]) != {str(k) for k in DESIGN["recovery_pct"]}):
            raise ValueError("Comparator mismatch")
        for label, result in summary["targets"].items():
            cut = result["proof"]
            allowed = (100 - int(label))*n // 100
            demand = cut["weighted_deficit"] - cut["overcount"] - cut["unit"]*allowed
            price = cut["total_weights"]
            need = max(0, (demand+price-1)//price) if price else 0
            assigned, count = result["assigned"], result["additional_rooms"]
            sizes, recovered = result["attained_capacities"], result["recovered"]
            if (cut["allowance"] != allowed or cut["unit"] != DESIGN["denominator_precision"]
                or need != cut["lower"] or not 0 <= need <= count <= summary["lost_rooms"]
                or count != len(sizes) or any(not 0 < v <= DESIGN["additional_capacity"] for v in sizes)
                or (need == count) is not result["exact"] or result["minimum_required"] != n-allowed
                or not n-allowed <= recovered <= n or assigned["missing"] != earlier + n-recovered
                or assigned["requested"] != summary["periods"] or result["unsupported_affected"] != n-recovered
                or not count <= result["overflow_periods"] <= recovered):
                raise ValueError("Unverified budget or altered recovery count")
        if summary["targets"]["95"]["proof"]["lower"] > summary["targets"]["100"]["additional_rooms"]:
            raise ValueError("Full restoration contradicts a weaker budget bound")
    return data


def process(action, source, baseline, folder, dst):
    prior = read(PRIOR)
    spec = identity(prior)
    reference = normalized(prior)
    if action == "run":
        folder.mkdir(exist_ok=False, parents=True)
        save(folder/"registration.json", spec)
    if read(folder/"registration.json") != spec:
        raise ValueError("Use the registered revision to resume")
    environment_record = environment()
    parents = {r["arm"]["scenario_id"]: r for r in reference["rows"]}
    rows, normal = [], {}
    begin = monotonic()
    for graph, groups, actual, arm, rooms in context(source, parents):
        tag = arm["scenario_id"]
        parent = parents[tag]
        key = arm["demand"], arm["capacity"], arm["identity"]
        initial = check_parent(baseline, parent)["plans"]
        if not arm["closed"]:
            normal[key] = initial["global"]
            continue
        start, local = normal[key], initial["local"]
        ticket = digest([spec, key, digest(start), digest(parent)])
        filename = folder/(tag+".json")
        fresh = action == "run" or (action == "resume" and not filename.exists())
        if fresh:
            utc = datetime.now(timezone.utc).isoformat()
            clock = monotonic()
            plans, logs = propose(graph, groups, rooms, start, local)
            elapsed = monotonic()-clock
        else:
            saved = read(filename)
            if saved["ticket"] != ticket:
                raise ValueError("Wrong subject")
            plans, logs = saved["plans"], saved["record"]["log"]
        clock = monotonic()
        outcome = verify(actual, rooms, start, local, plans, logs)
        check_s = monotonic()-clock
        if fresh:
            record = dict(arm=arm, prior=digest(parent), ticket=ticket, started_utc=utc, score=outcome,
                          log=logs, runtime_s=elapsed, check_s=check_s, peak_mib=peak_mib(), environment=environment_record)
            save(filename, dict(ticket=ticket, plans=plans, record=record, hash=digest(record)))
        else:
            record = saved["record"]
            if (record["score"] != outcome or record["prior"] != digest(parent) or record["ticket"] != ticket
                or saved["hash"] != digest(record) or record["arm"] != arm):
                raise ValueError("Altered room witness or cut")
        rows.append(record)
        if len(rows) % 10 == 0 or len(rows) == 1 or not all(t["exact"] for t in outcome["targets"].values()):
            print(len(rows), tag, outcome["affected"], outcome["directly_restored"],
                  {k: [v["proof"]["lower"], v["additional_rooms"]] for k,v in outcome["targets"].items()},
                  round(record["runtime_s"], 3), flush=True)
    data = dict(registration=spec, rows=rows)
    report = dict(payload=data, hash=digest(data))
    validate(report, prior)
    if action == "collect":
        save(dst, report)
    elif action == "verify" and report != read(dst):
        raise ValueError("Different archived room requirements")
    print(action, len(rows), report["hash"], round(monotonic()-begin, 3), flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("run", "resume", "collect", "verify"))
    cli.add_argument("--source", type=Path, required=True)
    cli.add_argument("--baseline", type=Path, required=True)
    cli.add_argument("--folder", type=Path, required=True)
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    args = cli.parse_args()
    process(args.action, args.source, args.baseline, args.folder, args.archive)
