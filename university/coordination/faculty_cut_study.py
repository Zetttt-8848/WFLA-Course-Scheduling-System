"""Check original faculty coverage and necessary-course cuts with historical dispatch controls."""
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
from ..campus.runner import environment, peak_mib
from ..campus.schema import Invalid
from . import duty_study, faculty_cut as cut, faculty_cut_cases as cases, new_offerings_study
from . import online_review, online_study, placement_cases
from .oracle import require
from .placement_hosts import check_profile
from .study import read, store

HERE = Path(__file__).parent
ARCHIVE = HERE / "faculty-cut-results.json"
TABLE = HERE / "FACULTY-CUTS.md"
FILES = ("faculty-cut-protocol.json", "faculty_cut.py", "faculty_cut_cases.py", "faculty_cut_study.py")
UNITS = [f"{n}-{k}" for n in placement_cases.SIZES for k in (1, 2)]


def registration():
    return dict(id=cut.ID, parent=digest(new_offerings_study.registration()),
                source=digest({name: (HERE / name).read_text("utf8") for name in FILES}),
                workers=1, seconds=cut.SECONDS, memory_mib=1152, units=UNITS,
                evidence_type="synthetic", pass_95=None)


def prepare(key, previous):
    n, k = map(int, key.split("-"))
    doc, before = placement_cases.system(n)
    event = placement_cases.incident(doc, before, k)
    historical = previous["results"][key + "-indexed"]
    report = historical["report"]
    exposure = set(report["affected"])
    restored = online_study.decode(before, historical["difference"])
    require(historical["original"] == digest(before) and historical["event"] == digest(event) and
            historical["receipt"] == online_review.serialize(restored, report) and
            historical["evidence"]["impacts"] == digest(sorted(exposure)) and
            0 < len(exposure) == len(report["affected"]) and not report["intact_lost"] and
            not report["hard_violations"] and report["K"] == n - len(exposure) + len(report["recovered"]),
            "Changed historical dispatch")
    control = dict(N=n, exposure=k, affected=len(exposure), impacts=digest(sorted(exposure)),
                   K=report["K"], recovered=len(report["recovered"]),
                   old_by_deadline=historical["result"]["recovered_by_deadline"], original=digest(doc),
                   event=digest(event), roster=digest(doc["students"]), receipt=historical["receipt"])
    # Keep these control awards outside the solver-free projection.
    return {name: v for name, v in doc.items() if name != "published"}, event, exposure, control


def attempt(doc, event, exposure):
    try:
        return cut.diagnose(doc, absent=event["teachers"], cutoff=event["cutoff"], affected=exposure), None
    except (Invalid, TimeoutError, ValueError, TypeError, KeyError) as exc:
        return None, dict(kind=type(exc).__name__, message=str(exc))


def verification(doc, event, exposure, proof):
    """Recreate every eligible edge and verify the cut without running the matching algorithm."""
    edges, caps, omitted = cut.graph(doc, event["teachers"], event["cutoff"])
    need = cut.duty.unavoidable(doc, cut.cohort(doc)[0].keys(), set(edges))
    require(caps == proof["caps"] and omitted == proof["omitted"] and digest(edges) == proof["edges"] and
            proof["requirements"] == digest({u: sorted(ss) for u, ss in need.items()}),
            "Different capacities or membership sets")
    for axis, row in proof["methods"].items():
        q = {t: data[axis] for t, data in caps.items()}
        cut.verify_matching(edges, q, row["proof"])
        require(cut.consequences(row["proof"], need, exposure) == row["limits"],
                "Enrollment union differs")


def unit(path, key):
    reg = registration()
    require(key in UNITS and read(path / "suite.json") == reg, "Different registered subject")
    host = dict(environment(), coordination_sha256=reg["source"])
    check_profile(host)
    start = datetime.now(timezone.utc).isoformat()
    begin = monotonic()
    doc, event, exposed, prior = prepare(key, duty_study.historical(online_study.ARCHIVE))
    ready = monotonic()
    result, failure = attempt(doc, event, exposed)
    elapsed = monotonic() - ready
    peak = peak_mib()
    if result and (elapsed > reg["seconds"] or peak is None or peak > reg["memory_mib"]):
        result = None
        failure = dict(kind="resource_limit", message="Unresolved under the registered budget")
    record = dict(started_utc=start, host=host, preparation_s=ready - begin, proof_s=elapsed, peak_mib=peak,
                  prior=prior, proof=result, failure=failure, pass_95=None)
    store(path / "records" / (key + ".json"), record)
    print(key, failure, elapsed, flush=True)


def validate(data):
    reg = registration()
    require(data["registration"] == reg and list(data["results"]) == UNITS and
            data["tiny"]["pass_95"] is None, "Different registered grid")
    for key, item in data["results"].items():
        check_profile(item["host"])
        old, proof = item["prior"], item["proof"]
        require(item["host"]["coordination_sha256"] == reg["source"] and item["pass_95"] is None and
                key == f"{old['N']}-{old['exposure']}" and old["K"] == old["N"] - old["affected"] + old["recovered"],
                "Different case or published denominator")
        if proof is None:
            require(item["failure"], "Unreported unresolved condition")
            continue
        require(item["failure"] is None and 0 < item["peak_mib"] <= reg["memory_mib"] and
                0 <= item["proof_s"] <= reg["seconds"] and proof["pass_95"] is None and
                proof["N"] == old["N"] and set(proof["methods"]) == {"count", "load"},
                "Missing limit or resource violation")
        for row in proof["methods"].values():
            p, limits = row["proof"], row["limits"]
            require(limits["N"] == old["N"] and limits["affected"] == old["affected"] and
                    len(p["assignment"]) == row["max_assigned"] == proof["considered"] - p["deficit"] and
                    limits["overall_upper"] >= old["K"] and limits["protectable_by_cut"] and
                    limits["affected_upper"] >= old["recovered"], "Actual roster exceeds the cut")


def run(path, op):
    suite = path / "suite.json"
    micro = path / "tiny.json"
    reg = registration()
    if op == "run" and not suite.exists():
        store(suite, reg)
    require(read(suite) == reg, "Source changed")
    if op == "run" and not micro.exists():
        store(micro, cases.exhaustive())
    subjects = {}
    for key in UNITS:
        part = path / "records" / (key + ".json")
        if not part.exists():
            require(op == "run", "Missing registered subject")
            cmd = [sys.executable, "-B", "-m", "university.coordination.faculty_cut_study", "run",
                   "--out", str(path), "--unit", key]
            subprocess.run(cmd, check=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        subjects[key] = read(part)
    data = dict(registration=reg, tiny=read(micro), results=subjects)
    validate(data)
    return data


def replay(packet):
    validate(packet)
    require(packet["tiny"] == cases.exhaustive(), "Different finite checks")
    original = duty_study.historical(online_study.ARCHIVE)
    for key, entry in packet["results"].items():
        doc, event, cohort, old = prepare(key, original)
        require(old == entry["prior"], "Different base deployment")
        if entry["proof"] is not None:
            verification(doc, event, cohort, entry["proof"])
            computed, failure = attempt(doc, event, cohort)
            require(failure is None and computed == entry["proof"], "Different matching or upper limit")
        print("Replayed", key, "bound" if entry["proof"] else "no claim", flush=True)
        del doc
        gc.collect()


def table(packet):
    validate(packet)
    micro = packet["tiny"]
    lines = [
        "# What if instructors had been assigned differently in advance?", "",
        "**Synthetic bound on original resources.** This test lets the staff who remain available plan "
        "all remaining classes anew. It charges no past teaching, ignores rooms, relaxes team size to "
        "one teacher and ignores timing and enrollment competition. A deficit under those generous "
        "assumptions applies to every more restrictive timetable for the stated course offers.", "",
        "The archived control is the earlier, independently checked dispatch. Its affected IDs remain "
        "fixed to prevent a denominator change. A different historic schedule could expose different "
        "individuals. The comparison does not predict that alternative exposure.", "",
        "## Capacity and distinct students", "",
        "Each selected class in a feasible schedule needs an authorized teacher. For a set of classes S, "
        "all their possible teachers have a combined upper limit C. If D = |S| − C is positive, **at least "
        "D of those classes must be closed**. The argument does not say which particular ones. The archived "
        "matching reaches the maximum number of assignments in this relaxation. It may be physically "
        "impossible. Zero deficit is therefore inconclusive.", "",
        "Count uses distinct-class caps. Load additionally uses optimistic lower estimates of the contact "
        "minutes of each class for each candidate instructor. For each time window separately, the shortest "
        "demands that fit a teacher's limit give a safe upper bound on the number of possible classes.", "",
        "| N | Shocks | Bound | Classes in cut | Teachers | At least closed | Min. missed incidences | "
        "Pair allowance | At least unserved | Overall upper | Actual K | Affected upper | Restored offline | By 20 s |",
        "| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    def line(*values):
        lines.append("| " + " | ".join(str(v) if v is not None else "–" for v in values) + " |")

    for item in packet["results"].values():
        old, proof = item["prior"], item["proof"]
        for axis in ("count", "load"):
            if not proof:
                line(old["N"], old["exposure"], axis, *([None] * 7), old["K"], None, old["recovered"],
                     old["old_by_deadline"])
                continue
            row = proof["methods"][axis]
            p, limits = row["proof"], row["limits"]
            lost = limits["global_loss"]
            line(old["N"], old["exposure"], axis, len(p["sections"]), len(p["faculty"]), p["deficit"],
                 lost["min_incidence"], lost["max_pair_overlap"], lost["min_unserved"],
                 limits["overall_upper"], old["K"], limits["affected_upper"], old["recovered"],
                 old["old_by_deadline"])
    lines.extend(["", "The global estimate counts only classes unavoidable from mandatory requests or "
                  "locks. To bound the number of distinct people missing a required class, sum the D "
                  "smallest class counts and subtract the largest D choose 2 pair intersections. This "
                  "conservative inclusion-exclusion estimate remains valid for people in three or more "
                  "classes. The calculation also keeps the largest of the D smallest counts and a lower "
                  "bound from the maximum overlap per person. The conditional estimate excludes from "
                  "possible closures any class indispensable to a protected, intact student.", "",
                  "An observed complete schedule attaining an upper limit makes that count sharp. The "
                  "matching alone supplies no such schedule. Timing credit is shown unchanged from "
                  "[the original dispatch](ONLINE.md). A dash marks an unavailable estimate.", "",
                  "## Independent finite checks", "",
                  f"Checked {micro['graphs']} small capacity graphs by enumerating every potential "
                  f"assignment, plus {micro['rosters']} membership and closure counts against exact "
                  "minimum unions. The redundant-class example has a positive deficit even though "
                  "everyone can attend. Either of two interchangeable offerings can stay open. In the "
                  "team example a single representative teacher understates the true labor cost.", "",
                  "| Example | Trials | Valid | Raw maximum | Count upper | Load upper | "
                  "At least closed by load | Full-service grids |",
                  "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for ex in micro["schedules"]:
        a, b = ex["methods"]["count"], ex["methods"]["load"]
        line(ex["name"], ex["trials"], ex["valid"], ex["maximum"], a["overall_upper"], b["overall_upper"],
             b["deficit"], ex["full_grids"])
    lines.extend(["", "## Private diagnostic", "",
                  "Use a local, authorized, original campus-1 document. The optional event file may name "
                  "withdrawn teachers in an absent list, the effective ISO date in cutoff and a fixed set "
                  "of student IDs in affected. When omitted the bound uses the full original term and "
                  "has no separate affected group. Classes with an option that could finish before a "
                  "given cutoff are conservatively omitted. No public record is created automatically.", "",
                  "The console prints aggregate bounds. A private record contains the class and instructor "
                  "identifiers required to check the assignment and the cut. Keep it outside public files.", "",
                  "```sh",
                  "python -m university.coordination.faculty_cut_cli --input private/campus.json "
                  "--event private/event.json --record private/cut.json",
                  "python -m university.coordination.faculty_cut_cli --input private/campus.json "
                  "--event private/event.json --record private/cut.json --verify", "```", "",
                  "[Protocol](faculty-cut-protocol.json) · [Certificates](faculty-cut-results.json)", "",
                  "```sh", "python -m university.coordination.faculty_cut_study verify",
                  "python -m university.coordination.faculty_cut_study run --out tmp/dec27/coordination/new-cuts",
                  "python -m university.coordination.faculty_cut_study export --out tmp/dec27/coordination/new-cuts "
                  "--archive tmp/dec27/coordination/cuts.json --table tmp/dec27/coordination/cuts.md",
                  "python -m university.coordination.faculty_cut_study verify --archive "
                  "tmp/dec27/coordination/cuts.json --table tmp/dec27/coordination/cuts.md", "```", ""])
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
        archive = read(args.archive)
        require(args.table.read_text("utf8") == table(archive), "Different report")
        replay(archive)
    elif not args.out:
        cli.error("--out is required")
    elif args.unit:
        require(args.operation == "run", "Unregistered unit")
        unit(args.out, args.unit)
    else:
        archive = run(args.out, args.operation)
        if args.operation == "export":
            body = table(archive)
            store(args.archive, archive)
            with args.table.open("x", encoding="utf8", newline="\n") as stream:
                stream.write(body)
