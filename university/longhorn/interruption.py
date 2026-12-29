"""Run the preregistered Moody interruptions once, or audit a published archive."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from importlib.metadata import version
import os
from pathlib import Path
import re
import subprocess
from time import monotonic

from ..campus.protocol import digest
from ..campus.runner import environment, peak_mib, read, save
from .incident.allocate import Calendar, optimize
from .incident.archive import (ARCHIVE, ROOT, checked, fingerprint, inputs, keys, load, outcomes,
                               source_files, summary, validate, validate_session)
from .incident.audit import Audit
from .incident.source import CFG, intake


def progress_rows():
    yield from outcomes(load())


def now():
    return datetime.now(timezone.utc).isoformat()


def require_freeze(sha):
    if not re.fullmatch(r"[a-f0-9]{40}", sha or ""):
        raise ValueError("Provide the complete frozen analysis commit")
    paths = list(source_files())
    files = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", sha, "--", *paths],
                                    cwd=ROOT, text=True).splitlines()
    if set(paths) != set(files):
        raise ValueError("The analysis is not fully tracked at this commit")
    subprocess.run(["git", "diff", "--quiet", sha, "--", *paths], cwd=ROOT, check=True)


def local(args):
    rows, blocks, places, proof, same = intake(args.projection, args.notes, args.moody,
                                               equivalent_html=args.equivalent_html)
    if proof != inputs():
        raise ValueError("Changed source evidence")
    return rows, blocks, places, same


def begin(args):
    require_freeze(args.freeze)
    env = environment()
    machine = {k: env[k] for k in ("system", "os_release", "machine", "logical_cpus", "python", "ortools")}
    machine["beautifulsoup4"] = version("beautifulsoup4")
    started = now()
    t = monotonic()
    rows, blocks, places, same = local(args)
    if not same:
        raise ValueError("Timing requires the original source edition")
    audit = Audit(rows, places)
    calendar = Calendar(blocks, places)
    session = dict(started=started, freeze=args.freeze, environment=machine, setup_s=monotonic() - t,
                   sources=inputs(), **fingerprint())
    validate_session(session)
    return session, calendar, audit


def attempt(mark, calendar, audit):
    start = monotonic()
    deadline = start + CFG["seconds"] - mark["session"]["setup_s"]
    status, error, ranks, metrics = "ERROR", None, None, None
    proposal = None
    try:
        jobs = calendar.instance(*mark["key"])
        events = audit.select(*mark["key"])
        audit.compare(jobs, events)
        ranks, status = optimize(jobs, deadline)
        proposal = monotonic() - start
        if ranks is not None:
            ranks = list(ranks)
            metrics = audit.check(events, ranks, deadline=deadline)
            if status == "OPTIMAL" and (metrics["covered"], metrics["ug_crossing"]) != (
                    metrics["upper"], metrics["minimum_cross_at_upper"]):
                raise ValueError("Objective disagreement")
        else:
            error = status
    except Exception as exc:
        status = "TIMEOUT" if isinstance(exc, TimeoutError) else "ERROR"
        error, ranks, metrics = type(exc).__name__, None, None
    elapsed = monotonic() - start
    return dict(key=mark["key"], started=mark["started"], session=digest(mark["session"]),
                status=status, elapsed_s=elapsed, proposal_s=proposal if proposal is not None else elapsed,
                peak_mib=peak_mib(), ranks=ranks, metrics=metrics, error=error)


def interrupted(mark):
    return dict(key=mark["key"], started=mark["started"], session=digest(mark["session"]),
                status="INTERRUPTED", elapsed_s=None, proposal_s=None, peak_mib=None,
                ranks=None, metrics=None, error="INTERRUPTED")


def filenames(folder, i):
    return folder / f"{i:03d}.start.json", folder / f"{i:03d}.result.json"


def checkpoint(folder, i, key):
    flag, record = filenames(folder, i)
    mark, envelope = read(flag), read(record)
    r = envelope["record"]
    if (mark["key"] != list(key) or mark["started"] != r["started"]
            or digest([mark, r]) != envelope["sha256"]):
        raise ValueError("Changed or misordered checkpoint")
    validate(r, key, mark["session"])
    return mark["session"], r


def run(folder, args):
    """Each start marker is exclusive. Previously interrupted cells remain failures."""
    session, calendar, audit = begin(args)
    folder.mkdir(parents=True, exist_ok=True)
    lock = folder / "running.lock"
    save(lock, dict(started=now()))
    try:
        for i, key in enumerate(keys()):
            flag, result = filenames(folder, i)
            if result.exists():
                checkpoint(folder, i, key)
                continue
            if flag.exists():
                mark = read(flag)
                validate_session(mark["session"])
                r = interrupted(mark)
            else:
                mark = dict(session=session, key=list(key), started=now())
                save(flag, mark)
                r = attempt(mark, calendar, audit)
            save(result, dict(record=r, sha256=digest([mark, r])))
            checkpoint(folder, i, key)
            if (i + 1) % 30 == 0 or r["error"] is not None:
                print(i + 1, r["status"], flush=True)
    finally:
        lock.unlink()


def collect(folder, archive):
    sessions, records = {}, []
    for i, key in enumerate(keys()):
        session, record = checkpoint(folder, i, key)
        sessions[record["session"]] = session
        records.append(record)
    payload = dict(sessions=sessions, records=records)
    envelope = dict(payload=payload, sha256=digest(payload))
    checked(envelope)
    save(archive, envelope)


def arguments():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("sources", "run", "collect", "check", "verify"))
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    cli.add_argument("--folder", type=Path)
    cli.add_argument("--projection", default=os.environ.get("WFLA_AUSTIN_PRINT"))
    cli.add_argument("--notes", default=os.environ.get("WFLA_AUSTIN_NOTES"))
    cli.add_argument("--moody", default=os.environ.get("WFLA_AUSTIN_MOODY"))
    cli.add_argument("--authorized-local", action="store_true",
                     help="Confirm authority to analyze the local projections and room pages")
    cli.add_argument("--equivalent-html", action="store_true",
                     help="Replay only, allow changed bytes if all reviewed room fields match")
    cli.add_argument("--freeze", help="Full analysis commit SHA required for measured runs")
    args = cli.parse_args()
    if args.action in ("run", "collect") and not args.folder:
        cli.error("An exclusive checkpoint --folder is required")
    if args.action in ("run", "verify", "sources") and not all(
            (args.authorized_local, args.projection, args.notes, args.moody)):
        cli.error("Use only locally authorized --projection, --notes and --moody with --authorized-local")
    if args.equivalent_html and args.action not in ("sources", "verify"):
        cli.error("Equivalent HTML is not a measured input")
    if args.action == "run":
        run(args.folder, args)
        return
    if args.action == "collect":
        collect(args.folder, args.archive)
    audit = None
    if args.action in ("verify", "sources"):
        rows, _, places, same = local(args)
        print("Source review", inputs(), "exact_HTML_bytes", same)
        if args.action == "sources":
            return
        audit = Audit(rows, places)
    print(summary(load(args.archive, audit)))


if __name__ == "__main__":
    arguments()
