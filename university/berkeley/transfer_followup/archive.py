"""Single-attempt execution and independently verifiable aggregate artifacts."""
from __future__ import annotations

from datetime import datetime, timezone
from math import isfinite
from time import monotonic

from ...campus.protocol import digest
from ...campus.runner import environment, peak_mib, read, save
from ..linked_followup import archive as parent
from ..linked_followup.source import require
from . import evidence, review
from .panel import CFG, HERE, PROTOCOL, entries, metadata, origins

RELEASE = HERE / "results.json"


def now():
    return datetime.now(timezone.utc).isoformat()


def fingerprint():
    files = ("__init__", "__main__", "panel", "evidence", "matching", "planner",
             "review_calendar", "certificate", "review", "archive", "report")
    code = {name: (HERE / (name+".py")).read_text("utf8") for name in files}
    code["parent"] = parent.fingerprint()
    code["parent_report"] = (parent.HERE / "report.py").read_text("utf8")
    return digest(code)


def parameters():
    data = [o.metadata() for o in origins()]
    return dict(design=PROTOCOL, parent=CFG["prior"], evidence=evidence.check(evidence.expected()),
                origins=data, source=fingerprint(), grid=digest([metadata(a, b) for a, b in entries()]))


def finite(value):
    return type(value) in (int, float) and isfinite(value) and value >= 0


def validate_row(row, origin, arm):
    require(digest(row["identity"]) == digest(metadata(origin, arm)), "Proposal changed")
    r = row["attempt"]
    require(finite(r["elapsed"]) and finite(row["audit_s"])
            and finite(row["peak_mib"]) and row["peak_mib"] > 0
            and datetime.fromisoformat(row["started"]) <= datetime.fromisoformat(row["ended"]),
            "Invalid timing")
    w = r["flow"]
    if w is not None:
        require(finite(w["engine_s"]) and w["engine_s"] <= r["elapsed"], "Invalid engine time")
    summary = row["result"]
    require(summary["pass_95"] is None and summary["K"] is None
            and (summary["conditional_K"] is not None) == (summary["state"] == "conditional_only"),
            "Invalid clearance or denominator")
    if summary["state"] == "conditional_only":
        require(w and not arm.location and not r["veto"]["rooms"] and not r["veto"]["staff"]
                and not r["veto"]["staff_guard"] and not summary["deficit"]
                and summary["conditional_K"] == sum(map(bool, origin.assignments)), "Uncleared candidate")
    require(row["in_budget"] is (r["elapsed"] <= CFG["solver_seconds"]
                                 and row["peak_mib"] <= CFG["memory_mib"]), "Changed budget")


def audit_row(row, origin, arm):
    validate_row(row, origin, arm)
    result, details = review.verify(origin, arm, row["attempt"])
    require(digest(result) == digest(row["result"]), "Reconstruction differs")
    return details


def generate(folder, run):
    from .planner import plan
    params = parameters()
    folder.mkdir(parents=True, exist_ok=True)
    setup = folder / "registration.json"
    if run and not setup.exists():
        require(not any(folder.iterdir()), "Use an empty checkpoint directory")
        save(setup, dict(inputs=params, utc=now(), environment=environment()))
    registration = read(setup)
    require(digest(registration["inputs"]) == digest(params), "Unexpected continuation")
    register = digest(registration)
    rows = []
    for i, (origin, arm) in enumerate(entries(), 1):
        begin, outcome, checked = [folder / f"{part}-{i:04d}.json" for part in ("start", "attempt", "audit")]
        key = metadata(origin, arm)
        if run and not begin.exists():
            require(not outcome.exists() and not checked.exists(), "Missing start record")
            save(begin, dict(identity=key, registration=register, time=now()))
            trial = plan(origin, arm)
            save(outcome, dict(attempt=trial, start=digest(read(begin))))
        require(outcome.exists(), f"Missing or interrupted proposal {i}, no retry")
        started, raw = read(begin), read(outcome)
        require(raw["start"] == digest(started) and started["registration"] == register
                and key == started["identity"], "Record attached to wrong panel")
        if run and not checked.exists():
            t0 = monotonic()
            result, _ = review.verify(origin, arm, raw["attempt"])
            peak = peak_mib()
            row = dict(identity=key, started=started["time"], ended=now(), attempt=raw["attempt"],
                       result=result, peak_mib=peak, audit_s=monotonic()-t0,
                       in_budget=raw["attempt"]["elapsed"] <= CFG["solver_seconds"] and peak <= CFG["memory_mib"])
            validate_row(row, origin, arm)
            save(checked, row)
        else:
            row = read(checked)
            require(row["started"] == started["time"] and digest(row["attempt"]) == digest(raw["attempt"]),
                    "Attempt drift")
            audit_row(row, origin, arm)
        rows.append(row)
        if i % 19 == 0:
            print(i, key["parent"], row["peak_mib"], flush=True)
    require(len(rows) == 1026 and all(len(list(folder.glob(n+"-*.json"))) == len(rows)
                                      for n in ("start", "attempt", "audit")), "Incomplete grid")
    payload = dict(registration=registration, rows=rows)
    return dict(hash=digest(payload), payload=payload)


def quick(archive):
    payload = archive["payload"]
    params = payload["registration"]["inputs"]
    require(archive["hash"] == digest(payload) and params["design"] == PROTOCOL
            and params["parent"] == CFG["prior"] and params["source"] == fingerprint()
            and digest(params["origins"]) == digest([o.metadata() for o in origins()])
            and len(payload["rows"]) == 1026, "Archive drift")
    for (origin, arm), row in zip(entries(), payload["rows"], strict=True):
        validate_row(row, origin, arm)
        yield origin, arm, row


def replay(archive):
    require(digest(archive["payload"]["registration"]["inputs"]) == digest(parameters()),
            "Observation drift")
    for origin, arm, row in quick(archive):
        yield origin, arm, row, audit_row(row, origin, arm)
