"""Frozen, serial synthetic calendar regressions. Only a registered key may select an input."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import gc
import json
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic

from ..campus.protocol import digest, at_least
from ..campus.runner import environment, peak_mib
from ..campus.schema import Invalid
from . import calendar_routing as task, connected_offerings_study, placement_ledger
from .oracle import require
from .placement_hosts import check_profile
from .study import read, store

HERE = Path(__file__).parent
ARCHIVE = HERE / "calendar-routing-results.json"
TABLE = HERE / "CALENDAR-ROUTING.md"
FILES = ("calendar-routing-protocol.json", "calendar_routing.py", "calendar_routing_study.py",
         "physical_changes.py", "placement_ledger.py", "study.py", "test_calendar_routing.py")
PRIOR = ("profile.py", "archive.py", "registry.py", "registry.json", "run.py")


def registration():
    policy = json.loads((HERE / FILES[0]).read_text("utf8"))
    require(policy["id"] == task.ID and policy["pass_95"] is None, "Different policy")
    sources = {f: (HERE / f).read_text("utf8") for f in FILES}
    sources.update({"trials/" + f: (HERE.parent / "trials" / f).read_text("utf8") for f in PRIOR})
    return dict(id=task.ID, source=digest(sources),
                engine=digest(connected_offerings_study.registration()), protocol=digest(policy),
                checksums=task.source_checksums(), subjects=task.subjects(), roles=list(task.ROLES),
                budgets={k: list(v) for k, v in task.BUDGETS.items()}, evidence_type="synthetic", pass_95=None)


def _prior_summary(evidence):
    results = {}
    for name in task.ROLES:
        data = evidence["controls"][name]
        previous = data["row"]
        change = data["difference"]
        result = dict(K=previous.get("K"), status=previous["status"], losses=None, gains=None,
                      mandatory_losses=None, student_changes=None, teacher_changes=None,
                      classes_changed=None, opened=None, closed=None, both_primary_improved=None,
                      pass_95=None)
        if change is not None:
            physical = change["physical"]
            result.update(gains=len(change["gained"]), losses=len(change["lost"]),
                          mandatory_losses=len(change["mandatory_losses"]),
                          student_changes=physical["students"]["all"]["unique"],
                          teacher_changes=physical["faculty"]["changes"]["unique"],
                          classes_changed=physical["sections"]["physical"]["unique"],
                          opened=physical["sections"]["opened"], closed=physical["sections"]["closed"],
                          both_primary_improved=change["both_primary_improved"])
        results[name] = result
    return results


def rollup(evidence, proof, identity):
    log = proof["log"]
    checked = evidence["candidate"]
    totals = proof["summary"]
    k, n = totals["K"], totals["N"]
    require(totals["pass_95"] is None and n == identity["N"] and
            (checked is None) == (k is None) and 0 <= evidence["eligible_full"] <= n and
            proof["roster_hash"] == identity["demand"] and proof["manifest_hash"] == identity["manifest"],
            "Unsupported verified score")
    scores = dict(N=n, K=k, hard_violations=totals["hard_violations"], status=totals["status"],
                  eligible=evidence["eligible_full"], raw_arithmetic=None if k is None else at_least(k, n),
                  status_solver=log["status"], route=log["route"], proposed=log["proposal"]["status"],
                  solver_s=log["runtime_s"], candidate_s=log["candidate_s"], solver_peak_mib=log["peak_mib"],
                  within_memory=totals.get("within_memory"), threshold_met=totals["threshold_met"],
                  controls=_prior_summary(evidence), pass_95=None)
    if checked is not None:
        fields = ("K", "N", "hard_violations", "first_choices", "approved_alternatives",
                  "required", "required_met", "open_count", "teachers_used", "candidate_sections", "choice_total")
        require(all(checked[k] == totals[k] for k in fields) and checked["K"] <= scores["eligible"] and
                not checked["hard_violations"] and evidence["original"]["verified"] and
                evidence["original"]["complete"] == checked["check"] == proof["campus"] and
                checked["outcomes"] == proof["outcomes_hash"], "Unverified original or scrambled timetable")
        scores.update({name: checked[name] for name in fields})
        scores["all_groups"] = len(checked["groups"])
        scores["worst"] = checked["groups"][0] if checked["groups"] else None
        scores["groups_below"] = checked["fairness"]["groups_below"]
        scores["no_viable_groups"] = len(checked["fairness"]["zero_possible"])
        scores["unreachable"] = len(checked["fairness"]["unreachable"])
        scores["workload"] = {role: {k: v for k, v in fields["population"].items()
                                      if k in ("peak", "early", "adjacent_high", "long_gaps")}
                              for role, fields in checked["workload"].items()}
    return scores


def details(item):
    return placement_ledger.unpack(item)["body"] if item["proof"] is not None else None


def one(key, reg):
    start = monotonic()
    started = datetime.now(timezone.utc).isoformat()
    stage = "input"
    identity = None
    profile = dict(environment(), coordination_sha256=reg["source"])
    check_profile(profile)
    timing = {}
    bundle = None
    try:
        doc, blind, m, archive, controls, identity = task.prepare(key, reg["checksums"])
        ready = monotonic()
        timing["prep_s"] = ready - start
        stage = "solve_and_audit"
        bundle = task.planner.execute(blind, variant=m["variant"], manifest=m)
        raw = bundle["solver"]
        after_solve = monotonic()
        timing.update(delivery_s=bundle["total_s"], solver_s=raw["runtime_s"],
                      manifest_s=bundle["manifest_s"], auditor_s=bundle["audit_s"])
        profile = dict(bundle["environment"], coordination_sha256=reg["source"])
        check_profile(profile)
        stage = "original_and_individual"
        evidence, loads, view = task.candidate(doc, blind, m, raw, bundle["audit"])
        compared = monotonic()
        timing["original_and_individual_s"] = compared - after_solve
        stage = "control_replay"
        task.paired_controls(doc, archive, controls, bundle["audit"], evidence, loads, view)
        timing["controls_s"] = monotonic() - compared
        stage = "pack"
        certificate = task.certificate(bundle)
        score = rollup(evidence, certificate, identity)
        proof = placement_ledger.pack(dict(body=dict(certificate=certificate, evidence=evidence)))
        failure = None
    except (Invalid, KeyError, TypeError, ValueError, AssertionError, IndexError, OSError, RuntimeError,
            AttributeError, TimeoutError, MemoryError) as exc:
        # No replacement trial. Keep the stage and any acquired timetable separate from verified K.
        failure = dict(stage=stage, error=type(exc).__name__, fingerprint=digest(str(exc)))
        proof = None
        if bundle is not None:
            proof = placement_ledger.pack(dict(body=dict(certificate=task.certificate(bundle), evidence=None)))
        score = dict(N=identity["N"] if identity else None, K=None, hard_violations=None,
                     controls={}, status="unresolved", pass_95=None)
    timing["total_s"] = monotonic() - start
    return dict(school=key, started_utc=started, identity=identity, host=profile, timing=timing, peak_mib=peak_mib(),
                result=score, failure=failure, proof=proof, pass_95=None)


def validate(packet):
    reg = registration()
    require(packet["registration"] == reg and packet["pass_95"] is None and
            [item["school"] for item in packet["results"]] == reg["subjects"],
            "Different registration or school order")
    for item in packet["results"]:
        key, source, score = item["school"], item["identity"], item["result"]
        check_profile(item["host"])
        require(item["host"]["coordination_sha256"] == reg["source"] and
                item["pass_95"] is None and score["pass_95"] is None, "Unrecognized observation")
        if item["failure"]:
            require(score["K"] is None and score["hard_violations"] is None and score["status"] == "unresolved",
                    "Failed review cannot receive a score")
            continue
        body = details(item)
        evidence, proof = body["evidence"], body["certificate"]
        log = proof["log"]
        timing = item["timing"]
        split = task.registry.variant(key)
        seed, limit = task.BUDGETS[split]
        require(source["school"] == key and source["split"] == split and
                source["archive"] == reg["checksums"][key] and source["seed"] == log["seed"] == seed and
                log["workers"] == 1 and log["memory_mib"] == 768 and log["seconds"] == limit and
                proof["variant"] == split and proof["input_hash"] == log["proposal"]["source"] and
                source["pass_95"] is None and evidence["pass_95"] is None and
                evidence["correspondence"] == source["correspondence"] and
                set(evidence["controls"]) == set(task.ROLES) and
                rollup(evidence, proof, source) == score, "Different reference or synthetic method")
        require(all(v >= 0 for v in timing.values()) and
                timing["solver_s"] == log["runtime_s"] and timing["auditor_s"] == proof["audit_s"] and
                timing["delivery_s"] + .00001 >= timing["solver_s"] + timing["manifest_s"] + timing["auditor_s"] and
                timing["total_s"] + .00001 >= sum(timing[k] for k in ("prep_s", "delivery_s",
                                      "original_and_individual_s", "controls_s")) and
                (log["candidate_s"] is None or 0 <= log["candidate_s"] <= log["runtime_s"] + .00001),
                "Out-of-order timings")
        for role, data in evidence["controls"].items():
            previous, changes = data["row"], data["difference"]
            require(previous["school_id"] == key and previous["evidence_type"] == "synthetic" and
                    previous["coverage"]["method"] == role and previous["N"] == source["N"] and
                    previous["pass_95"] is data["pass_95"] is None, "Changed archive method")
            if changes is not None:
                require(previous["K"] + len(changes["gained"]) - len(changes["lost"]) == score["K"],
                        "Roster gains and losses disagree")


def replay(packet):
    validate(packet)
    issues = []
    for item in packet["results"]:
        key = item["school"]
        if item["failure"]:
            issues.append(key)
            print("Unresolved", key, item["failure"], flush=True)
            continue
        doc, blind, m, archive, controls, identity = task.prepare(key, packet["registration"]["checksums"])
        require(identity == item["identity"], "Archived source has changed")
        body = details(item)
        raw, checked = task.replay(blind, m, body["certificate"])
        evidence, loads, view = task.candidate(doc, blind, m, raw, checked)
        task.paired_controls(doc, archive, controls, checked, evidence, loads, view)
        require(digest(evidence) == digest(body["evidence"]), "A control, workload or paired award changed")
        print("Replayed", key, item["result"]["K"], "and six controls", flush=True)
        gc.collect()
    require(not issues, "Unresolved integrity checks cannot be certified")


def run(path, unit=None, *, execute=True):
    reg = registration()
    suite = path / "suite.json"
    if execute and unit is None and not suite.exists():
        store(suite, reg)
    require(read(suite) == reg, "A registered input or method changed")
    if unit is not None:
        require(unit in reg["subjects"] and execute, "Only pre-registered synthetic cases are accepted")
        idx = reg["subjects"].index(unit)
        require(all((path / "records" / (k + ".json")).is_file() for k in reg["subjects"][:idx]),
                "Complete all earlier schools in the frozen order")
        dest = path / "records" / (unit + ".json")
        require(not dest.exists(), "Cannot replace results")
        record = one(unit, reg)
        store(dest, record)
        print(unit, record["result"]["K"], record["result"]["status"], record["failure"], flush=True)
        return
    data = []
    for key in reg["subjects"]:
        file = path / "records" / (key + ".json")
        if not file.is_file():
            require(execute, "Missing registered trial")
            command = [sys.executable, "-B", "-m", "university.coordination.calendar_routing_study",
                       "run", "--out", str(path), "--unit", key]
            options = dict(os.environ, PYTHONHASHSEED="0", OMP_NUM_THREADS="1",
                           OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
            subprocess.run(command, check=True, env=options,
                           creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        data.append(read(file))
    response = dict(registration=reg, results=data, pass_95=None)
    validate(response)
    return response


def table(packet):
    validate(packet)
    lines = [
        "# New-term scheduling across 41 calendar profiles", "",
        "**Synthetic demand, facilities and staff.** Each row represents a small artificial case. "
        "The institution names identify the calendar inputs. Four example streams do not represent a university's "
        "curriculum or enrollment. This regression reuses 29 development and 12 previously observed transfer cases. "
        "There is no new holdout and no schoolwide acceptance score.", "",
        "The planner receives the complete offer menu in a deterministic scrambled order. It receives no published "
        "suggestions, prior student assignments or preferred rooms or staff. Hard locks remain intact. "
        "Optional requests and alternatives can require the global joint solver. Its remaining budget includes "
        "all offers, including any deferred during proposal construction.", "",
        "## Complete awards in each fixed cohort", "",
        "K includes one count per person completing the entire request package. H is an optimistic individual "
        "upper bound before resource competition. Published, coverage and balanced 1∶1 are independently replayed "
        "controls. A blank means unavailable or unresolved.", ""
    ]

    def line(*values):
        def show(x):
            if x is None:
                return "–"
            if isinstance(x, float):
                return f"{x:.3f}"
            return str(x).replace("|", " / ").replace("\n", " ")
        lines.append("| " + " | ".join(show(x) for x in values) + " |")

    def header(*names):
        line(*names)
        line(*["---"] * len(names))

    records = packet["results"]
    header("Calendar", "Split", "N", "Published", "Coverage", "Balanced", "New K", "H",
           "Hard errors", "Status", "Proposal", "Route")
    for r in records:
        k, s = r["school"], r["result"]
        line(k, task.registry.variant(k), s["N"], *(s["controls"].get(name, {}).get("K") for name in task.PRIMARY),
             s["K"], s.get("eligible"), s["hard_violations"], s["status"], s.get("proposed"), s.get("route"))
    lines.extend(["", "## Eligibility and group denominators", "",
                  "Required and served are request units. Primary and substitute count awarded choices. "
                  "Each group uses the integer test 100K ≥ 95N. The smallest share retains a real group denominator. "
                  "The group counts overlap across campuses, majors, disciplines, years and major-year cells. "
                  "H below the target excludes the target for a group even without competition. "
                  "Assumed slots and end dates belong to the synthetic calendar.", ""])
    header("Calendar", "Assumed slots", "Inferred end", "Required", "Served", "Primary", "Substitute", "Worst K/N",
           "Groups", "Below", "H below", "H zero")
    for r in records:
        s = r["result"]
        p = (r["identity"] or {}).get("provenance", {})
        g = s.get("worst")
        line(r["school"], sum(t["origin"] == "assumed" for t in p["templates"]) if p else None,
             p.get("end_assumed"), s.get("required"), s.get("required_met"), s.get("first_choices"),
             s.get("approved_alternatives"), f"{g['K']}/{g['N']}" if g else None,
             *(s.get(k) for k in ("all_groups", "groups_below", "unreachable", "no_viable_groups")))
    lines.extend(["", "## Gains, losses and workload", "",
                  "Each comparison is a prepublication alternative. No comparison grants permission to cancel "
                  "a released registration. Each pair shows complete gains and losses relative to that reference. "
                  "Student and faculty changes compare distinct people against balanced 1∶1. P95 uses the entire "
                  "original roster. A smaller peak after losing students cannot establish improved comfort.", ""])
    header("Calendar", "Published +/−", "Coverage +/−", "Balanced +/−", "Students changed", "Faculty changed",
           "Student P95", "Instructor P95", "Classes", "Teachers")
    for r in records:
        s = r["result"]
        def pair(name):
            item = s["controls"].get(name, {})
            return f"{item['gains']}/{item['losses']}" if item.get("gains") is not None else None
        v = s["controls"].get("balanced-1-1", {})
        line(r["school"], *map(pair, task.PRIMARY), v.get("student_changes"), v.get("teacher_changes"),
             *(s.get("workload", {}).get(role, {}).get("peak", {}).get("p95") for role in ("student", "instructor")),
             s.get("open_count"), s.get("teachers_used"))
    lines.extend(["", "## Shared host and timing", "",
                  "One worker per child process. Durations are in seconds and peak process memory in MiB. "
                  "Candidate time measures solution delivery to the solver, with a 20-second development or "
                  "30-second transfer limit. Full solve, blinded audit, original audit with individual paths, "
                  "six control replays, comparisons and full elapsed time are separate. The limit is 768 MiB. "
                  "The host record covers the measured process. Other applications may share the machine.", ""])
    header("Calendar", "Prep", "Candidate", "Solve", "Blind audit", "Original and H", "Controls",
           "Elapsed", "Peak MiB", "Failure")
    for r in records:
        s, t = r["result"], r["timing"]
        line(r["school"], t.get("prep_s"), s.get("candidate_s"), s.get("solver_s"), t.get("auditor_s"),
             t.get("original_and_individual_s"), t.get("controls_s"), t["total_s"], r["peak_mib"],
             (r["failure"] or {}).get("stage"))
    lines.extend(["", "## Reproduction and audit", "",
                  "The detailed record contains each group's numerator, denominator, reasons, individual bounds, "
                  "all six controls, physical changes, unknown values, paired workload changes and full-population "
                  "distributions. All original names in the synthetic certificates are anonymous generated codes. "
                  "The verification command reconstructs all historical and new timetables without optimizing. "
                  "Use run and export in a separate directory for a new replication. Solver timings may vary.", "",
                  "~~~sh", "python -m pytest university/coordination/test_calendar_routing.py",
                  "python -m university.coordination.calendar_routing_study verify",
                  "python -m university.coordination.calendar_routing_study show --school " + records[0]["school"],
                  "python -m university.coordination.calendar_routing_study run --out output/calendar-repeat",
                  "python -m university.coordination.calendar_routing_study export --out output/calendar-repeat "
                  "--archive output/calendar-repeat/results.json --table output/calendar-repeat/summary.md",
                  "python -m university.coordination.calendar_routing_study verify "
                  "--archive output/calendar-repeat/results.json --table output/calendar-repeat/summary.md", "~~~", "",
                  "See the [registration](calendar-routing-protocol.json), [scope](PORTABILITY.md) and "
                  "[separate local source review](LOCAL-REVIEW.md).", ""])
    return "\n".join(lines)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("run", "export", "verify", "show"))
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    cli.add_argument("--table", type=Path, default=TABLE)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--unit", help=argparse.SUPPRESS)
    cli.add_argument("--school", help="Read one previously released synthetic result")
    args = cli.parse_args()
    if args.operation in ("show", "verify"):
        packet = read(args.archive)
        require(args.table.read_text("utf8") == table(packet), "Changed Markdown report")
        if args.operation == "verify":
            replay(packet)
        else:
            if args.school not in task.subjects():
                cli.error("Choose a registered calendar key with --school")
            row, = [x for x in packet["results"] if x["school"] == args.school]
            print(json.dumps(dict(record={k: v for k, v in row.items() if k != "proof"},
                                  details=details(row)), ensure_ascii=False, indent=2))
    elif args.out is None:
        cli.error("--out is required")
    elif args.operation == "run":
        run(args.out, args.unit)
    else:
        data = run(args.out, execute=False)
        report = table(data)
        store(args.archive, data)
        with args.table.open("x", encoding="utf8", newline="\n") as stream:
            stream.write(report)
