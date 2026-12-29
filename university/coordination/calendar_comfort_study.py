"""Run one frozen, protected appointment search per synthetic calendar. Keep interrupted attempts."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic

from ..campus import runner
from ..campus.protocol import digest
from . import calendar_routing_study as parent, placement_ledger
from . import calendar_comfort as method, calendar_comfort_review as review
from . import calendar_comfort_audit as verifier
from .oracle import require
from .placement_hosts import check_profile
from .study import read, store

HERE = Path(__file__).parent
ARCHIVE = HERE / "calendar-comfort-results.json"
TABLE = HERE / "CALENDAR-COMFORT.md"
PROTOCOL_COMMIT = "8a98f549b8367c1ba6378d976ce41a98e34969f2"
PARENT = "3f6ea6056ecf8f98fb5acfec57bbf46b24052e6ca8fe2aa16284b4013850ae08"
FILES = ("calendar-comfort-protocol.json", "calendar_comfort_study.py", "calendar_comfort_review.py",
         "calendar_comfort.py", "calendar_comfort_audit.py", "test_calendar_comfort.py",
         "test_calendar_comfort_options.py", "test_calendar_comfort_review.py",
         "new_offerings_audit.py", "physical_changes.py", "placement_ledger.py", "study.py",
         "placement_hosts.py", "../campus/choices.py", "../campus/audit.py", "../campus/metrics.py",
         "../campus/rest.py", "../campus/runner.py", "../campus/protocol.py", "../campus/preregistration.json",
         "../campus/schema.py", "../campus/witness.py", "../policies/__init__.py")


def baseline(*, quick=False):
    packet = read(parent.ARCHIVE)
    require(digest(packet) == PARENT, "Historical observations changed")
    if not quick:
        parent.validate(packet)
    return packet


def registration(packet):
    code = {k: (HERE / k).read_text("utf8") for k in FILES}
    policy = json.loads(code[FILES[0]])
    require(policy["id"] == method.ID and policy["pass_95"] is None
            and policy["evidence_type"] == "synthetic", "Changed comfort registration")
    settings = packet["registration"]
    return dict(id=method.ID, protocol=digest(policy), protocol_commit=PROTOCOL_COMMIT, source=digest(code),
                parent=PARENT, archived_method=digest(settings), subjects=settings["subjects"],
                budgets=settings["budgets"], max_domain=method.MAX_DOMAIN, workers=1, memory_mib=768,
                weights={k: list(v) for k, v in method.WEIGHTS.items()}, tiers=list(method.TIERS),
                evidence_type="synthetic", pass_95=None)


def details(row):
    return placement_ledger.unpack(row)["comfort"] if row["proof"] is not None else None


def identity(previous, reg):
    k = previous["school"]
    split = parent.task.registry.variant(k)
    seed, limit = reg["budgets"][split]
    initial = previous["identity"] or {}
    return dict(school=k, source_row=digest(previous), code=digest(reg), split=split, seed=seed,
                seconds=limit, demand=initial.get("demand"), manifest=initial.get("manifest"))


def attempt(previous, reg):
    host = dict(runner.environment(), coordination_sha256=reg["source"])
    check_profile(host)
    return dict(identity=identity(previous, reg), host=host, started=datetime.now(timezone.utc).isoformat())


def interrupted(previous, mark, issue):
    return dict(school=previous["school"], attempt=mark, timing=None, proof=None, failure=issue, peak_mib=None,
                result=review.rollup(previous, None, None, mark["identity"]["seconds"], issue), pass_95=None)


def one(previous, mark, checksums, start):
    seconds = mark["identity"]["seconds"]
    timing = dict(preparation_s=monotonic()-start, original_s=None, proposal_s=None, winner_audit_s=None)
    packet = failure = proof = None
    stage = "original_replay"
    try:
        if not review.eligibility(previous):
            before = monotonic()
            original = review.reference(previous, checksums)
            timing["original_s"] = monotonic()-before
            stage = "proposal"
            # The solver receives only the scrambled offers, initial awards and individual checks.
            search = method.solve(*original[1:], seconds=seconds)
            timing["proposal_s"] = search["elapsed_s"]
            stage = "independent_winner_audit"
            before = monotonic()
            packet = (dict(search=search, pass_95=None) if search["status"] == "unsupported"
                      else review.adjudicate(original, search))
            timing["winner_audit_s"] = monotonic()-before
            stage = "package"
            proof = placement_ledger.pack(dict(comfort=packet))
        peak = runner.peak_mib()
        summary = review.rollup(previous, packet, peak, seconds, None)
    except (ValueError, TypeError, KeyError, AssertionError, IndexError, AttributeError, ArithmeticError,
            OSError, RuntimeError, MemoryError) as exc:
        failure = dict(stage=stage, error=type(exc).__name__, fingerprint=digest(str(exc)))
        proof = None
        peak = runner.peak_mib()
        summary = review.rollup(previous, None, peak, seconds, failure)
    timing["total_s"] = monotonic()-start
    return dict(school=previous["school"], attempt=mark, timing=timing, peak_mib=peak,
                result=summary, failure=failure, proof=proof, pass_95=None)


def _files(root, key):
    return root / "starts" / (key + ".json"), root / "records" / (key + ".json")


def unit(root, key):
    start = monotonic()
    reference = baseline(quick=True)
    reg = registration(reference)
    require(read(root / "suite.json") == reg and key in reg["subjects"], "Unsupported or changed trial")
    index = reg["subjects"].index(key)
    require(all(_files(root, k)[1].is_file() for k in reg["subjects"][:index]), "Wrong trial order")
    item = reference["results"][index]
    stamp, record = _files(root, key)
    require(item["school"] == key and not record.exists(), "Cannot replace previous measurements")
    mark = attempt(item, reg)
    store(stamp, mark)
    result = one(item, mark, reference["registration"]["checksums"], start)
    store(record, result)


def validate_row(row, previous, reg):
    mark = row["attempt"]
    info = mark["identity"]
    check_profile(mark["host"])
    require(mark["host"]["coordination_sha256"] == reg["source"]
            and info == identity(previous, reg) and datetime.fromisoformat(mark["started"]).tzinfo is not None
            and row["school"] == previous["school"] and row["pass_95"] is None,
            "Changed trial name, source hash, budget or split")
    times, peak = row["timing"], row["peak_mib"]
    proof = details(row)
    failure = row["failure"]
    if times is None:
        require(failure and failure["stage"] == "interrupted" and peak is proof is None,
                "No timing record for completed entry")
    else:
        require(review.duration(peak) and peak > 0 and set(times) == {
                "preparation_s", "original_s", "proposal_s", "winner_audit_s", "total_s"}
                and all(review.duration(x) for x in times.values() if x is not None)
                and times["total_s"] + 1e-5 >= sum(v for k, v in times.items() if k != "total_s" and v is not None),
                "Invalid memory or stage durations")
        if not failure and not review.eligibility(previous):
            require(proof is not None and proof["pass_95"] is None and all(x is not None for x in times.values())
                    and times["proposal_s"] == proof["search"]["elapsed_s"], "Missing candidate measurement")
    expected = review.rollup(previous, proof, peak, info["seconds"], failure)
    require(digest(row["result"]) == digest(expected), "Different reported candidate or population")
    return True


def validate(data, reference=None):
    if reference is None:
        reference = baseline()
    reg = registration(reference)
    require(digest(reference) == PARENT and data["registration"] == reg and data["pass_95"] is None
            and [row["school"] for row in data["results"]] == reg["subjects"], "Missing or altered panel")
    for row, previous in zip(data["results"], reference["results"], strict=True):
        validate_row(row, previous, reg)
    return True

def run(path, *, execute=True):
    reference = baseline()
    reg = registration(reference)
    suite = path / "suite.json"
    if execute and not suite.exists():
        require(not path.exists() or not any(path.iterdir()), "Use a new directory or a registered study")
        store(suite, reg)
    require(read(suite) == reg, "Study inputs differ")
    rows = []
    for previous in reference["results"]:
        key = previous["school"]
        stamp, dest = _files(path, key)
        if not dest.is_file():
            require(execute, "Incomplete registered attempts")
            exit_code = None
            if not stamp.exists():
                args = [sys.executable, "-B", "-m", "university.coordination.calendar_comfort_study",
                        "run", "--out", str(path), "--unit", key]
                env = dict(os.environ, PYTHONHASHSEED="0", OMP_NUM_THREADS="1",
                           OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
                exit_code = subprocess.run(args, env=env, check=False,
                            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0).returncode
            if not dest.exists():
                require(stamp.is_file(), "Child failed before domain construction")
                issue = dict(stage="interrupted", exit_code=exit_code)
                store(dest, interrupted(previous, read(stamp), issue))
        row = read(dest)
        require(read(stamp) == row["attempt"], "Changed trial marker")
        validate_row(row, previous, reg)
        rows.append(row)
        result = row["result"]
        print(key, result["status"], result["checked"], result["domain"],
              (row["timing"] or {}).get("proposal_s"), row["failure"], flush=True)
    return dict(registration=reg, results=rows, pass_95=None)


def replay(packet, *, seal=False):
    """Independently regenerate all candidate checks, rejection codes and the entire tested prefix."""
    reference = baseline()
    validate(packet, reference)
    for row, previous in zip(packet["results"], reference["results"], strict=True):
        proof = details(row)
        evidence = None
        if proof is not None:
            original = review.reference(previous, reference["registration"]["checksums"])
            search = proof["search"]
            if search["status"] == "unsupported":
                from math import prod
                menus = method.domains(*original[1:3])
                count = None if menus is None else prod(map(len, menus.values()))
                require(search["domain"] == count and (count is None or count > method.MAX_DOMAIN),
                        "Incorrect refusal of supported menu")
            else:
                evidence = verifier.independent_walk(*original[1:], search, explain=True)
                checked = review.adjudicate(original, search)
                require(digest(proof) == digest(checked), "Unreproduced personal or timetable measurement")
        if seal:
            require("explanations" not in row, "Duplicate walk explanations")
            row["explanations"] = evidence
        else:
            require(row["explanations"] == evidence, "Different hard or personal rejection")
        print(row["school"], "reviewed" if evidence is not None else "retained unresolved", flush=True)
    return True


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("run", "export", "verify", "show"))
    cli.add_argument("--out", type=Path)
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    cli.add_argument("--table", type=Path, default=TABLE)
    cli.add_argument("--school")
    cli.add_argument("--unit", help=argparse.SUPPRESS)
    args = cli.parse_args()
    if args.operation in ("run", "export") and not args.out:
        cli.error("A checkpoint directory is required")
    if args.operation == "run":
        if args.unit:
            unit(args.out, args.unit)
        else:
            run(args.out)
        return
    from .calendar_comfort_report import table
    if args.operation == "export":
        require(not args.archive.exists() and not args.table.exists(), "Refusing to replace a release")
        data = run(args.out, execute=False)
        replay(data, seal=True)
        body = table(data)
        store(args.archive, data)
        args.table.parent.mkdir(parents=True, exist_ok=True)
        with args.table.open("x", encoding="utf8", newline="\n") as stream:
            stream.write(body)
    else:
        data = read(args.archive)
        if args.operation == "verify":
            replay(data)
            require(args.table.read_text("utf8") == table(data), "Different public summary")
        else:
            validate(data)
            if args.school not in data["registration"]["subjects"]:
                cli.error("Select one registered calendar with --school")
            selected, = [r for r in data["results"] if r["school"] == args.school]
            print(json.dumps({**{k: v for k, v in selected.items() if k != "proof"},
                              "detail": details(selected)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
