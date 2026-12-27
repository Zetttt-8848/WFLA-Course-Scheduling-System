"""Recheck the complete synthetic dispatch controls and derive advance recovery ceilings."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import gc
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic

from ..campus.audit import _calendar, _expand
from ..campus.protocol import digest
from ..campus.runner import environment, peak_mib
from ..campus.schema import Invalid
from . import advance, advance_cases, duty_study, faculty_cut_study as historical
from . import online_study, placement_cases
from .oracle import require
from .placement_hosts import check_profile
from .study import read, store

HERE = Path(__file__).parent
ARCHIVE = HERE / "advance-results.json"
TABLE = HERE / "ADVANCE.md"
FILES = ("advance-protocol.json", "advance.py", "advance_cases.py", "advance_study.py")


def registration():
    return dict(id=advance.ID, parent=digest(historical.registration()),
                source=digest({name: (HERE / name).read_text("utf8") for name in FILES}),
                workers=1, seconds=advance.SECONDS, memory_mib=1152, units=historical.UNITS,
                evidence_type="synthetic", pass_95=None)


def actual(key, exposed, control):
    """Directly intersect the original attended positions with the dated withdrawals."""
    n, severity = map(int, key.split("-"))
    raw, prior = placement_cases.system(n)
    event = placement_cases.incident(raw, prior, severity)
    require(digest(raw) == control["original"] and digest(event) == control["event"]
            and n == control["N"] and len(prior["assignments"]) == n, "Different dispatch evidence")
    calendar = _calendar(raw["calendar"])
    unavailable = set()
    for sec in raw["sections"]:
        sid = sec["id"]
        if sid not in prior["open"]:
            continue
        selected, = [v for v in sec["options"] if v["id"] == prior["open"][sid]]
        if not set(event["teachers"]).intersection(selected["teachers"]) and selected["room"] not in event["rooms"]:
            continue
        dated = _expand(raw["patterns"][selected["pattern"]], calendar)
        if any(day >= event["cutoff"] for day, _, _ in dated):
            unavailable.add(sid)
    people = {uid for uid, register in prior["assignments"].items()
              if any(not unavailable.isdisjoint(x["sections"]) for rows in register.values() for x in rows)}
    require(people == exposed and digest(sorted(people)) == control["impacts"], "Changed direct exposure")
    return dict(original=digest(prior), sections=digest(sorted(unavailable)), impacts=digest(sorted(people)))


def compare(projected, archived):
    """Recheck the unconditioned part of the original graph and each witness."""
    for k in ("N", "considered", "omitted", "edges", "requirements", "caps", "pass_95"):
        require(projected[k] == archived[k], "Graph inputs or capacities changed")
    for axis in ("count", "load"):
        old, new = archived["methods"][axis], projected["methods"][axis]
        require(new["proof"] == old["proof"] and new["max_assigned"] == old["max_assigned"]
                and new["limits"] == {k: old["limits"][k] for k in ("N", "global_loss", "overall_upper")},
                "Earlier matching or unconditioned coverage changed")


def analyze(key, history, previous):
    begin = monotonic()
    original = history["results"][key]
    doc, event, exposed, control = historical.prepare(key, previous)
    require(original["prior"] == control and original["proof"], "Missing previous verified control")
    audit = actual(key, exposed, control)
    fault = advance.Withdrawal.from_event(event)
    start = monotonic()
    result, could_reach, graph = advance.derive(doc, fault)
    stop = monotonic()
    require(stop-start <= advance.SECONDS, "Recovery limit timed out")
    require(exposed <= could_reach and len(exposed) == control["affected"], "Unexpected actual exposure")
    historical.verification(doc, event, None, graph)
    compare(graph, original["proof"])
    frozen = {}
    for axis, bound in result["conditions"].items():
        exact = advance.ceiling(control["N"], control["affected"], bound["L"])
        require(control["K"] <= bound["K_upper"] and not exact["intact_excluded"]
                and control["recovered"] <= exact["recovered_upper"], "Historical service exceeds an upper limit")
        frozen[axis] = exact
    return dict(**result, audit=audit, previous_control=control, previous_cut=digest(original["proof"]),
                fixed_exposure_upper=frozen), dict(preparation_s=start-begin, proof_s=stop-start,
                                                   independent_review_s=monotonic()-stop)


def controls():
    history = read(historical.ARCHIVE)
    historical.validate(history)
    return history, duty_study.historical(online_study.ARCHIVE)


def unit(path, key):
    reg = registration()
    require(read(path / "suite.json") == reg and key in historical.UNITS, "Different registration")
    host = dict(environment(), coordination_sha256=reg["source"])
    check_profile(host)
    start = datetime.now(timezone.utc).isoformat()
    outcome = timing = failure = None
    try:
        outcome, timing = analyze(key, *controls())
    except (Invalid, TimeoutError, TypeError, ValueError, KeyError, OSError, MemoryError) as exc:
        failure = dict(kind=type(exc).__name__, message="Unresolved proof, source or resource mismatch")
    peak = peak_mib()
    if not peak or peak > reg["memory_mib"]:
        outcome = None
        failure = dict(kind="resource_limit", message="Unresolved memory measurement")
    row = dict(started_utc=start, host=host, timing=timing, peak_mib=peak,
               result=outcome, failure=failure, pass_95=None)
    store(path / "records" / (key + ".json"), row)
    print(key, failure, timing, flush=True)


def validate(packet):
    reg = registration()
    require(packet["registration"] == reg and list(packet["results"]) == historical.UNITS and
            [c["name"] for c in packet["tiny"]] == list(advance_cases.MICRO) and
            packet["pass_95"] is None, "Changed experiment scope")
    for key, item in packet["results"].items():
        check_profile(item["host"])
        require(item["host"]["coordination_sha256"] == reg["source"] and item["pass_95"] is None,
                "Changed host or approval")
        result = item["result"]
        if result is None:
            require(item["failure"], "Unreported failed check")
            continue
        old = result["previous_control"]
        n, k = map(int, key.split("-"))
        u = result["coverage"]["U"]
        a = old["affected"]
        require(not item["failure"] and 0 < item["peak_mib"] <= reg["memory_mib"] and
                0 <= item["timing"]["proof_s"] <= reg["seconds"] and result["pass_95"] is None
                and old["N"] == result["coverage"]["N"] == n and old["exposure"] == k
                and result["audit"]["impacts"] == old["impacts"] and 0 < a <= u <= n
                and old["K"] == n - a + old["recovered"] and old["old_by_deadline"] <= old["recovered"],
                "Different original receipt, population or timing")
        for mode in ("count", "load"):
            upper = result["conditions"][mode]
            exact = result["fixed_exposure_upper"][mode]
            require(upper == advance.ceiling(n, u, upper["L"]) and
                    exact == advance.ceiling(n, a, upper["L"]) and old["K"] <= upper["K_upper"]
                    and not exact["intact_excluded"] and old["recovered"] <= exact["recovered_upper"],
                    "Inconsistent conditional upper bounds")


def run(path, operation):
    reg = registration()
    suite, miniature = path / "suite.json", path / "miniatures.json"
    if operation == "run" and not suite.exists():
        store(suite, reg)
    require(read(suite) == reg, "Source or predetermined group changed")
    if operation == "run" and not miniature.exists():
        store(miniature, advance_cases.exhaustive())
    subjects = {}
    for key in historical.UNITS:
        subject = path / "records" / (key + ".json")
        if not subject.exists():
            require(operation == "run", "Missing registered subject")
            cmd = [sys.executable, "-B", "-m", "university.coordination.advance_study",
                   "run", "--out", str(path), "--unit", key]
            subprocess.run(cmd, check=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        subjects[key] = read(subject)
    bundle = dict(registration=reg, tiny=read(miniature), results=subjects, pass_95=None)
    validate(bundle)
    return bundle


def replay(packet):
    validate(packet)
    require(advance_cases.exhaustive() == packet["tiny"], "Different prior or continuation check")
    sources = controls()
    for key, item in packet["results"].items():
        if item["result"] is None:
            print("No exclusion issued", key, item["failure"]["kind"], flush=True)
            continue
        restored, _ = analyze(key, *sources)
        require(restored == item["result"], "Different graph, prior, reach or loss ceiling")
        print("Reproduced", key, flush=True)
        gc.collect()


def _fraction(pair):
    return f"{pair[0]} / {pair[1]}" if pair else None


def table(packet):
    validate(packet)
    lines = [
        "# Would a different initial timetable prevent the shortfall?", "",
        "These are synthetic resource outages. Each alternative initial timetable must fully serve "
        "the original students and remain valid at the start of the event. Resources, cutoff and "
        "the people on the request ledger stay fixed. Every person unaffected by the outage keeps "
        "a complete registration. No approval, extra hours, extra classrooms or new staff are assumed.", "",
        "## Necessary conditions across initial timetables", "",
        "Let **U** count the union of people with any request or lock that could reach a class with "
        "one of the disrupted teachers or rooms after the cutoff. The calculation includes optional "
        "and alternative choices, aliases and unused positions. It ignores competing schedules. "
        "This makes U an upper bound on the number actually affected in any eligible timetable. "
        "The actual affected list remains fixed separately for each original receipt.", "",
        "Let **L** be a floor on distinct people who must be incomplete after the outage. The "
        "[capacity cut](FACULTY-CUTS.md) gives two floors. Count uses the maximum number of classes "
        "each qualified teacher may take. Load also considers contact minutes, daily and weekly "
        "limits. The loss calculation subtracts potential overlaps across required classes.", "",
        "For an initial enrollment of N complete people, let A of them be directly affected and "
        "let R of those recover. Protecting everyone else requires N − A + R complete people after "
        "the event. The cut allows at most N − L. Thus R ≤ A − L. For A > 0,",
        "", "    R / A ≤ 1 − L / A ≤ 1 − L / U", "",
        "A limit equal to 95% is inconclusive. A smaller upper limit rules out the recovery "
        "target under these assumptions. No rate applies at U = 0. If U < L, protection is itself "
        "impossible. The last column shows a necessary number of new losses among previously "
        "unaffected students if someone were to claim 95% recovery. Such losses are forbidden. "
        "The column gives no approval and no guarantee that even that trade could work.", "",
        "| Students | Withdrawal pairs | Bound | U | L | Maximum overall | Protected rate ceiling | "
        "95% excluded | Minimum forbidden losses for a 95% claim |",
        "| ---: | ---: | --- | ---: | ---: | ---: | ---: | --- | ---: |",
    ]

    def line(*values):
        lines.append("| " + " | ".join(str(x) if x is not None else "–" for x in values) + " |")

    for key, item in packet["results"].items():
        n, k = key.split("-")
        for mode in ("count", "load"):
            if item["result"] is None:
                line(n, k, mode, None, None, None, None, "unresolved", None)
                continue
            b = item["result"]["conditions"][mode]
            verdict = ("intact impossible" if b["intact_excluded"] else
                       ("no exposure" if not b["U"] else ("yes" if b["excludes_95"] else "undetermined")))
            line(n, k, mode, b["U"], b["L"], b["K_upper"], _fraction(b["fraction_upper"]), verdict,
                 b["minimum_intact_loss_for_95"])

    lines.extend(["", "## Original dispatch controls", "",
                  "Only this table uses the actual affected denominator of the archived timetable. "
                  "The offline entry comes from the verified allocation. The 20-second column retains "
                  "the original indexed service observation. A late witness never receives deadline credit. "
                  "The ceiling column uses the load cut conditioned on the original affected count.", "",
                  "| N | Pairs | Original affected | Original K | Verified offline | By 20 seconds | Fixed ceiling |",
                  "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for key, item in packet["results"].items():
        n, k = key.split("-")
        if item["result"] is None:
            line(n, k, *([None] * 5))
            continue
        control = item["result"]["previous_control"]
        line(n, k, control["affected"], control["K"], control["recovered"], control["old_by_deadline"],
             _fraction(item["result"]["fixed_exposure_upper"]["load"]["fraction_upper"]))
    lines.extend(["", "## Independent finite checks", "",
                  "Each micro system enumerates every candidate initial schedule. Every valid full "
                  "schedule is tested with its own physical dispatch and every continuation. "
                  "The unprotected and intact columns count valid continuations across those initial "
                  "schedules. A nonzero count in the first does not imply a protective response.", "",
                  "| Case | Initial trials | Full valid | Continuation trials | Valid | Intact |",
                  "| --- | ---: | ---: | ---: | ---: | ---: |"])
    for case in packet["tiny"]:
        trials = case["controls"]
        line(case["name"], case["attempts"], len(trials),
             *(sum(x[k] for x in trials) for k in ("continuations", "valid", "intact")))
    lines.extend(["", "The exclusion applies only to the listed outages, authorities and fully "
                  "served initial population. An incomplete starting allocation, a demand surge or "
                  "another event type requires its own analysis. No result establishes acceptance "
                  "at a real institution.", "",
                  "[Registration](advance-protocol.json) · [Results](advance-results.json) · "
                  "[Original service](ONLINE.md) · [Teaching bounds](DUTIES.md)", "",
                  "```sh", "python -m university.coordination.advance_study verify",
                  "python -m university.coordination.advance_study run --out tmp/dec27/coordination/new-advance",
                  "python -m university.coordination.advance_study export --out tmp/dec27/coordination/new-advance "
                  "--archive tmp/dec27/coordination/advance.json --table tmp/dec27/coordination/advance.md",
                  "python -m university.coordination.advance_study verify "
                  "--archive tmp/dec27/coordination/advance.json --table tmp/dec27/coordination/advance.md",
                  "```", ""])
    return "\n".join(lines)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("run", "export", "verify"))
    cli.add_argument("--out", type=Path)
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    cli.add_argument("--table", type=Path, default=TABLE)
    cli.add_argument("--unit", help=argparse.SUPPRESS)
    args = cli.parse_args()
    if args.operation == "verify":
        packet = read(args.archive)
        require(args.table.read_text("utf8") == table(packet), "Different report")
        replay(packet)
    elif not args.out:
        cli.error("--out is required")
    elif args.unit:
        require(args.operation == "run", "Single subject not in a registered run")
        unit(args.out, args.unit)
    else:
        packet = run(args.out, args.operation)
        if args.operation == "export":
            body = table(packet)
            store(args.archive, packet)
            with args.table.open("x", encoding="utf8", newline="\n") as stream:
                stream.write(body)
