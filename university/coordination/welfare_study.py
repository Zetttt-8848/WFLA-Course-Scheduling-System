"""Cohort-preserving comfort witnesses, control matching and raw daily replay."""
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
from ..campus.metrics import measure as workload
from ..campus.protocol import digest, freeze, SPEC
from ..campus.runner import environment, peak_mib
from ..campus.schema import Invalid
from ..campus.witness import unpack
from . import fresh_study, placement_cases as cases, placement_ledger, welfare, welfare_audit as check
from .oracle import require
from .placement_hosts import check_profile
from .study import read, store

HERE = Path(__file__).parent
ARCHIVE = HERE / "welfare-results.json"
TABLE = HERE / "WELFARE.md"
FILES = ("welfare-protocol.json", "welfare.py", "welfare_audit.py", "welfare_study.py")


def registration():
    return dict(id=welfare.VERSION, prior=digest(fresh_study.registration()),
                source=digest({name: (HERE / name).read_text("utf8") for name in FILES}),
                sizes=list(cases.SIZES), variants=list(welfare.VARIANTS), weights=SPEC["comfort"]["weights"],
                seed=SPEC["seeds"]["stress"], limits=SPEC["budgets"]["stress"],
                workers=1, pass_95=None, evidence_type="synthetic")


def coverage(control, m):
    """Read the entire former solution, keeping an unavailable control unavailable."""
    fresh_study.validate(control)
    record = next(x for x in control["results"] if x["N"] == m["N"])
    require(digest(m) == record["manifest"] and record["input_hash"] == m["input_hash"] and
            m["demand_hash"] == record["demand"], "Different coverage control")
    packed = placement_ledger.unpack(record)
    return unpack(packed["table"], m), dict(solver=record["solver"], K=record["result"]["K"],
                                            runtime_s=record["runtime_s"], checked=packed["checked_hash"])


def _score(doc, plan, original, before, name, candidate, proof):
    started = monotonic()
    verified = audit(doc, candidate)
    checked = monotonic()
    result = check.compare(doc, plan, original, before, name, candidate, verified, proof)
    done = monotonic()
    return result, dict(audit_s=checked - started, metrics_s=done - checked)


def run_case(doc, plan, m, control):
    profile = dict(environment(), coordination_sha256=registration()["source"])
    check_profile(profile)
    utc = datetime.now(timezone.utc).isoformat()
    start = monotonic()
    original = audit(doc, plan)
    require(original["valid"] and original["K"] == original["N"] == m["N"], "Invalid original timetable")
    before = workload(doc, original, daily=True)
    coverage_plan, paired = coverage(control, m)
    prepared = monotonic()
    failure = None
    try:
        options, proofs, costs = welfare.solve(doc, plan, original, seconds=m["limits"]["seconds"])
    except (Invalid, TimeoutError) as exc:
        options, proofs, costs = {}, {}, {}
        failure = dict(reason=str(exc), stop=type(exc).__name__)
    solved = monotonic()
    scores = {}
    for name in welfare.VARIANTS:
        edits = {}
        if name == "coverage":
            candidate = coverage_plan
        elif name == "reference":
            candidate = plan
        elif name in options:
            candidate = dict(plan, open=options[name])
            edits = {sid: key for sid, key in options[name].items() if key != plan["open"][sid]}
        else:
            candidate = None
        if candidate is None:
            scores[name] = dict(result=None, reason="missing_control" if name == "coverage" else "unproved")
            continue
        report, timing = _score(doc, plan, original, before, name, candidate, proofs.get(name))
        if name == "coverage":
            require(report["K"] == paired["K"] and report["full_audit"] == paired["checked"],
                    "Earlier control enrollment or physical decisions changed")
        timing["search_s"] = paired["runtime_s"] if name == "coverage" else costs.get(name, 0)
        timing["delivered_after_s"] = monotonic() - start
        scores[name] = dict(result=report, timing=timing, changes=edits)
        gc.collect()
    return dict(N=m["N"], manifest=digest(m), input=m["input_hash"], demand=m["demand_hash"],
                original=digest(plan), host=profile, started_utc=utc, preparation_s=prepared - start,
                joint_search_s=solved - prepared, coverage=paired, failure=failure, variants=scores,
                total_s=monotonic() - start, peak_mib=peak_mib(), pass_95=None)


def _match(actual, expected, identities):
    """Compare decoded personal files independently of zlib and host versions."""
    for role in check.ROLES:
        a = actual["people"][role].pop("profiles")
        b = expected["people"][role]["profiles"]
        require(a["digest"] == b["digest"] and
                check.restore_profiles(a, identities[role]) == check.restore_profiles(b, identities[role]),
                "Changed personal daily or term profile")
        actual["people"][role]["profiles"] = b
    require(actual == expected, "Different load, losses, roster or group result")


def replay_case(doc, plan, m, control, item):
    require(item["manifest"] == digest(m) and item["input"] == m["input_hash"] and
            item["demand"] == m["demand_hash"] and item["original"] == digest(plan), "Changed inputs")
    current, previous = coverage(control, m)
    require(item["coverage"] == previous, "Different historical result")
    identities = dict(student=sorted(plan["assignments"]), instructor=sorted(t["id"] for t in doc["teachers"]))
    original = audit(doc, plan)
    before = workload(doc, original, daily=True)
    if not item["failure"]:
        options, proofs, _ = welfare.solve(doc, plan, original, seconds=m["limits"]["seconds"])
    else:
        options, proofs = {}, {}
    for name, record in item["variants"].items():
        if name == "coverage":
            candidate = current
        elif name == "reference":
            candidate = plan
        elif name in options:
            changes = record["changes"]
            require(changes.keys() <= plan["open"].keys() and
                    all(value != plan["open"][sid] for sid, value in changes.items()), "Bad physical edit")
            candidate = dict(plan, open={**plan["open"], **changes})
            require(candidate["open"] == options[name], "Changed authorized choices")
        else:
            candidate = None
        if not candidate:
            require(record["result"] is None, "Unverified score on a missing control")
            continue
        actual, _ = _score(doc, plan, original, before, name, candidate, proofs.get(name))
        _match(actual, record["result"], identities)
        gc.collect()
    print("Independent profiles and schedules reproduced", item["N"], flush=True)


def validate(packet):
    reg = registration()
    require(reg == packet["registration"] and [x["N"] for x in packet["results"]] == reg["sizes"] and
            list(welfare.WEIGHTS.values()) == [tuple(x) for x in reg["weights"]], "Different study")
    for item in packet["results"]:
        check_profile(item["host"])
        require(list(item["variants"]) == reg["variants"] and item["pass_95"] is None and
                item["host"]["coordination_sha256"] == reg["source"], "Missing condition")
        for name, row in item["variants"].items():
            r = row["result"]
            if r is None:
                require((name == "coverage" and item["coverage"]["K"] is None) or
                        (name not in ("coverage", "reference") and item["failure"]), "Hidden alternative")
                continue
            require(name == r["name"] and r["N"] == item["N"] and 0 <= r["K"] <= r["N"] and
                    r["hard_violations"] == 0 and r["pass_95"] is None, "Incorrect service record")
            if name != "coverage":
                require(r["K"] == r["N"] and not r["assignments_changed"] and
                        not r["paired"]["lost"] and not r["paired"]["mandatory_losses"] and
                        not r["paired"]["both_primary_improved"] and
                        r["room_clock_edits"] == len(row["changes"]), "Changed commitment or intensity claim")
            if name in ("reference", "protected", "cycle"):
                require(all(not harm["unique"] for harm in r["harm"].values()), "Unreported welfare loss")
            require(all(value >= 0 for value in row["timing"].values()) and
                    row["timing"]["delivered_after_s"] <= item["total_s"], "Invalid timing")


def run(path, control, op):
    reg = registration()
    config = path / "suite.json"
    if op == "run" and not config.exists():
        store(config, reg)
    require(read(config) == reg, "Changed welfare source or protocol")
    records = []
    for n in cases.SIZES:
        entry = path / "records" / f"{n}.json"
        if not entry.exists():
            require(op == "run", "Missing timetable comparison")
            invocation = [sys.executable, "-B", "-m", "university.coordination.welfare_study", "run",
                          "--out", str(path), "--previous", str(control), "--unit", str(n)]
            subprocess.run(invocation, check=True,
                           creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        records.append(read(entry))
    packet = dict(registration=reg, results=records)
    validate(packet)
    return packet


def unit(path, control_path, n):
    require(n in cases.SIZES and read(path / "suite.json") == registration(), "Unregistered study")
    d, p = cases.system(n)
    m = freeze(d, variant="stress")
    ticket = path / "manifests" / f"{n}.json"
    if not ticket.exists():
        store(ticket, m)
    require(read(ticket) == m, "Different manifest")
    item = run_case(d, p, m, read(control_path))
    store(path / "records" / f"{n}.json", item)
    print(n, item["failure"], "solver", round(item["joint_search_s"], 3),
          "seconds", round(item["total_s"], 3), "peak", item["peak_mib"], flush=True)


def replay(packet, control):
    validate(packet)
    for item in packet["results"]:
        d, p = cases.system(item["N"])
        m = freeze(d, variant="stress")
        replay_case(d, p, m, control, item)
        del d, p
        gc.collect()


def table(packet):
    validate(packet)
    lines = [
        "# What changes when two demanding classes share a day?", "",
        "Synthetic, fixed-enrollment study. The protected solution must keep every student's course "
        "and every teaching assignment. It may not worsen any individually guarded measure. "
        "Strict comfort improvement requires lower student and instructor peak P95 on both the whole "
        "and common active populations. Ordinal intensity is a synthetic proxy. No formal campus result "
        "can be inferred from this exercise.", "",
        "The core and linked lecture have the same seven teaching dates at all authorized times. "
        "Their intensity-minute peaks therefore do not change. Moving the core earlier can create "
        "early classes. Delaying the lecture can create gaps over 90 minutes after walking. "
        "The individual lower-bound check enumerates every calendar choice in an optimistic relaxation "
        "while protecting just the person's original early and long-gap counts. A matching baseline "
        "then rules out a strict decrease of adjacent high pairs under the larger protection set.", "",
        "## Full roster and person-level harms", "",
        "The original schedule is the reference. Coverage is the earlier fresh solve on the same input. "
        "Only the protected plan is the default. The other weights are prepublication sensitivity checks. "
        "Cycle tests four-way exchanges of occupied core rooms without changing clocks. "
        "A person is counted once per role if any guarded metric deteriorates.", "",
        "| N | Variant | K | Edits | Student peak P95 | Teacher peak P95 | Adjacent high pairs | "
        "Early classes | Long gaps | Students worse | Instructors worse | Both primary improved |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]

    def line(*values):
        def fmt(value):
            if value is None:
                return "–"
            if isinstance(value, bool):
                return "yes" if value else "no"
            if isinstance(value, float):
                return f"{value:.3f}"
            return str(value)
        lines.append("| " + " | ".join(map(fmt, values)) + " |")

    for item in packet["results"]:
        for name, row in item["variants"].items():
            r = row["result"]
            if not r:
                line(item["N"], name, *([None] * 10))
                continue
            students = r["people"]["student"]["all"]
            staff = r["people"]["instructor"]["all"]
            line(r["N"], name, r["K"], r["room_clock_edits"], students["peak"]["p95"], staff["peak"]["p95"],
                 students["adjacent_high"]["total"], students["early"]["total"], students["long_gaps"]["total"],
                 r["harm"]["student"]["unique"], r["harm"]["instructor"]["unique"],
                 r["paired"]["both_primary_improved"])
    lines.extend([
        "", "Adjacent pairs, early classes and long gaps count student occurrences across actual dates. "
        "Every weighted solution minimizes a role-average index with illustrative costs of 5 per high "
        "adjacency, 3 per early class and 4 per long gap. Equal, student and instructor use respective "
        "weights of 1 to 1, 2 to 1 and 1 to 2. A lower index does not establish better welfare.", "",
        "## Paired changes among common active participants", "",
        "The table shows student changes in adjacent high pairs per person and teacher early-class "
        "changes. Raw records include every other measured dimension, common and total role distributions, "
        "daily workload profiles, the worst overlapping groups and all dates. Homework, grading and "
        "preparation minutes, continuous preparation windows and preference rates are unknown.", "",
        "| N | Variant | Common students | Mean Δ | Median Δ | P90 Δ | P95 Δ | Adjacent improved | "
        "Early worse | Long gaps worse | Active faculty / total | Faculty early worse |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |",
    ])
    for item in packet["results"]:
        for name, row in item["variants"].items():
            r = row["result"]
            if not r:
                line(item["N"], name, *([None] * 10))
                continue
            students, instructors = [r["paired"][role] for role in check.ROLES]
            a = students["paired"]
            adj = a["adjacent_high"]
            x = adj["difference"]
            line(item["N"], name, students["common"], x["mean"], x["median"], x["p90"], x["p95"],
                 adj["improved"], a["early"]["worse"], a["long_gaps"]["worse"],
                 f"{instructors['common']} / {r['people']['instructor']['total']}",
                 instructors["paired"]["early"]["worse"])
    lines.extend(["", "## Search and verification", "",
                  "The memory limit is 1,152 MiB per process. Total time includes all seven comparisons "
                  "and complete independent audits. Search covers shared preparation and every joint "
                  "retiming or exchange. Each variant retains its own timing profile in the archive.", "",
                  "| N | Search s | All comparisons s | Peak MiB | Within memory | Four-room cycles | "
                  "Blocked single moves | Protected lower bound |",
                  "| ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |"])
    for item in packet["results"]:
        cycle = item["variants"]["cycle"]["result"]
        guard = item["variants"]["protected"]["result"]
        line(item["N"], item["joint_search_s"], item["total_s"], item["peak_mib"],
             bool(item["peak_mib"] and item["peak_mib"] <= packet["registration"]["limits"]["memory_mib"]),
             cycle["certificate"]["cycles"] if cycle else None,
             cycle["certificate"]["individually_blocked"] if cycle else None,
             guard["certificate"]["role"]["student"]["adjacent_floor"] if guard else None)
    lines.extend(["", "[Protocol](welfare-protocol.json) · [Records](welfare-results.json) · "
                  "[Coverage control](FRESH.md) · [Reproduction](README.md)", ""])
    return "\n".join(lines)


def rows():
    data = read(ARCHIVE)
    validate(data)
    limits = data["registration"]["limits"]
    for item in data["results"]:
        for name, row in item["variants"].items():
            r = row["result"] or {}
            role = r.get("people", {})
            timing = row.get("timing", {})
            within = bool(item["peak_mib"] and 0 < item["peak_mib"] <= limits["memory_mib"] and
                          timing.get("search_s", 0) <= limits["seconds"])
            status = "observed_only" if within else "budget_exceeded"
            yield dict(school_id="dated-enrollment.example", term="2026-fall",
                       scenario_id=f"welfare_{item['N']}", run_id=welfare.VERSION + "." + name,
                       evidence_type="synthetic", N=item["N"], K=r.get("K"),
                       hard_violations=r.get("hard_violations"), pass_95=None, runtime_s=timing.get("search_s"),
                       student_load_p95=role["student"]["all"]["peak"]["p95"] if role else None,
                       instructor_load_p95=role["instructor"]["all"]["peak"]["p95"] if role else None,
                       status=status if r else "not_evaluable", blocker="synthetic_welfare_only",
                       coverage=dict(harm=r.get("harm"), edits=r.get("room_clock_edits"),
                                     both_primary=r.get("paired", {}).get("both_primary_improved"),
                                     timing=timing, peak_mib=item["peak_mib"], failure=item["failure"]),
                       artifact_path="university/coordination/welfare-results.json")


progress_rows = rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("run", "export", "verify"))
    cli.add_argument("--out", type=Path)
    cli.add_argument("--previous", type=Path, default=fresh_study.ARCHIVE)
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    cli.add_argument("--table", type=Path, default=TABLE)
    cli.add_argument("--unit", type=int, help=argparse.SUPPRESS)
    args = cli.parse_args()
    if args.operation == "verify":
        archive = read(args.archive)
        require(table(archive) == args.table.read_text("utf8"), "Different welfare table")
        replay(archive, read(args.previous))
    elif not args.out:
        cli.error("--out is required")
    elif args.unit is not None:
        require(args.operation == "run", "A single subject needs a registered trial")
        unit(args.out, args.previous, args.unit)
    else:
        archive = run(args.out, args.previous, args.operation)
        if args.operation == "export":
            body = table(archive)
            store(args.archive, archive)
            with args.table.open("x", encoding="utf8", newline="\n") as stream:
                stream.write(body)
