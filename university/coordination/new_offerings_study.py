"""Complete four-case comparison with the three unchanged earlier controls."""
from __future__ import annotations

import argparse
import gc
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic

from ..campus.protocol import digest, freeze, SPEC
from ..campus.runner import peak_mib
from ..campus.witness import compact, unpack
from . import duty_study, fresh_study, new_offerings as method, new_offerings_audit as check, placement_ledger
from .oracle import require
from .placement_hosts import check_profile
from .study import read, store

HERE = Path(__file__).parent
FILES = ("new-offerings-protocol.json", "new_offerings.py", "new_offerings_audit.py", "new_offerings_study.py")
ARCHIVE = HERE / "new-offerings-results.json"
TABLE = HERE / "NEW-OFFERINGS.md"
SIZES = fresh_study.SIZES


def registration():
    return dict(id=method.ID, parent=digest([fresh_study.registration(), duty_study.registration()]),
                source=digest({f: (HERE / f).read_text("utf8") for f in FILES}),
                sizes=list(SIZES), limits=SPEC["budgets"]["stress"], seed=method.SEED, workers=1,
                max_routes=120000, tentative_seconds=90, physical_seconds=20,
                evidence_type="synthetic", pass_95=None)


def setup(n, reference):
    original = fresh_study.previous.synthetic(n, 0).doc
    blind = method.without_hints(original)
    meta = check.compare(original, blind)
    m = freeze(blind, variant="stress")
    old = freeze(original, variant="stress")
    fresh_study.validate(reference)
    source, = [row for row in reference["results"] if row["N"] == n]
    require(digest(old) == source["manifest"] and old["input_hash"] == source["input_hash"] != m["input_hash"]
            and old["demand_hash"] == source["demand"] == m["demand_hash"] and
            old["member_ids"] == m["member_ids"] and m["seed"] == method.SEED and
            m["evidence_type"] == "synthetic", "Different original control or roster")
    comparison = dict(input=old["input_hash"], manifest=source["manifest"], demand=source["demand"],
                      methods=source["controls"], fresh={k: source[k] for k in ("solver", "runtime_s", "total_s")},
                      fresh_K=source["result"]["K"], correspondence=meta)
    return original, blind, m, comparison


def run_case(original, blind, m):
    bundle = method.execute(blind, variant="stress", manifest=m)
    raw = bundle["solver"]
    started = monotonic()
    original_certificate = check.dual(original, raw["plan"], bundle["audit"])
    extra = monotonic() - started
    packed = compact(bundle)
    packed.update(checked=digest(bundle["audit"]), certificate=bundle["proof"])
    profile = dict(bundle["environment"], coordination_sha256=registration()["source"])
    check_profile(profile)
    return dict(N=m["N"], input_hash=m["input_hash"], demand=m["demand_hash"], manifest=digest(m),
                started_utc=bundle["started_utc"], host=profile, result=bundle["summary"],
                solver=raw["status"], route=raw["route"], proposal=raw["proposal"],
                proof=placement_ledger.pack(packed), certificate=bundle["proof"], original=original_certificate,
                runtime_s=raw["runtime_s"], audit_s=bundle["audit_s"], manifest_s=bundle["manifest_s"],
                total_s=bundle["total_s"], original_audit_s=extra, peak_mib=peak_mib(), pass_95=None)


def validate(packet):
    reg = registration()
    require(packet["registration"] == reg and [r["N"] for r in packet["results"]] == reg["sizes"] and
            [x["name"] for x in packet["tiny"]] == list(check.fresh_audit.TINY + check.EXTRA),
            "Different registration or withheld conditions")
    for item in packet["results"]:
        check_profile(item["host"])
        s, prior = item["result"], item["comparison"]
        require(item["host"]["coordination_sha256"] == reg["source"] and s["N"] == item["N"] and
                s["pass_95"] is None and item["pass_95"] is None and item["input_hash"] != prior["input"] and
                item["demand"] == prior["demand"] and len(prior["methods"]) == 2,
                "Inconsistent control, source or eligibility")
        raw = placement_ledger.unpack(item)
        log = raw["log"]
        require(raw["manifest_hash"] == item["manifest"] and raw["input_hash"] == item["input_hash"] and
                raw["roster_hash"] == item["demand"] and raw["started_utc"] == item["started_utc"] and
                raw["certificate"] == item["certificate"] and raw["audit_s"] == item["audit_s"] and
                log["proposal"] == item["proposal"] and log["status"] == item["solver"] and
                log["route"] == item["route"] and log["runtime_s"] == item["runtime_s"] and
                all(log[k] == v for k, v in reg["limits"].items()) and log["seed"] == reg["seed"] and
                log["proposal"]["budget_s"] == reg["tentative_seconds"] and
                log["proposal"]["elapsed_s"] <= log["runtime_s"] and
                item["total_s"] >= item["runtime_s"] + item["audit_s"] + item["manifest_s"] - .00001,
                "Mismatched packed witness or timing")
        for stage in item["proposal"]["details"]["stages"]:
            if stage["name"] == "teaching_positions":
                require(stage["allocated_s"] <= reg["physical_seconds"], "Exceeded physical search allocation")
        if s["K"] is None:
            require(item["original"] is None and log["status"] not in ("FEASIBLE", "OPTIMAL"),
                    "Missing original witness")
        else:
            require(item["original"]["verified"] and item["original"]["complete"] == raw["checked"] and
                    item["original"]["outcomes"] == raw["outcomes_hash"] and s["hard_violations"] == 0,
                    "Two audits did not agree")
        if item["route"] == "constructed":
            require(item["certificate"] and s["K"] == s["N"] and s["groups_below"] == 0 and
                    s["required_met"] == s["required"] and s["first_choices"] == s["choice_total"],
                    "Unverified complete service")


def replay_case(item, reference):
    original, blind, m, comparison = setup(item["N"], reference)
    require(comparison == item["comparison"] and digest(m) == item["manifest"], "Different offers")
    data = placement_ledger.unpack(item)
    plan = unpack(data["table"], m)
    raw = dict(data["log"], plan=plan)
    checked, summary, proof = method.review(blind, m, raw)
    require(summary == item["result"] and proof == item["certificate"] and
            digest(checked) == data["checked"] and check.dual(original, plan, checked) == item["original"],
            "Different original and transformed audit results")
    return True


def unit(path, old_path, n):
    require(n in SIZES and read(path / "suite.json") == registration(), "Unregistered offering system")
    started = monotonic()
    original, blind, m, comparison = setup(n, read(old_path))
    file = path / "manifests" / f"{n}.json"
    if not file.exists():
        store(file, m)
    require(read(file) == m, "Different frozen offers")
    overhead = monotonic() - started
    item = run_case(original, blind, m)
    item.update(comparison=comparison, preparation_s=overhead)
    store(path / "records" / f"{n}.json", item)
    print(n, item["route"], item["solver"], item["result"]["K"], item["total_s"], flush=True)


def run(path, previous, op):
    reg = registration()
    ticket = path / "suite.json"
    if op == "run" and not ticket.exists():
        store(ticket, reg)
    require(read(ticket) == reg, "Changed source or schedule matrix")
    micro = path / "miniatures.json"
    if op == "run" and not micro.exists():
        store(micro, check.exhaustive())
    results = []
    for n in SIZES:
        file = path / "records" / f"{n}.json"
        if not file.exists():
            require(op == "run", "Missing registered observation")
            command = [sys.executable, "-B", "-m", "university.coordination.new_offerings_study", "run",
                       "--out", str(path), "--previous", str(previous), "--unit", str(n)]
            subprocess.run(command, check=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        results.append(read(file))
    packet = dict(registration=reg, tiny=read(micro), results=results)
    validate(packet)
    return packet


def table(packet):
    validate(packet)
    lines = [
        "# Building a timetable without published positions", "",
        "**Synthetic development evidence.** Each case keeps every student, request, registration rule, "
        "actual lock, qualification, room, dated appointment and physical option from its earlier version. "
        "No prior student assignments or published room, time or teacher suggestions reach the solver. "
        "The input generator removes only the optional map and scrambles offer and class order by a "
        "fixed digest. The archived canonical hashes link these reordered offers to the original records.", "",
        "The first model proposes teaching positions using available staff, teaching loads, room limits, "
        "travel and mandatory co-attendance. The second model assigns complete packages including lectures, "
        "discussions and reserved seats. The constructive route needs full first-choice service at the "
        "component and seat lower bounds. If that proposal fails, the unrestricted joint solver receives "
        "the remaining budget and can replace the proposed appointments.", "",
        "| N | Earlier direct | Earlier shared | Earlier with map | No map | Route | Status | "
        "Issued classes | Different options | Faculty | First choices | Violations | Dual review |",
        "| ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]

    def line(*values):
        def show(x):
            if x is None:
                return "–"
            if isinstance(x, bool):
                return "yes" if x else "no"
            return f"{x:.3f}" if isinstance(x, float) else str(x)
        lines.append("| " + " | ".join(map(show, values)) + " |")

    for r in packet["results"]:
        summary, controls, review = r["result"], r["comparison"], r["original"] or {}
        line(r["N"], *(s["K"] for s in controls["methods"].values()), controls["fresh_K"], summary["K"],
             r["route"], r["solver"], summary.get("open_count"), review.get("different_open_options"),
             summary.get("teachers_used"), summary.get("first_choices"), summary.get("hard_violations"),
             review.get("verified"))
    lines.extend(["", "Different options counts open sections whose selected IDs differ from the earlier "
                  "map. A changed ID can denote a physically equivalent choice. The original input audit "
                  "uses the same timetable and roster, replacing only the document digest. All fields "
                  "must agree with the transformed input audit, including each student's status. A dash "
                  "indicates missing evidence. UNKNOWN leaves feasibility unresolved.", "",
                  "## Time and memory", "",
                  "All quantities except memory are in seconds. Preparation includes reconstruction and "
                  "input correspondence. The delivery endpoint adds manifest creation, optimization and "
                  "the first independent audit. The original-input replay is an additional check after "
                  "delivery. Both audits are required for the published certificate. Earlier controls "
                  "used different input order and execution windows. Single observations on a shared "
                  "machine do not yield a controlled speed comparison.", "",
                  "| N | Preparation | Physical search | Proposal incl. enrollment | Solver | "
                  "Audit | Delivery | Original audit | Peak MiB | Solver within 120 s | Within 1152 MiB |",
                  "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |"])
    for r in packet["results"]:
        grid = r["proposal"]
        physical = next((s["seconds"] for s in grid["details"]["stages"]
                         if s["name"] == "teaching_positions"), None)
        line(r["N"], r["preparation_s"], physical, grid["elapsed_s"], r["runtime_s"], r["audit_s"],
             r["total_s"], r["original_audit_s"], r["peak_mib"], r["runtime_s"] <= 120,
             r["peak_mib"] is not None and 0 < r["peak_mib"] <= 1152)
    lines.extend(["", "## Exhaustive miniature checks", "",
                  "The two accessibility exercises offer the same pair of rooms but differ in which room "
                  "has the feature one student needs. A teaching proposal alone cannot settle that request. "
                  "Both variants remain in the archive, including the proposal that requires replacement.", "",
                  "| Example | Complete trials | Valid | Maximum K | Proposal | Final route | Final status |",
                  "| --- | ---: | ---: | ---: | --- | --- | --- |"])
    for row in packet["tiny"]:
        line(row["name"], row["trials"], row["valid"], row["K"], row["proposed"], row["route"], row["solver"])
    lines.extend(["", "[Protocol](new-offerings-protocol.json) · [Records](new-offerings-results.json) · "
                  "[Earlier cases](FRESH.md)", "", "```sh",
                  "python -m university.coordination.new_offerings_study verify",
                  "python -m university.coordination.new_offerings_study run --out tmp/dec27/coordination/new-offers",
                  "python -m university.coordination.new_offerings_study export --out tmp/dec27/coordination/new-offers "
                  "--archive tmp/dec27/coordination/offers.json --table tmp/dec27/coordination/offers.md",
                  "python -m university.coordination.new_offerings_study verify --archive "
                  "tmp/dec27/coordination/offers.json --table tmp/dec27/coordination/offers.md",
                  "```", ""])
    return "\n".join(lines)


def rows():
    packet = read(ARCHIVE)
    validate(packet)
    for r in packet["results"]:
        s = r["result"]
        yield dict(school_id="dated-enrollment.example", term="2026-fall",
                   scenario_id=f"no_map_{r['N']}", run_id=method.ID,
                   evidence_type="synthetic", N=s["N"], K=s["K"], hard_violations=s["hard_violations"],
                   pass_95=None, runtime_s=r["runtime_s"], status=s["status"],
                   coverage={k: r[k] for k in ("solver", "route", "proposal", "certificate", "original",
                                              "audit_s", "original_audit_s", "total_s", "peak_mib")},
                   blocker="synthetic_timetable_only", artifact_path="university/coordination/new-offerings-results.json")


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
        require(args.table.read_text("utf8") == table(archive), "Different report")
        for saved, observed in zip(archive["tiny"], check.exhaustive(), strict=True):
            # Several optimal physical grids can tie. Check all enumeration counts
            # and all coverage claims independently of the optimizer tie break.
            require(all(saved[k] == observed[k] for k in ("name", "pair", "trials", "valid", "K", "verified")),
                    "Different exhaustive checks")
        reference = read(args.previous)
        for result in archive["results"]:
            replay_case(result, reference)
            print("Reproduced both checks for", result["N"], flush=True)
            gc.collect()
    elif not args.out:
        cli.error("--out is required")
    elif args.unit:
        require(args.operation == "run", "Unregistered unit")
        unit(args.out, args.previous, args.unit)
    else:
        archive = run(args.out, args.previous, args.operation)
        if args.operation == "export":
            body = table(archive)
            store(args.archive, archive)
            with args.table.open("x", encoding="utf8", newline="\n") as stream:
                stream.write(body)
