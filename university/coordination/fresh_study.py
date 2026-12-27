"""Replayable paired comparison against the previous, unchanged fresh instances."""
from __future__ import annotations

import argparse
import gc
import os
from pathlib import Path
import subprocess
import sys

from ..campus.protocol import digest, freeze, SPEC
from ..campus.witness import compact, unpack
from . import fresh, fresh_audit, placement_ledger, placement_study as previous
from .oracle import require
from .placement_hosts import check_profile
from .study import read, store

HERE = Path(__file__).parent
ARCHIVE = HERE / "fresh-results.json"
TABLE = HERE / "FRESH.md"
FILES = ("fresh-protocol.json", "fresh.py", "fresh_audit.py", "fresh_study.py")
SIZES = previous.cases.SIZES


def registration():
    return dict(id=fresh.VERSION, parent=digest(previous.registration()),
                source=digest({k: (HERE / k).read_text("utf8") for k in FILES}),
                sizes=list(SIZES), examples=list(fresh_audit.TINY), workers=1,
                limits=SPEC["budgets"]["stress"], seed=SPEC["seeds"]["stress"], max_routes=120000,
                evidence_type="synthetic", pass_95=None)


def compare(reference, n, m):
    """Match exact earlier inputs without using a previous student allocation."""
    placement_ledger.validate(reference)
    require(reference["registration"] == previous.registration(), "Old placement inputs changed")
    controls = {}
    for item in reference["results"]:
        h, s = item["info"], item["result"]
        if h["name"] != f"multi-{n}-0":
            continue
        require(h["N"] == m["N"] == n and h["input"] == digest(m) and h["demand"] == m["demand_hash"]
                and h["prior"] == digest(None) and h["incident"] == digest(None) and h["category"] == "synthetic"
                and h["pass_95"] is None and h["budget"] == m["limits"] and h["seed"] == m["seed"],
                "Historical control differs")
        controls[h["method"]] = {k: s.get(k) for k in ("K", "solver", "runtime_s", "submitted_s",
                                                     "stop_reason", "flow_arcs", "hard_violations")}
    require(list(controls) == list(previous.api.METHODS), "Missing earlier control")
    return controls


def prepare(doc, m):
    """No reference solution, old assignment or earlier solver result enters this call."""
    result = fresh.execute(doc, manifest=m, variant=m["variant"])
    raw = result["solver"]
    data = compact(result)
    data["checked_hash"] = digest(result["audit"])
    data["proof"] = result["proof"]
    host = dict(result["environment"], coordination_sha256=registration()["source"])
    check_profile(host)
    record = dict(N=m["N"], input_hash=m["input_hash"], manifest=digest(m), demand=m["demand_hash"],
                  started_utc=result["started_utc"], environment=host, result=data["summary"],
                  proof=placement_ledger.pack(data), total_s=result["total_s"], audit_s=result["audit_s"],
                  manifest_s=result["manifest_s"], peak_mib=result["peak_mib"], route=raw["route"],
                  template=raw["template"]["status"], solver=raw["status"], runtime_s=raw["runtime_s"],
                  candidate_s=raw["candidate_s"], arcs=raw.get("flow_arcs"), certificate=result["proof"],
                  pass_95=None)
    return record


def replay_case(doc, m, item):
    data = placement_ledger.unpack(item)
    require(m["N"] == item["N"] and digest(m) == data["manifest_hash"] == item["manifest"] and
            m["input_hash"] == item["input_hash"] == data["input_hash"] and
            m["demand_hash"] == item["demand"] == data["roster_hash"] and m["variant"] == data["variant"],
            "Invalid frozen manifest")
    raw = dict(data["log"], plan=unpack(data["table"], m))
    require(raw["seed"] == m["seed"] and all(raw[k] == v for k, v in m["limits"].items()) and
            raw["template"]["budget_s"] == m["limits"]["seconds"] / 2 and
            raw["template"]["elapsed_s"] <= raw["runtime_s"] and
            item["total_s"] >= item["runtime_s"] + item["audit_s"] + item["manifest_s"] - .00001,
            "Unregistered profile or timing")
    if raw["route"] == "joint":
        require(raw["fallback_budget_s"] + raw["template"]["elapsed_s"] <= raw["seconds"] + .00001,
                "Exceeded the registered fallback budget")
    require(raw["route"] == item["route"] and raw["template"]["status"] == item["template"] and
            raw["status"] == item["solver"] and raw["runtime_s"] == item["runtime_s"] and
            raw["candidate_s"] == item["candidate_s"] and raw.get("flow_arcs") == item["arcs"] and
            data["started_utc"] == item["started_utc"] and item["audit_s"] == data["audit_s"],
            "Different solver record")
    checked, summary, proof = fresh.review(doc, m, raw)
    require(proof == data["proof"] == item["certificate"] and digest(checked) == data["checked_hash"] and
            summary == item["result"] and digest(checked["outcomes"] if checked else None) == data["outcomes_hash"],
            "Fresh independent replay disagrees")


def validate(packet):
    require(packet["registration"] == registration() and
            [row["name"] for row in packet["micro"]] == list(fresh_audit.TINY) and
            [item["N"] for item in packet["results"]] == list(SIZES), "Changed fresh population")
    for row in packet["results"]:
        check_profile(row["environment"])
        require(row["environment"]["coordination_sha256"] == packet["registration"]["source"] and
                row["N"] == row["result"]["N"] and row["pass_95"] is row["result"]["pass_95"] is None and
                list(row["controls"]) == list(previous.api.METHODS), "Invalid provenance or control")
        s = row["result"]
        require(s["K"] is None or (0 <= s["K"] <= row["N"] and s["hard_violations"] == 0),
                "Invalid full enrollment count")


def display(item):
    print(item["N"], item["route"], item["solver"], item["result"]["K"],
          "solver", f"{item['runtime_s']:.3f}", "review", f"{item['audit_s']:.3f}",
          "total", f"{item['total_s']:.3f}", "peak MiB", item["peak_mib"], flush=True)


def replay(packet, control):
    validate(packet)
    require(fresh_audit.microchecks() == packet["micro"], "Different exhaustive result")
    for item in packet["results"]:
        n = item["N"]
        doc = previous.synthetic(n, 0).doc
        m = freeze(doc, variant="stress")
        require(item["controls"] == compare(control, n, m), "Earlier control record differs")
        replay_case(doc, m, item)
        display(item)
        del doc, m
        gc.collect()


def run(folder, previous_path, op):
    path = folder / "suite.json"
    reg = registration()
    if op == "run" and not path.exists():
        store(path, reg)
    require(read(path) == reg, "Changed sources or case matrix")
    micro = folder / "tiny.json"
    if op == "run" and not micro.exists():
        store(micro, fresh_audit.microchecks())
    records = []
    for n in SIZES:
        path = folder / "records" / f"{n}.json"
        if not path.exists():
            require(op == "run", "Missing registered result")
            command = [sys.executable, "-B", "-m", "university.coordination.fresh_study", "run",
                       "--out", str(folder), "--previous", str(previous_path), "--unit", str(n)]
            subprocess.run(command, check=True,
                           creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        records.append(read(path))
    packet = dict(registration=reg, micro=read(micro), results=records)
    validate(packet)
    return packet


def measure(folder, previous_path, n):
    require(n in SIZES and read(folder / "suite.json") == registration(), "Unregistered case")
    doc = previous.synthetic(n, 0).doc
    m = freeze(doc, variant="stress")
    controls = compare(read(previous_path), n, m)
    ticket = folder / "manifests" / f"{n}.json"
    if not ticket.exists():
        store(ticket, m)
    require(read(ticket) == m, "Different demand")
    item = prepare(doc, m)
    item["controls"] = controls
    store(folder / "records" / f"{n}.json", item)
    replay_case(doc, m, item)
    display(item)


def table(packet):
    validate(packet)
    out = [
        "# Starting from teaching positions alone", "",
        "Fresh synthetic enrollment in four systems. The solver receives subjects, physical options, "
        "the tentative room and faculty map and every student's requests. No prior student assignment "
        "enters the new solve. Every row reuses the earlier input, calendar and authorized resources. "
        "Earlier controls are preserved observations, so no paired timing inference is made.", "",
        "An exact full-service certificate requires complete assignment for every person and every "
        "first-choice request, plus a match to lower bounds on sections and residual seat supply. "
        "The certificate covers these objectives only. It does not establish optimal comfort or "
        "institutional acceptance. A template failure triggers joint optimization on the remaining budget.", "",
        "| Students | K direct | K shared | K new | New status | Chosen route | First choices | "
        "Open sections | Offered seats | Teachers | Violations |",
        "| ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]

    def line(*values):
        def show(x):
            if x is None:
                return "–"
            return f"{x:.3f}" if isinstance(x, float) else str(x)
        out.append("| " + " | ".join(map(show, values)) + " |")

    for item in packet["results"]:
        x, y = item["controls"].values()
        s, proof = item["result"], item["certificate"] or {}
        line(item["N"], x["K"], y["K"], s["K"], item["solver"], item["route"], s.get("first_choices"),
             s.get("open_count"), proof.get("offered"), s.get("teachers_used"), s["hard_violations"])
    out.extend(["", "## Search and verification cost", "",
                "Solver time excludes the independent audit. The new end-to-end observation includes "
                "manifest construction, solving and review. A dash indicates a missing witness or metric. "
                "An earlier UNKNOWN result cannot establish infeasibility.", "",
                "| N | Direct status | Shared status | Direct s | Shared s | New solver s | "
                "New audit s | New total s | Peak MiB | New flow arcs |",
                "| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for item in packet["results"]:
        x, y = item["controls"].values()
        line(item["N"], x["solver"], y["solver"], x["runtime_s"], y["runtime_s"],
             item["runtime_s"], item["audit_s"], item["total_s"], item["peak_mib"], item["arcs"])
    out.extend(["", "## Exhaustive counterexamples", "",
                "Each exercise has three students. The restricted check holds tentative positions fixed. "
                "When that physical arrangement admits no valid timetable, the restricted count is undefined "
                "even for an empty roster. The unrestricted check retains every institutional lock.", "",
                "| Example | Trials | Valid | Valid fixed | K fixed | K unrestricted | K returned | "
                "Template result | Rooms changed | Staff changed |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |"])
    for row in packet["micro"]:
        line(row["name"], row["trials"], row["valid"], row["restricted_valid"],
             row["restricted_K"], row["unrestricted_K"], row["K"], row["template_status"],
             len(row["changed_rooms"]), len(row["changed_staff"]))
    out.extend(["", "[Protocol](fresh-protocol.json) · [Timetables](fresh-results.json) · "
                "[Earlier observations](PLACEMENTS.md) · [Reproduction](README.md)", ""])
    return "\n".join(out)


def rows():
    packet = read(ARCHIVE)
    validate(packet)
    for r in packet["results"]:
        s = r["result"]
        yield dict(school_id="dated-enrollment.example", term="2026-fall",
                   scenario_id=f"fresh_{r['N']}", run_id=fresh.VERSION,
                   evidence_type="synthetic", N=s["N"], K=s["K"], hard_violations=s["hard_violations"],
                   pass_95=None, runtime_s=r["runtime_s"], status=s["status"],
                   coverage={k: r[k] for k in ("solver", "route", "template", "arcs", "certificate", "controls",
                                              "audit_s", "total_s", "peak_mib")},
                   blocker="synthetic_timetable_only", artifact_path="university/coordination/fresh-results.json")


progress_rows = rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("run", "export", "verify"))
    cli.add_argument("--out", type=Path)
    cli.add_argument("--previous", type=Path, default=placement_ledger.ARCHIVE)
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    cli.add_argument("--table", type=Path, default=TABLE)
    cli.add_argument("--unit", type=int, help=argparse.SUPPRESS)
    args = cli.parse_args()
    if args.operation == "verify":
        record = read(args.archive)
        require(table(record) == args.table.read_text("utf8"), "Different report")
        replay(record, read(args.previous))
    elif not args.out:
        cli.error("--out is required")
    elif args.unit is not None:
        require(args.operation == "run", "Single trial needs a registered run")
        measure(args.out, args.previous, args.unit)
    else:
        record = run(args.out, args.previous, args.operation)
        if args.operation == "export":
            body = table(record)
            store(args.archive, record)
            with args.table.open("x", encoding="utf8", newline="\n") as stream:
                stream.write(body)
