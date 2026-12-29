"""Run the registered synthetic conditional panel serially or replay without optimization."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from time import monotonic

from ..campus import runner
from ..campus.protocol import digest
from . import calendar_diagnosis_study as previous, calendar_routing_study as reference
from . import conditional_adjudicate as judge, conditional_panel as task, conditional_search as search
from . import placement_ledger as codec
from .oracle import require
from .study import read, store

HERE = Path(__file__).parent
ARCHIVE = HERE / "conditional-groups-results.json"
TABLE = HERE / "CONDITIONAL-GROUPS.md"
FILES = ("conditional-groups-protocol.json", "conditional_support.py", "conditional_support_check.py",
         "conditional_rights.py", "conditional_rights_check.py", "conditional_seek.py", "conditional_panel.py",
         "conditional_search.py", "conditional_effects.py", "conditional_adjudicate.py",
         "conditional_groups_study.py", "test_conditional_groups.py", "calendar-comfort-protocol.json")
PROTOCOL_COMMIT = "229d8ae9651bbfcd14aafbc8c994a8977a6e6f4e"


def sources():
    routing, diagnosis = read(reference.ARCHIVE), read(previous.ARCHIVE)
    previous.validate(diagnosis, routing)
    return routing, diagnosis


def registration(routing, diagnosis):
    files = {k: (HERE / k).read_text("utf8") for k in FILES}
    policy = json.loads(files[FILES[0]])
    require(policy["id"] == task.ID and policy["pass_95"] is None and policy["evidence_type"] == "synthetic",
            "Unregistered conditional protocol")
    return dict(id=task.ID, protocol=digest(policy), protocol_commit=PROTOCOL_COMMIT,
                sources=digest(files), routing=digest(routing), diagnosis=digest(diagnosis),
                subjects=task.routing.subjects(), budgets=routing["registration"]["budgets"],
                evidence_type="synthetic", pass_95=None)


def details(item):
    return codec.unpack(item)["conditional"]


def _screen(p, folder, code, start):
    path = folder / "bounds" / (p.doc["school_id"]+".json")
    if path.exists():
        state = read(path)
        require(state["code"] == code and state["scan"]["source"] == p.source, "Different checkpoint")
        scan, domains = task.inspect(p, claimed=state["scan"])
    else:
        clock = monotonic()
        scan, domains = task.inspect(p)
        state = dict(code=code, scan=scan, host=runner.environment(), prior_s=clock-start,
                     bound_s=monotonic()-clock, peak_mib=runner.peak_mib())
        store(path, state)
    return scan, domains, state


def run(folder, *, screen_only=False):
    """Every checkpoint is append-only. Screening never invokes a timed witness search."""
    routing, diagnosis = sources()
    reg = registration(routing, diagnosis)
    code = digest(reg)
    suite = folder / "suite.json"
    if not suite.exists():
        store(suite, reg)
    require(reg == read(suite), "Build or input changed. Use a fresh output folder for a new study.")
    keys = routing["registration"]["checksums"]
    for old, prior in zip(routing["results"], diagnosis["results"], strict=True):
        k = old["school"]
        finished = folder / "records" / (k+".json")
        if finished.exists():
            item = read(finished)
            require(item["school"] == k and item["code"] == code, "Incorrect completed record")
            continue
        start = monotonic()
        p = task.panel(old, prior, keys)
        scan, domains, state = _screen(p, folder, code, start)
        jobs = task.jobs(scan)
        if screen_only and jobs:
            print(k, "awaiting", len(jobs), "registered objectives", flush=True)
            continue
        attempts = search.perform(p, scan, domains, folder, code)
        clock = monotonic()
        report = judge.adjudicate(p, scan, domains, attempts, code)
        elapsed = monotonic()-clock
        payload = dict(scan=scan, attempts=attempts, report=report)
        timing = {k: state[k] for k in ("prior_s", "bound_s", "peak_mib")}
        timing.update(adjudication_s=elapsed, final_peak_mib=runner.peak_mib())
        item = dict(school=k, code=code, host=state["host"], timing=timing,
                    result=judge.summary(scan, report), proof=codec.pack(dict(conditional=payload)), pass_95=None)
        store(finished, item)
        print(k, "accounted for", len(jobs), "attempts", flush=True)


def _rows(packet, routing, diagnosis):
    return zip(packet["results"], routing["results"], diagnosis["results"], strict=True)


def validate(packet, inputs=None):
    """Check provenance, complete panel, receipts and summary. Use replay() for raw verification."""
    routing, diagnosis = inputs if inputs is not None else sources()
    reg = registration(routing, diagnosis)
    code = digest(reg)
    require(reg == packet["registration"] and packet["pass_95"] is None
            and [r["school"] for r in packet["results"]] == reg["subjects"], "Missing or unregistered result")
    for row, old, prior in _rows(packet, routing, diagnosis):
        data, headline = details(row), row["result"]
        scan, report = data["scan"], data["report"]
        src = scan["source"]
        require(row["school"] == old["school"] == prior["school"] and row["code"] == code
                and row["pass_95"] is scan["pass_95"] is report["pass_95"] is headline["pass_95"] is None
                and src["routing"] == digest(old) and src["diagnosis"] == digest(prior)
                and src["split"] == old["identity"]["split"] and src["demand"] == old["identity"]["demand"]
                and set(report["controls"]) == set(scan["controls"]) == set(task.METHODS)
                and report["B"] == scan["preserve_complete"] == scan["controls"]["blind"]["observed"]
                and len(report["B"]) == len(scan["keys"]) == len(report["A"]) == len(report["others"])
                and headline["N"] == prior["result"]["N"]
                and headline["old_verified_K"] == prior["result"]["old_verified_K"]
                and headline["raw"] == prior["result"]["limits"]["raw_upper"]
                and headline == judge.summary(scan, report), "Incomplete study or altered synthetic endpoint")
        jobs = search.check_receipts(scan, data["attempts"], code)
        require(set(report["candidates"]) == {job["key"] for job in jobs}, "Dropped conditional objective")
        require(all(search._duration(row["timing"][k]) for k in ("prior_s", "bound_s", "adjudication_s")),
                "Missing offline duration")
        for attempt in data["attempts"]:
            r = attempt["report"]
            key = attempt["stamp"]["identity"]["objective"]["key"]
            out = report["candidates"][key]
            require(out["status"] == r["status"] and out["pass_95"] is None
                    and out["earned"] is (out["reason"] is None)
                    and (not out["earned"] or (r["eligible"] and out["hard_violations"] == 0
                                               and out["original"] == out["scrambled"]
                                               and out["effects"]["counts"][0] == headline["old_verified_K"])),
                    "Inconsistent or invalid lower witness")
    return True


def replay(packet, inputs=None):
    """Reconstruct the raw supports, prices, quotas, all original choices and new witnesses."""
    source = inputs if inputs is not None else sources()
    validate(packet, source)
    routing, diagnosis = source
    for row, old, prior in _rows(packet, routing, diagnosis):
        p = task.panel(old, prior, routing["registration"]["checksums"])
        raw = details(row)
        scan, domains = task.inspect(p, claimed=raw["scan"])
        actual = judge.adjudicate(p, scan, domains, raw["attempts"], row["code"])
        require(digest(actual) == digest(raw["report"]) and judge.summary(scan, actual) == row["result"],
                "Incorrect coverage, entitlement or workload effects")
        print("Replayed synthetic conditional proofs", row["school"], flush=True)
    return True


def records(folder):
    reg = read(folder / "suite.json")
    rows = [read(folder / "records" / (k+".json")) for k in reg["subjects"]]
    return dict(registration=reg, results=rows, pass_95=None)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("screen", "run", "export", "show", "verify"))
    cli.add_argument("--out", type=Path)
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    cli.add_argument("--table", type=Path, default=TABLE)
    cli.add_argument("--school")
    args = cli.parse_args()
    if args.operation in ("screen", "run", "export") and args.out is None:
        cli.error("--out is required")
    if args.operation in ("screen", "run"):
        run(args.out, screen_only=args.operation == "screen")
    else:
        from .conditional_report import table
        if args.operation == "export":
            packet = records(args.out)
            replay(packet)
            body = table(packet)
            require(not args.archive.exists() and not args.table.exists(), "Output path already in use")
            store(args.archive, packet)
            args.table.parent.mkdir(exist_ok=True, parents=True)
            with args.table.open("x", encoding="utf8", newline="\n") as f:
                f.write(body)
        else:
            packet = read(args.archive)
            if args.operation == "verify":
                replay(packet)
                require(args.table.read_text("utf8") == table(packet), "Changed conditional report")
            else:
                validate(packet)
                if args.school not in task.routing.subjects():
                    cli.error("Choose one registered calendar with --school")
                row, = [r for r in packet["results"] if r["school"] == args.school]
                print(json.dumps(dict(record={k: v for k, v in row.items() if k != "proof"},
                                      details=details(row)), ensure_ascii=False, indent=2))
