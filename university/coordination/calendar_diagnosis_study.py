"""Derive and replay raw resource upper bounds on the complete synthetic calendar panel."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from ..campus.protocol import digest
from . import calendar_diagnosis as task, calendar_routing_study as original, placement_ledger
from .oracle import require
from .study import read, store

HERE = Path(__file__).parent
ARCHIVE = HERE / "calendar-diagnosis-results.json"
TABLE = HERE / "CALENDAR-DIAGNOSIS.md"
FILES = ("calendar-diagnosis-protocol.json", "calendar_diagnosis.py", "calendar_diagnosis_study.py",
         "test_calendar_diagnosis.py", "attribution.py", "../trials/cuts.py")


def registration(reference):
    contract = json.loads((HERE / FILES[0]).read_text("utf8"))
    require(contract["id"] == task.ID and contract["pass_95"] is None and
            contract["evidence_type"] == "synthetic", "Different diagnosis registration")
    return dict(id=task.ID, parent=digest(reference), registry=digest(reference["registration"]),
                sources=digest({f: (HERE / f).read_text("utf8") for f in FILES}),
                evidence_type="synthetic", pass_95=None)


def details(item):
    return placement_ledger.unpack(item)["diagnostics"]


def calculate(reference, reg, *, folder=None, replay=None):
    """Each record covers all controls. An interrupted run resumes only from matching checkpoints."""
    original.validate(reference)
    if replay is not None:
        require(reg == replay["registration"], "Different source or builds")
    if folder is not None:
        suite = folder / "suite.json"
        if not suite.exists():
            store(suite, reg)
        require(reg == read(suite), "Use an empty folder for a fresh replication")
    results = []
    for i, item in enumerate(reference["results"]):
        name = item["school"]
        key = folder / "records" / (name + ".json") if folder is not None else None
        if key and key.is_file():
            output = read(key)
            require(output["school"] == name and output["prior"] == digest(item) and
                    task.highlights(details(output)) == output["result"], "Mismatched checkpoint")
        else:
            report = task.derive(item, reference["registration"]["checksums"])
            output = dict(school=name, prior=digest(item), result=task.highlights(report),
                          proof=placement_ledger.pack(dict(diagnostics=report)), pass_95=None)
            if replay is not None:
                prior = replay["results"][i]
                fields = ("school", "prior", "result", "pass_95")
                require(all(output[k] == prior[k] for k in fields) and digest(report) == digest(details(prior)),
                        "Prior control, obstruction or award drifted")
            if key:
                store(key, output)
        results.append(output)
        print("Checked complete synthetic diagnostic", name, flush=True)
    packet = dict(registration=reg, results=results, pass_95=None)
    validate(packet, reference)
    return packet


def validate(packet, reference=None):
    previous = reference if reference is not None else read(original.ARCHIVE)
    original.validate(previous)
    require(packet["registration"] == registration(previous) and packet["pass_95"] is None and
            [x["school"] for x in packet["results"]] == task.routing.subjects(), "Unregistered diagnosis")
    for row, prior in zip(packet["results"], previous["results"], strict=True):
        report, score = details(row), row["result"]
        require(row["pass_95"] is score["pass_95"] is report["pass_95"] is None and
                row["prior"] == digest(prior) and row["school"] == prior["school"] and
                score == task.highlights(report) and score["old_verified_K"] == prior["result"]["K"] and
                sum(score["statuses"].values()) == score["N"], "Inconsistent enrollment or evidence type")
        check = report["conditions"]
        indexes = {(g["axis"], *g["labels"]): g["members"] for g in check["identities"]}
        require(set(indexes.values()) == set(check["relaxed"]) and
                set(report["outcomes"]) == set((*task.routing.ROLES, "blind")) and
                set(report["changes"]) == set(task.routing.ROLES), "Omitted group or control")
        for name, results in report["outcomes"].items():
            members = [results["overall"], *results["groups"]]
            require(len(members) == len(indexes) and
                    {(g["axis"], *g["labels"]) for g in members} == indexes.keys() and
                    results["overall"]["N"] == score["N"], "Missing group or different roster")
            for cell in members:
                key = (cell["axis"], *cell["labels"])
                require(cell["limits"] == task.classify(cell, check["relaxed"][indexes[key]]) and
                        cell["pass_95"] is None and sum(cell["statuses"].values()) == cell["N"],
                        "Modified individual or shared resource upper bound")
            if name == "blind":
                continue
            change = report["changes"][name]
            require(change["pass_95"] is None and
                    sum(sum(row.values()) for row in change["matrix"].values()) == score["N"],
                    "Incomplete transition counts")
            if change["comparable"]:
                require(results["overall"]["K"] + change["gained"] - change["lost"] == score["old_verified_K"],
                        "Invalid paired enrollment")


def table(packet):
    validate(packet)
    lines = [
        "# Why some synthetic packages are incomplete", "",
        "The [41 calendar results](CALENDAR-ROUTING.md) use fictional cohorts, staff, permissions and demand. "
        "This diagnostic reads the original and independently audited assignments. It makes no new timetable, "
        "changes no enrollment or resource and makes no institutional claim. An unknown status retains the "
        "entire population in the unresolved column.", "",
        "Each person appears once in these four status columns. A partial enrollment includes an assignment "
        "but misses at least one required completion condition. No enrollment is an evaluated empty package. "
        "A failed search leaves an unresolved count. The final columns explain the gap between N and complete "
        "registration K under the original menu.", "",
        "| Calendar | N | Complete | Partial | No enrollment | Unresolved | No individual path | "
        "Further raw exclusion | Unexplained | Raw upper |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"
    ]

    def line(*values):
        lines.append("| " + " | ".join("–" if v is None else str(v).replace("|", " / ").replace("\n", " ")
                                      for v in values) + " |")

    for item in packet["results"]:
        s = item["result"]
        line(item["school"], s["N"], *(s["statuses"][x] for x in task.attribution.STATES),
             *(s["limits"][x] for x in ("missing_path", "more_excluded", "unresolved_gap", "raw_upper")))
    lines.extend(["", "## What each bound can show", "",
                  "H counts complete paths before other people demand seats. The independent raw upper U uses "
                  "dated position conflicts, signatures of requested courses and per-section capacities. "
                  "It ignores some eligibility, reservations, teaching limits and other competition. "
                  "A valid allocation is a lower bound on the achievable count. If K equals U, the count is "
                  "optimal for the stated offers. This says nothing about unique assignments, comfort, "
                  "incident coverage or real enrollment.", "",
                  "For a checked timetable the shortfall N − K consists of N − H people without an individual "
                  "path, at least max(0, H − U) additional exclusions, and the unclassified residual "
                  "min(H, U) − K. The raw condition supplies counts without assigning blame to particular "
                  "students. Where U is unresolved, only H is used for this arithmetic.", "",
                  "## Exceptions in the new-term study", "",
                  "A row appears for an unresolved schedule, any incomplete package, any group below its own "
                  "integer threshold, any new-term candidate deadline failure or any unavailable raw limit. "
                  "Group omissions overlap. Exclusive reason sets count people once. A missing request describes "
                  "the allocation and cannot by itself diagnose a root cause.", ""])
    flagged = 0
    for item in packet["results"]:
        s = item["result"]
        q = s["limits"]
        if (s["old_verified_K"] == s["N"] and s["groups_below"] == 0 and s["groups_no_raw_limit"] == 0
                and q["raw_upper"] is not None and s["budget_ok"] is True):
            continue
        flagged += 1
        lines.extend(["### " + item["school"], "",
                      f"Observed K/N = {s['old_verified_K']}/{s['N']}. "
                      f"Eligibility H = {q['H']}. Raw upper U = {q['raw_upper']}. "
                      f"The target is {q['target']}. Solver status was {s['prior_status']}.",
                      "", f"Groups below target = {s['groups_below']}. "
                      f"Groups with zero paths = {s['groups_zero_paths']}. "
                      f"Group targets excluded by the raw relaxation = {s['groups_raw_excluded']}. "
                      f"Overlapping missed memberships in below-target groups = {s['group_below_memberships']}.", ""])
        if s["reasons_exclusive"]:
            for row in s["reasons_exclusive"]:
                lines.append(f"- {row['people']} people with {', '.join(row['reasons'])}")
            lines.append("")
        if s["no_compatible_basket"]:
            lines.extend([f"The relaxed menu already has no compatible basket for "
                          f"{s['no_compatible_basket']} people.", ""])
        if s["raw_capacity_limits"]:
            lines.extend(["| Required course | Component | Full-roster upper |", "| --- | --- | ---: |"])
            for values in s["raw_capacity_limits"]:
                line(*values)
            lines.append("")
        report = details(item)
        if s["groups_below"]:
            lines.extend(["| Axis | Group | K | N | H | U | Target |", "| --- | --- | ---: | ---: | ---: | ---: | ---: |"])
            for cell in report["outcomes"]["blind"]["groups"]:
                if cell["local_95"] is False:
                    line(cell["axis"], " / ".join(cell["labels"]), cell["K"], cell["N"],
                         cell["H"], cell["limits"]["raw_upper"], cell["target"])
            lines.append("")
    if not flagged:
        lines.extend(["There are no flagged rows under these conditions.", ""])
    lines.extend(["## Comparisons and independent reproduction", "",
                  "The detailed release keeps all seven audited methods and all four-by-four enrollment "
                  "transitions from each historical method. It preserves the count of distinct people and of "
                  "memberships crossing a group threshold, every raw obstruction, and the first conflict for "
                  "each rejected basket within a signature with no valid choice. Conflict counts refer to "
                  "basket combinations. The group-only capacity check keeps every physical resource and ignores "
                  "other groups for an optimistic ceiling. It never produces a schedule.", "",
                  "~~~sh", "python -m pytest university/coordination/test_calendar_diagnosis.py",
                  "python -m university.coordination.calendar_diagnosis_study verify",
                  "python -m university.coordination.calendar_diagnosis_study show --school "
                  + packet["results"][0]["school"],
                  "python -m university.coordination.calendar_diagnosis_study run --out output/calendar-check "
                  "--archive output/calendar-check/results.json --table output/calendar-check/summary.md",
                  "python -m university.coordination.calendar_diagnosis_study verify "
                  "--archive output/calendar-check/results.json --table output/calendar-check/summary.md",
                  "~~~", "", "See the [registered scope](calendar-diagnosis-protocol.json).", ""])
    return "\n".join(lines)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("run", "verify", "show"))
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    cli.add_argument("--table", type=Path, default=TABLE)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--school")
    args = cli.parse_args()
    baseline = read(original.ARCHIVE)
    frozen = registration(baseline)
    if args.operation == "run":
        if not args.out:
            cli.error("Use a new output directory or an existing matching checkpoint directory")
        results = calculate(baseline, frozen, folder=args.out)
        body = table(results)
        store(args.archive, results)
        with args.table.open("x", encoding="utf8", newline="\n") as stream:
            stream.write(body)
    else:
        results = read(args.archive)
        require(table(results) == args.table.read_text("utf8"), "Different published summary")
        if args.operation == "verify":
            calculate(baseline, frozen, replay=results)
        else:
            if args.school not in task.routing.subjects():
                cli.error("Use a registered calendar key with --school")
            match, = [item for item in results["results"] if item["school"] == args.school]
            print(json.dumps(details(match), ensure_ascii=False, indent=2))
