"""Serial resource-component trials using the complete original blind enrollment matrix."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import gc
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic

from ..campus.protocol import digest
from ..campus.runner import peak_mib
from ..campus.witness import compact, unpack
from . import connected_offerings as method, connected_offerings_audit as graph_check
from . import new_offerings_study as earlier
from .oracle import require
from .placement_hosts import check_profile
from .study import read, store

HERE = Path(__file__).parent
ARCHIVE = HERE / "connected-offerings-results.json"
TABLE = HERE / "CONNECTED-OFFERINGS.md"
FILES = ("connected-offerings-protocol.json", "connected_offerings.py",
         "connected_offerings_audit.py", "connected_offerings_study.py")


def registration():
    root = earlier.registration()
    return dict(root, id=method.ID, parent=digest(root),
                source=digest({file: (HERE / file).read_text("utf8") for file in FILES}))


def setup(n):
    original, blind, m, correspondence = earlier.setup(n, read(earlier.fresh_study.ARCHIVE))
    control = read(earlier.ARCHIVE)
    earlier.validate(control)
    prior, = [r for r in control["results"] if r["N"] == n]
    require(prior["comparison"] == correspondence and prior["input_hash"] == m["input_hash"] and
            prior["demand"] == m["demand_hash"] and prior["manifest"] == digest(m),
            "The blind input, demand or controls changed")
    history = dict(K=prior["result"]["K"], status=prior["solver"], route=prior["route"],
                   proposal=prior["proposal"]["status"], runtime_s=prior["runtime_s"], total_s=prior["total_s"],
                   digest=digest(prior), pass_95=None)
    return original, blind, m, history


def run_case(original, blind, m):
    bundle = method.execute(blind, variant="stress", manifest=m)
    raw = bundle["solver"]
    start = monotonic()
    restored = earlier.check.dual(original, raw["plan"], bundle["audit"])
    extra = monotonic() - start
    record = compact(bundle)
    record.update(checked=digest(bundle["audit"]), certificate=bundle["proof"])
    profile = dict(bundle["environment"], coordination_sha256=registration()["source"])
    check_profile(profile)
    return dict(N=m["N"], input_hash=m["input_hash"], demand=m["demand_hash"], manifest=digest(m),
                started_utc=bundle["started_utc"], host=profile, result=bundle["summary"],
                solver=raw["status"], route=raw["route"], proposal=raw["proposal"],
                proof=earlier.placement_ledger.pack(record), certificate=bundle["proof"], original=restored,
                runtime_s=raw["runtime_s"], audit_s=bundle["audit_s"], manifest_s=bundle["manifest_s"],
                total_s=bundle["total_s"], original_audit_s=extra, peak_mib=peak_mib(), pass_95=None)


def validate(packet):
    reg = registration()
    micro = packet["micro"]
    require(packet["registration"] == reg and [r["N"] for r in packet["results"]] == reg["sizes"] and
            [x["name"] for x in micro["exhaustive"]] == list(earlier.check.fresh_audit.TINY + earlier.check.EXTRA) and
            [x["name"] for x in micro["structural"]] == list(graph_check.STRUCTURES),
            "Different offer matrix or graph coverage")
    for item in packet["results"]:
        check_profile(item["host"])
        summary = item["result"]
        data = earlier.placement_ledger.unpack(item)
        log = data["log"]
        require(item["host"]["coordination_sha256"] == reg["source"] and
                item["pass_95"] is None and summary["pass_95"] is None and item["N"] == summary["N"] and
                data["input_hash"] == item["input_hash"] and data["manifest_hash"] == item["manifest"] and
                data["roster_hash"] == item["demand"] and data["certificate"] == item["certificate"] and
                data["started_utc"] == item["started_utc"] and data["audit_s"] == item["audit_s"] and
                log["proposal"] == item["proposal"] and log["status"] == item["solver"] and
                log["route"] == item["route"] and log["runtime_s"] == item["runtime_s"] and
                all(log[k] == v for k, v in reg["limits"].items()) and log["seed"] == reg["seed"] and
                item["total_s"] >= item["runtime_s"] + item["audit_s"] + item["manifest_s"] - .00001 and
                log["proposal"]["budget_s"] == reg["tentative_seconds"] and
                log["proposal"]["elapsed_s"] <= log["runtime_s"], "Missing control or timing")
        graph = log["proposal"]["details"].get("components")
        if graph:
            require(graph["budget_s"] == reg["physical_seconds"] and
                    graph["retained"] + graph["deferred"] == graph["eligible"] and
                    graph["before"]["count"] <= graph["after"]["count"] and
                    graph["after"]["largest"] <= graph["before"]["largest"], "Wrong resource partition")
        if item["route"] == "joint":
            p = log["proposal"]
            require(p["restoration"]["input"] == item["input_hash"] and
                    p["restoration"]["available"] == p["original_options"], "Missing recovery of original offers")
        if summary["K"] is None:
            require(item["original"] is None and log["status"] not in ("FEASIBLE", "OPTIMAL"),
                    "Missing full schedule")
        else:
            require(item["original"]["verified"] and item["original"]["complete"] == data["checked"] and
                    item["original"]["outcomes"] == data["outcomes_hash"] and summary["hard_violations"] == 0,
                    "The two audits differ")
        if item["route"] == "constructed":
            require(graph and graph["completed"] == graph["after"]["count"] and item["certificate"] and
                    summary["K"] == summary["N"] and summary["groups_below"] == 0 and
                    summary["required_met"] == summary["required"] and
                    summary["first_choices"] == summary["choice_total"], "Incomplete final assignment")


def unit(path, n):
    require(n in earlier.SIZES and read(path / "suite.json") == registration(), "Unknown comparison subject")
    begin = monotonic()
    original, blind, m, prior = setup(n)
    file = path / "manifests" / f"{n}.json"
    if not file.exists():
        store(file, m)
    require(read(file) == m, "Manifest changed")
    prep = monotonic() - begin
    item = run_case(original, blind, m)
    item.update(previous=prior, preparation_s=prep)
    store(path / "records" / f"{n}.json", item)
    print(n, item["solver"], item["route"], item["result"]["K"], item["runtime_s"], flush=True)


def run(path, op):
    reg = registration()
    register = path / "suite.json"
    if op == "run" and not register.exists():
        store(register, reg)
    require(read(register) == reg, "Changed source or registration")
    micro = path / "checks.json"
    if op == "run" and not micro.exists():
        store(micro, graph_check.checks())
    results = []
    for n in reg["sizes"]:
        part = path / "records" / f"{n}.json"
        if not part.exists():
            require(op == "run", "Missing registered result")
            command = [sys.executable, "-B", "-m", "university.coordination.connected_offerings_study",
                       "run", "--out", str(path), "--unit", str(n)]
            subprocess.run(command, check=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        results.append(read(part))
    packet = dict(registration=reg, micro=read(micro), results=results)
    validate(packet)
    return packet


def replay_case(item):
    original, doc, m, previous = setup(item["N"])
    require(previous == item["previous"] and digest(m) == item["manifest"], "Historical control changed")
    packed = earlier.placement_ledger.unpack(item)
    candidate = unpack(packed["table"], m)
    raw = dict(packed["log"], plan=candidate)
    graph_check.verify_graph(doc, raw)
    checked, summary, bound = method.review(doc, m, raw)
    require(bound == item["certificate"] and summary == item["result"] and digest(checked) == packed["checked"] and
            earlier.check.dual(original, candidate, checked) == item["original"], "Changed audit or complete roster")


def replay(packet):
    validate(packet)
    observed = graph_check.checks()
    for family in observed:
        for a, b in zip(observed[family], packet["micro"][family], strict=True):
            require(all(a.get(k) == b.get(k) for k in ("name", "graph", "trials", "valid", "K", "verified")),
                    "Different small example or graph")
    for item in packet["results"]:
        replay_case(item)
        print("Reproduced graph and full schedule checks for", item["N"], flush=True)
        gc.collect()


def table(packet):
    validate(packet)
    out = [
        "# Timetabling by connected resources", "",
        "**Synthetic development only.** The previous no-hint solver ran out of time at 50,000 students. "
        "The same four input documents and budgets return here. No earlier timetable or student allocation "
        "enters the search. Applications at actual schools need separate review.", "",
        "Classes belong together when they share a potential teacher, room, course, seat pool or mandatory "
        "student pairing. During proposal construction alone, a highly shared appointment can wait if "
        "the same section has a local alternative with identical seat supply, contact minutes, dated meetings, "
        "building, campus and equipment. Locked positions and instructors with minimum contractual duties "
        "are protected. The method never defers a class or deletes a student.", "",
        "| N | Original options eligible | Shared teachers | Shared rooms | Threshold | Deferred | "
        "Components before | Largest before | Components after | Largest after | Solved blocks |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    def line(*fields):
        def show(v):
            if v is None:
                return "–"
            if isinstance(v, bool):
                return "yes" if v else "no"
            return f"{v:.3f}" if isinstance(v, float) else str(v)
        out.append("| " + " | ".join(map(show, fields)) + " |")

    for r in packet["results"]:
        g = r["proposal"]["details"].get("components", {})
        line(r["N"], *(g.get(k) for k in ("eligible", "shared_staff", "shared_rooms", "threshold", "deferred")),
             *(g.get(axis, {}).get(k) for axis in ("before", "after") for k in ("count", "largest")),
             g.get("completed"))
    out.extend(["", "All blocks share 20 seconds of physical optimization. Proposal construction and full "
                "enrollment share 90 seconds of the 120-second solve budget. A failed proposal restores "
                "all eligible positions to the joint solver for the remaining time. The archive includes "
                "component sizes, timed work on each attempted block, option identities by digest and "
                "fallback records.", "",
                "## Whole-campus review", "",
                "A constructive certificate requires every first choice, complete service for each person, "
                "and the independent minimum number of classes and seats. The final enrollment model and "
                "independent audit are global. The original, unmodified document is also checked. An empty "
                "entry means no verified timetable or an inapplicable operation. UNKNOWN leaves feasibility open.", "",
                "| N | Previous status | Previous K | Proposal | Route | Restored options | Status | K | First choices | "
                "Classes | Hard violations | Both audits |", "| ---: | --- | ---: | --- | --- | ---: | --- | ---: | "
                "---: | ---: | ---: | --- |"])
    for r in packet["results"]:
        p, s = r["proposal"], r["result"]
        line(r["N"], r["previous"]["status"], r["previous"]["K"], p["status"], r["route"],
             (p["restoration"] or {}).get("deferred_restored"), r["solver"], s["K"], s.get("first_choices"),
             s.get("open_count"), s["hard_violations"], (r["original"] or {}).get("verified"))
    out.extend(["", "## Runtimes", "",
                "The table separates preparation, physical search, proposal, full solve, independent audit, "
                "delivery and original-document audit. Durations are in seconds and include any contractual "
                "limit overrun the host observed. The optimization budget applies to the solve. The other "
                "durations are shown separately. Single observations on a shared host do not establish "
                "a general speedup.", "",
                "| N | Preparation | Physical search | Proposal | Full solver | First audit | "
                "Delivery | Original audit | Peak MiB | Search within 20 s | Solver within 120 s | Within 1152 MiB |",
                "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |"])
    for r in packet["results"]:
        search = r["proposal"]["details"].get("components", {}).get("search_s", 0)
        line(r["N"], r["preparation_s"], search, r["proposal"]["elapsed_s"], r["runtime_s"],
             r["audit_s"], r["total_s"], r["original_audit_s"], r["peak_mib"], search <= 20,
             r["runtime_s"] <= 120, r["peak_mib"] is not None and 0 < r["peak_mib"] <= 1152)
    micro = packet["micro"]
    out.extend(["", "## When splitting fails", "",
                "The restore exercise has two classes competing for one local room. Releasing the shared "
                "room is essential. The global recovery is a safety check against mistaking a blocked "
                "proposal for campus infeasibility. Resource-sharing challenges below use 16 required "
                "classes and independent full-service bounds. An additional "
                f"{len(micro['exhaustive'])} miniature systems cover "
                f"{sum(x['trials'] for x in micro['exhaustive'])} completely enumerated timetables and rosters.",
                "", "| Exercise | Deferred | Blocks | Largest | Proposal | Final route | K |",
                "| --- | ---: | ---: | ---: | --- | --- | ---: |"])
    for row in micro["structural"]:
        g = row["graph"]
        line(row["name"], g["deferred"], g["after"]["count"], g["after"]["largest"],
             row["proposal"], row["route"], row["K"])
    out.extend(["", "[Protocol](connected-offerings-protocol.json) · [Certificates](connected-offerings-results.json) "
                "· [Original blind attempt](NEW-OFFERINGS.md)", "", "```sh",
                "python -m university.coordination.connected_offerings_study verify",
                "python -m university.coordination.connected_offerings_study run --out tmp/dec27/coordination/new-components",
                "python -m university.coordination.connected_offerings_study export --out tmp/dec27/coordination/new-components "
                "--archive tmp/dec27/coordination/components.json --table tmp/dec27/coordination/components.md",
                "python -m university.coordination.connected_offerings_study verify --archive "
                "tmp/dec27/coordination/components.json --table tmp/dec27/coordination/components.md",
                "```", ""])
    return "\n".join(out)


def rows():
    packet = read(ARCHIVE)
    validate(packet)
    for r in packet["results"]:
        s = r["result"]
        yield dict(school_id="dated-enrollment.example", term="2026-fall",
                   scenario_id=f"no_map_{r['N']}", run_id=method.ID, evidence_type="synthetic",
                   N=s["N"], K=s["K"], hard_violations=s["hard_violations"], pass_95=None,
                   runtime_s=r["runtime_s"], status=s["status"],
                   coverage=dict(method=r["route"], solver=r["solver"], proposal=r["proposal"]["status"],
                                 graph=r["proposal"]["details"].get("components"), previous=r["previous"],
                                 audit_s=r["audit_s"], total_s=r["total_s"], peak_mib=r["peak_mib"]),
                   blocker="synthetic_timetable_only",
                   artifact_path="university/coordination/connected-offerings-results.json")


progress_rows = rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("run", "export", "verify"))
    cli.add_argument("--out", type=Path)
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    cli.add_argument("--table", type=Path, default=TABLE)
    cli.add_argument("--unit", type=int, help=argparse.SUPPRESS)
    args = cli.parse_args()
    if args.operation == "verify":
        data = read(args.archive)
        require(args.table.read_text("utf8") == table(data), "Different report")
        replay(data)
    elif not args.out:
        cli.error("--out is required")
    elif args.unit:
        require(args.operation == "run", "Unregistered unit")
        unit(args.out, args.unit)
    else:
        data = run(args.out, args.operation)
        if args.operation == "export":
            body = table(data)
            store(args.archive, data)
            with args.table.open("x", encoding="utf8", newline="\n") as stream:
                stream.write(body)
