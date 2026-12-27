"""Event-to-receipt timing and separate full cold replays of both registered engines."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import gc
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic

from ..campus.audit import audit
from ..campus.disrupt import impact
from ..campus.protocol import digest, SPEC
from ..campus.runner import environment, peak_mib
from . import online, online_review, placement_cases as cases, placement_study, placements
from .oracle import require
from .study import read, store

HERE = Path(__file__).parent
ARCHIVE = HERE / "online-results.json"
VERSION = "coordination-online-1"
CUTOFF = "2026-09-21"
FILES = ("online.py", "online_review.py", "online_study.py", "online-protocol.json")
METHODS = ("rebuild", "indexed")


def units():
    for n in cases.SIZES:
        for k in (1, 2):
            for name in METHODS if k == 1 else reversed(METHODS):
                yield f"{n}-{k}-{name}"


def registration():
    return dict(id=VERSION, parent=digest(placement_study.registration()),
                source=digest({name: (HERE / name).read_text("utf8") for name in FILES}),
                units=list(units()), cutoff=CUTOFF, limits=SPEC["budgets"]["stress"],
                seed=SPEC["seeds"]["stress"], workers=1, pass_95=None, evidence_type="synthetic")


def rebuild(doc, plan, event):
    start = monotonic()
    context = impact(doc, plan, event)
    share = SPEC["levels"][event["level"]]["max_changed_share"]
    scope = placements.incident_protection(context, plan, round(share * 100) * len(plan["open"]) // 100)
    tested = context["changed"]
    detected = monotonic()
    result = placements.execute(tested, method="shared_academic_options", variant="stress", scope=scope)
    raw = result["solver"]
    return tested, scope.displaced, scope.victims, raw["plan"], result["audit"], dict(
        status=raw["status"], detection_s=detected - start, solver_s=raw["runtime_s"],
        build_s=raw.get("build_s"), search_s=sum(x.get("seconds", 0) for x in raw["stages"]),
        audit_s=result["audit_s"], worker_count=1, seed=raw["seed"], memory_mib=raw["memory_mib"])


def delta(original, after, report):
    if after is None:
        return None
    return dict(input_hash=after["input_hash"],
                changed={key: after["open"].get(key) for key, value in original["open"].items()
                         if after["open"].get(key) != value}, withdrawn=report["unserved"])


def decode(prior, difference):
    if difference is None:
        return None
    allocated, opened = prior["assignments"].copy(), prior["open"].copy()
    for uid in difference["withdrawn"]:
        require(uid in allocated and allocated[uid], "Unknown or repeated change")
        allocated[uid] = {}
    for sid, revised in difference["changed"].items():
        require(sid in opened and opened[sid] != revised, "Bad room change")
        if revised is None:
            del opened[sid]
        else:
            opened[sid] = revised
    return dict(input_hash=difference["input_hash"], open=opened, assignments=allocated)


def measure(n, k, method):
    """Keep generation, event-independent preparation and cold replay off the delivery clock."""
    meta = environment()
    started = datetime.now(timezone.utc).isoformat()
    start = monotonic()
    d, before = cases.system(n)
    generated = monotonic()
    if method == "indexed":
        ready = online.prepare(d, before, CUTOFF)
    elif method == "rebuild":
        first = audit(d, before)
        require(first["valid"] and first["K"] == first["N"], "Invalid published reference")
        del first
        ready = None
    else:
        raise ValueError("Unknown online algorithm")
    prepared = monotonic()
    event = cases.incident(d, before, k)
    require(event["cutoff"] == CUTOFF, "Unexpected incident date")
    disclosed = monotonic()
    attempt = online.repair(ready, event) if ready is not None else rebuild(d, before, event)
    checked = monotonic()
    changed, displaced, affected, candidate, review, trace = attempt
    report = online_review.effects(changed, before, affected, displaced, candidate, review)
    accounted = monotonic()
    receipt = online_review.serialize(candidate, report)
    end = monotonic()
    peak = peak_mib()
    timing = dict(generation_s=generated - start, preparation_s=prepared - generated,
                  event_generation_s=disclosed - prepared, solve_and_check_s=checked - disclosed,
                  effects_s=accounted - checked, serialization_s=end - accounted, total_s=end - disclosed)
    difference = delta(before, candidate, report)
    delivered_hash = digest(changed)
    affected_hash = digest(sorted(affected))
    first_outcomes = digest(review["outcomes"] if review else None)
    del ready, review, changed, attempt, affected, candidate
    gc.collect()
    restored = decode(before, difference)
    evidence, cold = online_review.verification(d, before, event, restored, report, receipt)
    require(delivered_hash == evidence["input"] and affected_hash == evidence["impacts"] and
            sorted(displaced) == evidence["displaced"] and first_outcomes == evidence["outcomes"],
            "Rebuilt input, victims or audit differ")
    outcome = online_review.score(before, event, report, evidence, timing, peak)
    return dict(started_utc=started, N=n, exposure=k, method=method, original=digest(before),
                event=digest(event), host=meta, receipt=receipt, difference=difference,
                report=report, trace=trace, timing=timing, peak_mib=peak, cold=cold,
                evidence=evidence, result=outcome)


def verify_case(d, prior, packet):
    event = cases.incident(d, prior, packet["exposure"])
    require(digest(event) == packet["event"] and digest(prior) == packet["original"],
            "Different event or original roster")
    plan = decode(prior, packet["difference"])
    evidence, _ = online_review.verification(d, prior, event, plan, packet["report"], packet["receipt"])
    result = online_review.score(prior, event, packet["report"], evidence, packet["timing"],
                                 packet["peak_mib"])
    require(packet["evidence"] == evidence and result == packet["result"], "Changed recovery claim")


def display(packet):
    s, t = packet["result"], packet["timing"]
    print(packet["N"], packet["exposure"], packet["method"], packet["trace"]["status"],
          "restored", s["recovered_offline"], "of", s["affected"], "in", f"{t['total_s']:.3f}",
          "local", s["local_service"], "cold replay", f"{packet['cold']['total_s']:.3f}", flush=True)


def validate(packet):
    reg = packet["registration"]
    require(reg["id"] == VERSION and reg["evidence_type"] == "synthetic" and reg["pass_95"] is None and
            reg["units"] == list(units()) and list(packet["results"]) == list(units()), "Changed online matrix")
    for key, row in packet["results"].items():
        require(key == f"{row['N']}-{row['exposure']}-{row['method']}" and
                row["result"]["pass_95"] is None and row["trace"]["worker_count"] == 1 and
                row["trace"]["seed"] == reg["seed"] and
                row["trace"]["memory_mib"] == reg["limits"]["memory_mib"], "Incorrect run profile")
        t = row["timing"]
        require(all(v >= 0 for v in t.values()) and
                abs(t["total_s"] - sum(t[k] for k in ("solve_and_check_s", "effects_s", "serialization_s"))) < .000001,
                "Invalid delivery duration")
        require(row["trace"]["audit_s"] <= t["solve_and_check_s"] and
                row["cold"]["full_audit_s"] <= row["cold"]["total_s"], "Missing audit time")
    for n in cases.SIZES:
        for k in (1, 2):
            x, y = [packet["results"][f"{n}-{k}-{method}"] for method in METHODS]
            for name in ("input", "impacts", "affected", "displaced", "upper"):
                require(x["evidence"][name] == y["evidence"][name], "Paired incident inputs differ")


def run(folder, method):
    reg = registration()
    suite = folder / "suite.json"
    if not suite.exists():
        store(suite, reg)
    require(read(suite) == reg, "Source or preregistration changed")
    results = {}
    for key in units():
        path = folder / "records" / (key + ".json")
        if not path.exists():
            require(method == "run", "Incomplete timed series")
            command = [sys.executable, "-B", "-m", "university.coordination.online_study", "run",
                       "--out", str(folder), "--unit", key]
            subprocess.run(command, check=True,
                           creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        results[key] = read(path)
    packet = dict(registration=reg, results=results)
    validate(packet)
    return packet


def replay(packet):
    validate(packet)
    require(packet["registration"] == registration(), "Source or event matrix changed")
    for n in cases.SIZES:
        d, p = cases.system(n)
        for k in (1, 2):
            for method in METHODS:
                item = packet["results"][f"{n}-{k}-{method}"]
                verify_case(d, p, item)
                display(item)
                gc.collect()
        del d, p


def rows():
    packet = read(ARCHIVE)
    validate(packet)
    for item in packet["results"].values():
        s = item["result"]
        yield dict(school_id="dated-enrollment.example", term="2026-fall",
                   scenario_id=f"online_{item['N']}_{item['exposure']}", run_id=VERSION + "." + item["method"],
                   evidence_type="synthetic", N=s["N"], K=s["K"], hard_violations=s["hard_violations"],
                   affected=s["affected"], recovered=s["recovered_by_deadline"], newly_unserved=s["intact_lost"],
                   pass_95=None, runtime_s=item["timing"]["total_s"],
                   coverage=dict(result=s, timing=item["timing"], cold=item["cold"], peak_mib=item["peak_mib"],
                                 trace=item["trace"]), status="observed_only" if s["local_service"] else "recovery_failed",
                   blocker="synthetic_timing_only", artifact_path="university/coordination/online-results.json")


progress_rows = rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("run", "export", "verify"))
    cli.add_argument("--out", type=Path)
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    cli.add_argument("--unit", help=argparse.SUPPRESS)
    args = cli.parse_args()
    if args.operation == "verify":
        replay(read(args.archive))
    else:
        if not args.out:
            cli.error("--out is required")
        if args.unit:
            require(args.operation == "run" and args.unit in set(units()) and
                    read(args.out / "suite.json") == registration(), "Unregistered online condition")
            size, affected, method = args.unit.split("-")
            result = measure(int(size), int(affected), method)
            store(args.out / "records" / (args.unit + ".json"), result)
            display(result)
        else:
            data = run(args.out, args.operation)
            if args.operation == "export":
                store(args.archive, data)
