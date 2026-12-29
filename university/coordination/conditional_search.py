"""Serial, resumable receipts. An interrupted search cannot become a fresh second draw."""
from __future__ import annotations

from datetime import datetime, timezone
from math import isfinite
from time import monotonic

from ..campus import runner, witness
from ..campus.protocol import digest
from . import conditional_panel as task, conditional_seek as seek
from .oracle import require
from .study import read, store


def _now():
    return datetime.now(timezone.utc).isoformat()


def _attempt(p, job, domains):
    options = (dict(members=p.members[job["group"]]) if job["regime"] == "A" else
               dict(grid=p.plan["open"], domain=domains[job["regime"]], criterion=job["criterion"]))
    seed, seconds = task.routing.BUDGETS[p.manifest["variant"]]
    start = monotonic()
    try:
        report, candidate = seek.solve(p.doc, p.baseline["K"], seconds=seconds, seed=seed, **options)
        table = witness.pack(candidate, p.manifest)
    except Exception as exc:
        # Retain every failed attempt. Avoid recording local paths or private data.
        report = dict(seconds=seconds, workers=1, seed=seed, memory_mib=768, status="ERROR",
                      runtime_s=monotonic()-start, peak_mib=runner.peak_mib(), candidate_s=None,
                      value=None, solver_s=None, eligible=False, reason=type(exc).__name__)
        table = None
    return dict(report=report, table=table, ended=_now())


def perform(p, scan, domains, folder, study_hash):
    attempts = []
    for job in task.jobs(scan):
        base = folder / "attempts" / p.doc["school_id"] / job["key"]
        started = base.with_suffix(".started.json")
        finished = base.with_suffix(".result.json")
        identity = dict(study=study_hash, source=digest(p.source), objective=job, screen=digest(scan))
        if started.exists():
            stamp = read(started)
            require(stamp["identity"] == identity, "Inconsistent attempt checkpoint")
            if not finished.exists():
                seed, seconds = task.routing.BUDGETS[p.manifest["variant"]]
                receipt = dict(seconds=seconds, seed=seed, workers=1, memory_mib=768, status="INTERRUPTED",
                               solver_s=None, runtime_s=None, peak_mib=None, candidate_s=None,
                               value=None, eligible=False)
                store(finished, dict(stamp=stamp, report=receipt, table=None, ended=_now()))
        else:
            require(not finished.exists(), "Missing start checkpoint")
            stamp = dict(identity=identity, started=_now(), environment=runner.environment())
            store(started, stamp)
            store(finished, dict(stamp=stamp, **_attempt(p, job, domains)))
        result = read(finished)
        require(result["stamp"] == stamp, "Mispaired attempt receipt")
        attempts.append(result)
    return attempts


def _duration(n):
    return type(n) in (float, int) and isfinite(n) and n >= 0


def check_receipts(scan, attempts, study_hash):
    """Registration and budget checks only. Neither validity nor optimality follows from status."""
    jobs = task.jobs(scan)
    require(len(jobs) == len(attempts), "Missing or unregistered conditional attempt")
    seed, seconds = task.routing.BUDGETS[scan["source"]["split"]]
    for job, record in zip(jobs, attempts, strict=True):
        identity = dict(study=study_hash, source=digest(scan["source"]), objective=job, screen=digest(scan))
        stamp, r = record["stamp"], record["report"]
        require(stamp["identity"] == identity and stamp["environment"]["ortools"]
                and datetime.fromisoformat(stamp["started"]) <= datetime.fromisoformat(record["ended"])
                and (r["seed"], r["seconds"], r["workers"], r["memory_mib"]) == (seed, seconds, 1, 768)
                and r["status"] in ("OPTIMAL", "FEASIBLE", "INFEASIBLE", "UNKNOWN", "MODEL_INVALID",
                                    "INTERRUPTED", "ERROR"), "Attempt or budget changed")
        has_plan = r["status"] in ("OPTIMAL", "FEASIBLE")
        peak = r["peak_mib"]
        require((record["table"] is not None) == has_plan and (r["value"] is not None) == has_plan
                and (r["candidate_s"] is not None) == has_plan
                and (r["runtime_s"] is None) == (r["status"] == "INTERRUPTED")
                and (r["runtime_s"] is None or _duration(r["runtime_s"]))
                and (peak is None or _duration(peak))
                and (r["solver_s"] is None or (_duration(r["solver_s"]) and r["solver_s"] <= r["runtime_s"])),
                "Inconsistent solver receipt")
        if has_plan:
            require(type(r["value"]) is int and _duration(r["candidate_s"]) and r["solver_s"] is not None
                    and r["solver_s"] <= r["candidate_s"] <= r["runtime_s"], "Invalid candidate receipt")
        eligible = bool(has_plan and r["candidate_s"] <= seconds and peak is not None and 0 < peak <= 768)
        require(eligible is r["eligible"], "Unregistered elapsed time or memory result")
    return jobs
