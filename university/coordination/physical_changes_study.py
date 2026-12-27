"""Audit six historical methods, then compare every original student and instructor."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import gc
from itertools import combinations
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic

from ..campus.audit import audit
from ..campus.protocol import digest, freeze
from ..campus.runner import environment, peak_mib
from ..campus.witness import unpack
from . import connected_offerings_study as connected, fresh_study as fresh, new_offerings_study as blind
from . import new_offerings, physical_changes as compare, physical_changes_cases, placement_cases
from . import placement_ledger as positions, placements
from .oracle import require
from .placement_hosts import check_profile
from .study import read, store

METHODS = ("original", "direct", "shared", "template", "blind", "connected")
PAIR_ORDER = list(combinations(METHODS, 2))
HERE = Path(__file__).parent
FILES = ("physical-changes-protocol.json", "physical_changes.py",
         "physical_changes_cases.py", "physical_changes_study.py")
ARCHIVE = HERE / "physical-changes-results.json"
TABLE = HERE / "PHYSICAL-CHANGES.md"


def registration():
    return dict(id=compare.ID, parent=digest(connected.registration()),
                source=digest({p: (HERE / p).read_text("utf8") for p in FILES}),
                sizes=list(placement_cases.SIZES), methods=list(METHODS), workers=1,
                evidence_type="synthetic", pass_95=None)


def historical():
    records = {}
    for module in (positions, fresh, blind, connected):
        data = read(module.ARCHIVE)
        module.validate(data)
        records[module.ARCHIVE.name] = data
    return records


def _receipts(n, records):
    receipts = {}
    for label, mode in zip(("direct", "shared"), placements.METHODS, strict=True):
        item, = [r for r in records[positions.ARCHIVE.name]["results"] if
                 r["info"]["method"] == mode and r["info"]["name"] == f"multi-{n}-0"]
        receipts[label] = item
    for label, mod in (("template", fresh), ("blind", blind), ("connected", connected)):
        item, = [r for r in records[mod.ARCHIVE.name]["results"] if r["N"] == n]
        receipts[label] = item
    return receipts


def _load(doc, original, input_pair, name, receipts):
    expected = None
    archived = None
    status = "reference"
    if name == "original":
        restored = original
    else:
        archived = receipts[name]
        expected = positions.unpack(archived)
        m = input_pair[name in ("blind", "connected")]
        if name in ("direct", "shared"):
            # The initial release stored the manifest and roster in its header.
            info = archived["info"]
            require(info["input"] == digest(m) and info["demand"] == m["demand_hash"] and
                    info["N"] == m["N"] and info["seed"] == m["seed"], "Changed historical control")
            expected["outcomes_hash"] = expected["outcomes"]
            expected["summary"] = dict(expected["summary"], N=info["N"])
        else:
            require(expected["input_hash"] == m["input_hash"] and expected["manifest_hash"] == digest(m) and
                    expected["roster_hash"] == m["demand_hash"], "Changed input or population")
        restored = unpack(expected["table"], m)
        status = expected["log"]["status"]
    if restored is None:
        require(expected is not None and expected["summary"]["K"] is None,
                "An earlier award has no reconstructible allocation")
        return None, dict(status=status, K=None, verified=None, pass_95=None), 0.0
    prior = dict(restored, input_hash=input_pair[False]["input_hash"])
    start = monotonic()
    checked = audit(doc, prior)
    elapsed = monotonic() - start
    require(checked["valid"] and not checked["hard_violations"] and checked["N"] == input_pair[0]["N"],
            "Invalid historical witness")
    reviewed = digest(checked)
    outcomes = digest(checked["outcomes"])
    if expected is not None:
        require(outcomes == expected["outcomes_hash"] and
                all(expected["summary"][k] == checked[k] for k in ("N", "K", "hard_violations")),
                "A prior award changed")
        if name in ("blind", "connected"):
            require(archived["original"]["complete"] == reviewed and
                    archived["original"]["original_plan"] == digest(prior),
                    "The earlier unmodified-input review was different")
        if name == "template":
            require(reviewed == expected["checked_hash"], "The previous registration audit changed")
    return compare.build(doc, prior, checked), dict(status=status, K=checked["K"], verified=True,
               review=reviewed, outcomes=outcomes, timetable=digest(prior), pass_95=None), elapsed


def analyze(n, earlier):
    begin = monotonic()
    doc, original = placement_cases.system(n)
    m = freeze(doc, variant="stress")
    other = freeze(new_offerings.without_hints(doc), variant="stress")
    require(m["demand_hash"] == other["demand_hash"] and m["input_hash"] != other["input_hash"],
            "Different enrolled cohort")
    receipts = _receipts(n, earlier)
    views, evidence, audit_costs = {}, {}, {}
    for name in METHODS:
        views[name], evidence[name], audit_costs[name] = _load(doc, original, (m, other), name, receipts)
        gc.collect()
    ready = monotonic()
    rows = [dict(left=a, right=b, changes=compare.paired(views[a], views[b])) for a, b in PAIR_ORDER]
    end = monotonic()
    result = dict(N=n, input=m["input_hash"], blinded=other["input_hash"], demand=m["demand_hash"],
                  evidence=evidence, rows=rows, pass_95=None)
    return result, dict(audit_s=audit_costs, setup_and_verification_s=ready - begin, comparisons_s=end - ready)


def _groups(stats, n):
    require(0 <= stats["unique"] <= n and
            sum(stats["counts"].values()) == stats["unique"] + stats["duplicated_memberships"] and
            all(0 <= x <= stats["unique"] for x in stats["counts"].values()), "Incorrect overlap or union")


def validate(packet):
    reg = registration()
    require(packet["registration"] == reg and [r["result"]["N"] for r in packet["results"]] == reg["sizes"],
            "Missing system or source")
    for item in packet["results"]:
        check_profile(item["host"])
        data = item["result"]
        n = data["N"]
        require(item["host"]["coordination_sha256"] == reg["source"] and
                list(data["evidence"]) == list(METHODS) and data["input"] != data["blinded"] and
                data["pass_95"] is None and [(v["left"], v["right"]) for v in data["rows"]] == PAIR_ORDER,
                "Changed schedule set")
        for row in data["rows"]:
            left, right = (data["evidence"][row[k]] for k in ("left", "right"))
            changes = row["changes"]
            if not left["verified"] or not right["verified"]:
                require(changes is None, "A missing award cannot have a measured difference")
                continue
            s, p, f = (changes[k] for k in ("sections", "students", "faculty"))
            require(changes["pass_95"] is None and p["N"] == n and
                    p["common_complete"] == left["K"] - p["complete_loss"] == right["K"] - p["complete_gain"] and
                    s["physical"]["unique"] + s["id_only"] == s["different_ids"] and
                    s["changed_positions"] == s["opened"] + s["closed"] + s["physical"]["unique"] and
                    s["occupancy"] + s["rebalanced"] == s["roster"] and
                    s["added"] == p["added"] and s["removed"] == p["removed"] and
                    p["all"]["unique"] + p["peers_only"] == p["distinct_with_peers"] <= n and
                    f["higher"] + f["lower"] == f["changes"]["counts"]["minutes"],
                    "Differences were duplicated or omitted")
            _groups(s["physical"], s["common"])
            _groups(p["all"], n)
            _groups(p["continuing"], p["common_complete"])
            _groups(f["changes"], f["N"])


def unit(folder, n):
    reg = registration()
    require(read(folder / "suite.json") == reg and n in reg["sizes"], "Unknown system")
    host = dict(environment(), coordination_sha256=reg["source"])
    check_profile(host)
    started = datetime.now(timezone.utc).isoformat()
    original = historical()
    result, timing = analyze(n, original)
    record = dict(result=result, started_utc=started, host=host, peak_mib=peak_mib(), timing=timing,
                  archives={k: digest(v) for k, v in original.items()})
    store(folder / "records" / f"{n}.json", record)
    print(n, sum(row["changes"] is not None for row in result["rows"]), flush=True)


def run(folder, op):
    reg = registration()
    ticket = folder / "suite.json"
    if op == "run" and not ticket.exists():
        store(ticket, reg)
    require(read(ticket) == reg, "Changed methods or input sources")
    tests = folder / "micro.json"
    if op == "run" and not tests.exists():
        store(tests, physical_changes_cases.exercises())
    output = []
    for n in reg["sizes"]:
        record = folder / "records" / f"{n}.json"
        if not record.exists():
            require(op == "run", "Missing registered system")
            cmd = [sys.executable, "-B", "-m", "university.coordination.physical_changes_study",
                   "run", "--out", str(folder), "--unit", str(n)]
            subprocess.run(cmd, check=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        output.append(read(record))
    packet = dict(registration=reg, micro=read(tests), results=output)
    validate(packet)
    return packet


def replay(packet):
    validate(packet)
    require(packet["micro"] == physical_changes_cases.exercises(), "Changed finite checks")
    sources = historical()
    fingerprints = {k: digest(v) for k, v in sources.items()}
    for item in packet["results"]:
        require(item["archives"] == fingerprints, "Historical inputs changed")
        n = item["result"]["N"]
        restored, _ = analyze(n, sources)
        require(restored == item["result"], "A teacher, student, offer or status differs")
        print("Reproduced", n, "bidirectional checks on 15 pairs", flush=True)
        gc.collect()


def table(packet):
    validate(packet)
    rows = [item["result"] for item in packet["results"]]
    complete = sum(v["changes"] is not None for x in rows for v in x["rows"])
    out = [
        "# What actually changed in the timetable?", "",
        "This read-only comparison uses synthetic schedules. It reads every submitted timetable and "
        "checks it against the same original course offers, students and dates. No optimizer receives "
        "the comparison schedule. A larger number of differences is neither a benefit nor a penalty "
        "by itself. No hypothetical prepublication movement is recorded as a historical incident.", "",
        "Original is the reference schedule. Direct and shared are the two earlier joint methods. "
        "Template starts with the original teaching map but receives no prior student awards. Blind and "
        "connected construct appointments from the same scrambled offers without published hints.", "",
        f"Of the 60 predeclared comparisons, {complete} have two independently valid witnesses. "
        "A dash indicates missing evidence, usually an UNKNOWN solver outcome. It never stands for "
        "an unchanged schedule.", "",
        "## Teaching positions compared with the original", "",
        "Physical changes are the distinct union of teaching teams, actual dates and hours, rooms, "
        "buildings, campuses, capacities and available seat limits among classes open in both plans. "
        "Overlapping changes are counted just once in that union. Openings and closures are separate. "
        "A different administrative ID with an equivalent position is listed under ID only, even if "
        "the roster was also reassigned.", "",
        "| N | Method | K | Different IDs | ID only | Physical | Teaching team | Clock | Room | Building | "
        "Campus | Class cap | Room cap | Opened | Closed |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    def line(*values):
        out.append("| " + " | ".join(str(v) if v is not None else "–" for v in values) + " |")

    for x in rows:
        for r in x["rows"]:
            if r["left"] != "original":
                continue
            prefix = x["N"], r["right"], x["evidence"][r["right"]]["K"]
            if r["changes"] is None:
                line(*prefix, *([None] * 12))
                continue
            s = r["changes"]["sections"]
            counts = s["physical"]["counts"]
            line(*prefix, s["different_ids"], s["id_only"], s["physical"]["unique"],
                 *(counts[k] for k in ("team", "clock", "room", "building", "campus", "capacity", "room_capacity")),
                 s["opened"], s["closed"])
    out.extend(["", "## Student and faculty changes compared with the original", "",
                "A direct student change includes a changed registration package, completion status, "
                "instructor team, actual hours, room, location or seat limit. The linked column counts "
                "changes to a multi-part registration such as a lecture with a discussion group. The "
                "calendar column compares the full list of dated meetings independently of the section "
                "labels. A peer-only change means the student stays in an altered class roster while "
                "their own award and physical schedule stay the same.", "",
                "Faculty changes include classes, responsibilities, assigned roster, location, meeting "
                "dates or contact hours across the full roster. The increased and decreased columns "
                "compare individual teaching minutes. Homework, course preparation and grading remain "
                "outside these contact totals.", "",
                "| N | Method | Students changed | Packages | Linked | Calendar | Teacher | Room | "
                "Peer only | Complete lost | Faculty changed | More minutes | Fewer minutes |",
                "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for x in rows:
        for r in x["rows"]:
            if r["left"] != "original":
                continue
            if r["changes"] is None:
                line(x["N"], r["right"], *([None] * 11))
                continue
            p, f = r["changes"]["students"], r["changes"]["faculty"]
            line(x["N"], r["right"], p["all"]["unique"],
                 *(p["all"]["counts"][k] for k in ("packages", "linked", "calendar", "team", "room")),
                 p["peers_only"], p["complete_loss"], f["changes"]["unique"], f["higher"], f["lower"])
    out.extend(["", "## Every paired comparison", "",
                "Changes run left to right. The continuing count includes only students complete on "
                "both sides whose own package or physical schedule differs. Rebalanced means a class "
                "changed members without changing its size. Adds and removals are individual "
                "student-section edges, so switching a discussion removes one edge and adds one edge. "
                "Every count has been compared with its reverse-direction calculation.", "",
                "| N | Left | Right | Open or physical | Rebalanced | Adds | Removals | "
                "Gain | Loss | Continuing changes | All student changes | Faculty changes |",
                "| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for x in rows:
        for r in x["rows"]:
            prefix = x["N"], r["left"], r["right"]
            if r["changes"] is None:
                line(*prefix, *([None] * 9))
                continue
            s, p, f = (r["changes"][k] for k in ("sections", "students", "faculty"))
            line(*prefix, s["changed_positions"], s["rebalanced"], s["added"], s["removed"],
                 p["complete_gain"], p["complete_loss"], p["continuing"]["unique"],
                 p["all"]["unique"], f["changes"]["unique"])
    out.extend(["", "Private data is unnecessary for this reproduction. The synthetic archive retains "
                "all overlap counts, exact membership digests and provenance for every pair. The "
                "miniatures include an ID-only copy, a time change, a room move, a new building, a "
                "replacement instructor, a capacity change, an unavailable result, a closure and a "
                "linked discussion exchange with equal headcounts.", "",
                "[Protocol](physical-changes-protocol.json) · [Full diagnostics](physical-changes-results.json) "
                "· [Blind](NEW-OFFERINGS.md) · [Connected](CONNECTED-OFFERINGS.md)", "", "```sh",
                "python -m university.coordination.physical_changes_study verify",
                "python -m university.coordination.physical_changes_study run --out tmp/dec27/coordination/new-differences",
                "python -m university.coordination.physical_changes_study export --out tmp/dec27/coordination/new-differences "
                "--archive tmp/dec27/coordination/differences.json --table tmp/dec27/coordination/differences.md",
                "python -m university.coordination.physical_changes_study verify --archive "
                "tmp/dec27/coordination/differences.json --table tmp/dec27/coordination/differences.md",
                "```", ""])
    return "\n".join(out)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("run", "export", "verify"))
    cli.add_argument("--out", type=Path)
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    cli.add_argument("--table", type=Path, default=TABLE)
    cli.add_argument("--unit", type=int, help=argparse.SUPPRESS)
    args = cli.parse_args()
    if args.operation == "verify":
        packet = read(args.archive)
        require(args.table.read_text("utf8") == table(packet), "Different comparison report")
        replay(packet)
    elif not args.out:
        cli.error("--out is required")
    elif args.unit:
        require(args.operation == "run", "Unregistered unit")
        unit(args.out, args.unit)
    else:
        packet = run(args.out, args.operation)
        if args.operation == "export":
            body = table(packet)
            store(args.archive, packet)
            with args.table.open("x", encoding="utf8", newline="\n") as stream:
                stream.write(body)
