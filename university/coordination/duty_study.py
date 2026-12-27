"""A broader, proof-only classroom and faculty relaxation for the eight earlier shocks."""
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
from ..campus.protocol import digest
from ..campus.runner import environment, peak_mib
from ..campus.schema import Invalid
from . import duty, duty_cases, online_review, online_study, placement_cases
from .oracle import require
from .placement_hosts import check_profile
from .study import read, store

HERE = Path(__file__).parent
FILES = ("duty-protocol.json", "duty.py", "duty_cases.py", "duty_study.py")
ARCHIVE = HERE / "duty-results.json"
TABLE = HERE / "DUTIES.md"


def registration():
    return dict(id=duty.ID, parent=digest(online_study.registration()),
                source=digest({f: (HERE / f).read_text("utf8") for f in FILES}),
                units=[f"{n}-{k}" for n in placement_cases.SIZES for k in (1, 2)], workers=1,
                maximum=duty.LIMIT, seconds=duty.SECONDS, memory_mib=1152,
                evidence_type="synthetic", pass_95=None)


def historical(path):
    ref = read(path)
    online_study.validate(ref)
    require(ref["registration"] == online_study.registration(), "Different online control")
    return ref


def recover(doc, prior, event, archived):
    """Original histories and award receipts, with no revised optimizer involved."""
    require(archived["event"] == digest(event) and archived["original"] == digest(prior), "Wrong reference input")
    context = impact(doc, prior, event)
    affected, changed, displaced = (context[k] for k in ("affected", "changed", "displaced"))
    old = archived["evidence"]
    require(old["input"] == digest(changed) and old["impacts"] == digest(sorted(affected)) and
            old["displaced"] == sorted(displaced), "Changed exposure or history")
    candidate = online_study.decode(prior, archived["difference"])
    reviewed = audit(changed, candidate, affected=affected)
    require(reviewed["valid"] and digest(reviewed["outcomes"]) == old["outcomes"],
            "Different independent recovery outcomes")
    report = online_review.effects(changed, prior, affected, displaced, candidate, reviewed)
    require(report == archived["report"] and online_review.serialize(candidate, report) == archived["receipt"],
            "Reconstructed receipt differs")
    actual = online_review.upper(changed, prior, affected, displaced)
    require(actual == old["upper"], "Original restricted limit changed")
    return changed, affected, displaced, report


def analyze(key, reference):
    n, k = map(int, key.split("-"))
    d, plan = placement_cases.system(n)
    event = placement_cases.incident(d, plan, k)
    control = reference["results"][key + "-indexed"]
    before = monotonic()
    changed, affected, displaced, report = recover(d, plan, event, control)
    done = monotonic()
    failure = None
    try:
        proof = duty.upper(changed, affected, displaced, plan)
        sharp = {}
        for layer, row in proof["layers"].items():
            require(len(report["recovered"]) <= row["affected_upper"] and report["K"] <= row["overall_upper"],
                    "Actual roster exceeds optimistic projection")
            sharp[layer] = (len(report["recovered"]) == row["affected_upper"] and
                            report["K"] == row["overall_upper"])
    except (TimeoutError, Invalid) as exc:
        proof, sharp = None, None
        failure = dict(kind=type(exc).__name__, message=str(exc))
    finished = monotonic()
    result = dict(N=n, exposure=k, K=report["K"], affected=len(affected), recovered=len(report["recovered"]),
                  old_by_deadline=control["result"]["recovered_by_deadline"],
                  old_local_service=control["result"]["local_service"],
                  original=control["original"], event=control["event"], input=control["evidence"]["input"],
                  restricted=control["evidence"]["upper"]["recovery_upper"],
                  receipt=control["receipt"], hard_violations=report["hard_violations"], proof=proof,
                  attained=sharp, failure=failure, pass_95=None)
    return result, dict(impact_and_review_s=done - before, proof_s=finished - done)


def validate(packet):
    reg = registration()
    require(packet["registration"] == reg and list(packet["results"]) == reg["units"],
            "Different teaching relaxation or subjects")
    for key, item in packet["results"].items():
        check_profile(item["host"])
        r = item["result"]
        require(item["host"]["coordination_sha256"] == reg["source"] and
                key == f"{r['N']}-{r['exposure']}" and r["pass_95"] is None and
                r["K"] == r["N"] - r["affected"] + r["recovered"] and
                0 <= r["old_by_deadline"] <= r["recovered"] <= r["affected"] and
                not r["hard_violations"], "Different awarded or original service")
        proof = r["proof"]
        if proof is None:
            require(r["failure"] and r["attained"] is None, "Unreported failure")
            continue
        require(not r["failure"] and proof["affected"] == r["affected"] and proof["N"] == r["N"] and
                proof["combinations"] <= reg["maximum"] and proof["pass_95"] is None,
                "Invalid teaching certificate")
        last = r["affected"]
        for layer in duty.LAYER:
            row = proof["layers"][layer]
            value = row["affected_upper"]
            require(last >= value >= r["recovered"] and
                    row["overall_upper"] == r["N"] - r["affected"] + value and
                    r["attained"][layer] == (r["recovered"] == value), "Non-nested teaching limits")
            last = value


def unit(path, control, key):
    reg = registration()
    require(key in reg["units"] and read(path / "suite.json") == reg, "Unregistered subject")
    host = dict(environment(), coordination_sha256=reg["source"])
    check_profile(host)
    started = datetime.now(timezone.utc).isoformat()
    result, timing = analyze(key, historical(control))
    entry = dict(started_utc=started, host=host, result=result, timing=timing, peak_mib=peak_mib())
    store(path / "records" / (key + ".json"), entry)
    print(key, result["recovered"], result["attained"], timing, flush=True)


def run(path, previous, op):
    reg = registration()
    ticket = path / "suite.json"
    if op == "run" and not ticket.exists():
        store(ticket, reg)
    require(read(ticket) == reg, "Changed duty inputs")
    tiny = path / "miniatures.json"
    if op == "run" and not tiny.exists():
        store(tiny, duty_cases.exhaustive())
    records = {}
    for key in reg["units"]:
        part = path / "records" / (key + ".json")
        if not part.exists():
            require(op == "run", "Missing duty trial")
            command = [sys.executable, "-B", "-m", "university.coordination.duty_study", "run",
                       "--out", str(path), "--previous", str(previous), "--unit", key]
            subprocess.run(command, check=True,
                           creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        records[key] = read(part)
    data = dict(registration=reg, tiny=read(tiny), results=records)
    validate(data)
    return data


def table(packet):
    validate(packet)
    lines = [
        "# Can changing the meeting time recover more registrations?", "",
        "Eight synthetic scenarios use the original enrollment and course ledger. "
        "The optimistic check can move future classes, drop other future duties and ignore rooms, "
        "seat competition, travel and student conflicts. It still charges instructors for distinct "
        "classes already taught, including those before a withdrawal. No institutional permission or "
        "additional resource is inferred.", "",
        "Each successive column keeps the previous restrictions. Count uses distinct teaching duties. "
        "Term also enforces term minutes. Week adds daily and weekly caps. Clock removes simultaneous "
        "assignments to the same instructor. The original verified solution supplies the offline "
        "lower bound. Equality makes that count sharp. The earlier deadline observation stays unchanged.", "",
        "| Students | Closures | Affected | Required | Count | Term | Week | Clock | Offline | "
        "By 20 s | Unavoidable classes | Necessary extra duties |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    def line(*values):
        lines.append("| " + " | ".join(str(x) if x is not None else "–" for x in values) + " |")

    for row in packet["results"].values():
        r, p = row["result"], row["result"]["proof"]
        line(r["N"], r["exposure"], r["affected"], p["target"] if p else None,
             *(p["layers"][k]["affected_upper"] if p else None for k in duty.LAYER),
             r["recovered"], r["old_by_deadline"], len(p["forced_for_target"]) if p else None,
             p["min_extra_duties"] if p else None)
    tiny = packet["tiny"]
    lines.extend([
        "", "One affected person can need more than one disrupted class. The required count is "
        "ceil(95% of the original affected group). If missing one section alone would exclude more "
        "people than this target tolerates, that section is necessary. Additional duties count a "
        "lower bound on distinct-section permissions across qualified staff. They do not represent "
        "an approved staffing change, a number of new hires or a sufficient recovery budget.", "",
        f"The {len(tiny)} small systems span {sum(x['candidates'] for x in tiny)} complete combinations "
        "of open or closed classes, teaching options, and admissions. They include linked sections, "
        "course alternatives, team teaching, calendar conflicts and an immutable teaching history.", "",
        "| System | Audited combinations | Actual maximum | Count | Term | Week | Clock |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for x in tiny:
        line(x["name"], x["candidates"], x["K"], *x["layers"])
    lines.extend(["", "The short-seat example shows why an optimistic limit alone cannot certify a timetable. "
                  "An unavailable value is shown as a dash. Timing and memory measurements are in the raw record.",
                  "", "[Protocol](duty-protocol.json) · [Certificates](duty-results.json) · "
                  "[Earlier windows](ONLINE.md)", "",
                  "```sh", "python -m university.coordination.duty_study verify",
                  "python -m university.coordination.duty_study run --out tmp/dec27/coordination/new-duties",
                  "python -m university.coordination.duty_study export --out tmp/dec27/coordination/new-duties "
                  "--archive tmp/dec27/coordination/new-duties.json --table tmp/dec27/coordination/new-duties.md",
                  "python -m university.coordination.duty_study verify --archive "
                  "tmp/dec27/coordination/new-duties.json --table tmp/dec27/coordination/new-duties.md",
                  "```", ""])
    return "\n".join(lines)


def replay(packet, previous):
    validate(packet)
    require(packet["tiny"] == duty_cases.exhaustive(), "Different miniature result")
    for key, record in packet["results"].items():
        actual, _ = analyze(key, previous)
        require(actual == record["result"], "Different teaching ceiling or old witness")
        print("Reproduced", key, flush=True)
        gc.collect()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("run", "export", "verify"))
    cli.add_argument("--out", type=Path)
    cli.add_argument("--previous", type=Path, default=online_study.ARCHIVE)
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    cli.add_argument("--table", type=Path, default=TABLE)
    cli.add_argument("--unit", help=argparse.SUPPRESS)
    args = cli.parse_args()
    if args.operation == "verify":
        archive = read(args.archive)
        require(args.table.read_text("utf8") == table(archive), "Different classroom or faculty report")
        replay(archive, historical(args.previous))
    elif not args.out:
        cli.error("--out is required")
    elif args.unit:
        require(args.operation == "run", "Single subject not in a registered run")
        unit(args.out, args.previous, args.unit)
    else:
        archive = run(args.out, args.previous, args.operation)
        if args.operation == "export":
            body = table(archive)
            store(args.archive, archive)
            with args.table.open("x", encoding="utf8", newline="\n") as stream:
                stream.write(body)
