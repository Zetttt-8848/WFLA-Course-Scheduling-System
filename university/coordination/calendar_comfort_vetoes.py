"""Explain each rejected alternative after conserving instructor section counts.

This post-hoc diagnostic adds no proposed or authorized schedules. It reads one
frozen archive and computes changes only where a hard-valid alternate exists.
"""
from __future__ import annotations

import argparse
from collections import Counter
from itertools import product
from math import prod

from ..campus import metrics
from ..campus.audit import _calendar, _expand, audit
from ..campus.protocol import digest
from . import calendar_comfort_study as study, calendar_comfort_review as review
from . import calendar_comfort_audit as verify, new_offerings_audit
from .calendar_comfort import BUCKETS, ROLES
from .oracle import require

DOCUMENT = study.HERE / "CALENDAR-COMFORT-VETOES.md"


def impact(doc, blind, proposal, base, current, before):
    """A count of unique people losing any guard can be lower than the sum by metric."""
    new_offerings_audit.dual(doc, proposal, current)
    require(current["outcomes"] == base["outcomes"] and current["occupancy"] == base["occupancy"],
            "Unmatched original enrollment")
    after = metrics.measure(blind, current, daily=True)
    losses = [*verify.setbacks(before, after), *verify.work_checks(doc, base, current)]
    result = {}
    for role in ROLES:
        left, right = before[role]["people"], after[role]["people"]
        vetoed = {uid for r, uid, key in losses if r == role}
        differences = {}
        for field in metrics.METRICS:
            comparison = metrics.paired(left, right, sorted(left), field)
            if comparison["lower"] or comparison["higher"]:
                differences[field] = comparison
        result[role] = dict(N=len(left), losses=len(vetoed), changes=differences,
                            old=before[role]["all"]["peak"]["p95"], new=after[role]["all"]["peak"]["p95"],
                            reasons=sorted({key for r, uid, key in losses if r == role}))
    return result


def recheck(doc, blind, plan, old, before, summary):
    """Count every menu by raw option product, including the identity."""
    calendars = _calendar(doc["calendar"])
    lengths = {k: [b - a for day, a, b in _expand(slots, calendars)]
               for k, slots in doc["patterns"].items()}
    items = sorted((s for s in blind["sections"] if s["id"] in plan["open"]), key=lambda s: s["id"])
    menus = [[o for o in s["options"] if o["capacity"] == old["occupancy"][s["id"]]["capacity"]
              and s.get("locked") in (None, o["id"])] for s in items]
    require(len(items) == len(plan["open"]) and summary["exhaustive"]
            and prod(map(len, menus)) == summary["domain"], "Missing menu positions")
    original_counts = Counter({t: len(duties) for t, duties in old["taught"].items()})
    roles = {t: (original_counts[t], v["meetings"], v["class_minutes"])
             for t, v in before["instructor"]["people"].items()}
    needs = {frozenset(old["outcomes"][uid]["sections"]): (v["meetings"], v["class_minutes"])
             for uid, v in before["student"]["people"].items()}
    counts = dict.fromkeys(BUCKETS, 0)
    alternatives = []
    for row in product(*menus):
        if Counter(t for o in row for t in o["teachers"]) != original_counts:
            counts["teaching_count"] += 1
            continue
        grid = {sec["id"]: choice for sec, choice in zip(items, row, strict=True)}
        opened = {sid: value["id"] for sid, value in grid.items()}
        if opened == plan["open"]:
            counts["protected"] += 1
            continue
        outcome = None
        reasons = []
        category = verify._rejection(grid, lengths, roles, needs)
        if not category:
            proposal = dict(plan, open=opened)
            updated = audit(blind, proposal)
            if not updated["valid"]:
                category = "hard"
                reasons = sorted({e["code"] for e in updated["errors"]})
            else:
                outcome = impact(doc, blind, proposal, old, updated, before)
                category = "personal_loss" if any(o["losses"] for o in outcome.values()) else "protected"
        edits = sorted(sid for sid, option in opened.items() if option != plan["open"][sid])
        counts[category] += 1
        alternatives.append(dict(category=category, edits=edits, reasons=reasons, roles=outcome, pass_95=None))
    require(counts == summary["coverage"] and counts["protected"] == 1,
            "Alternate explanations require an exhaustive single-witness result")
    return alternatives


def verify_all(packet=None):
    source = study.baseline()
    if packet is None:
        packet = study.read(study.ARCHIVE)
    study.validate(packet, source)
    rows = []
    for item, prior in zip(packet["results"], source["results"], strict=True):
        initial = review.reference(prior, source["registration"]["checksums"])
        for alternate in recheck(*initial, item["result"]):
            rows.append(dict(school=item["school"], **alternate))
    return rows

def report(rows):
    eligible = [r for r in rows if r["roles"] is not None]
    require(Counter(r["category"] for r in rows) == {
            "teaching_contact": 3, "hard": 11, "personal_loss": 3}
            and [r["school"] for r in eligible] == ["duke.edu", "emory.edu", "tufts.edu"],
            "Review the interpretation for a new source")
    labels = {"teaching_contact": "Instructor contact", "hard": "Hard constraint",
              "personal_loss": "Personal guard"}
    doc = [
        "# How an unchanged average can hide a longer trip for half a class", "",
        "**Three rejected alternatives, each with 64 synthetic students.** In each, half the students "
        "would spend longer moving between classes and half would spend less time. Total travel would "
        "stay exactly the same. The [individual checks](CALENDAR-COMFORT.md) rejected all three.", "",
        "This is a post hoc explanation of a fixed, synthetic experiment. The labels identify only the "
        "calendar templates. The school has supplied no personal assignments or travel observations. "
        "These comparisons document losses in discarded choices and add no new winning schedules.", "",
        "## Travel between consecutive classes", "",
        "Travel minutes come from the artificial directed building matrix, summed over actual teaching "
        "dates. The last two columns give the largest individual reduction and increase in term minutes. "
        "The weight assigned to student outcomes never cancels a single personal veto.", "",
        "| Calendar | Fewer minutes | More minutes | Net minutes | Largest reduction | Largest increase |",
        "| --- | ---: | ---: | ---: | ---: | ---: |"
    ]
    for row in eligible:
        students = row["roles"]["student"]
        travel = students["changes"]["travel_minutes"]
        change = travel["difference"]
        require(travel["lower"] == travel["higher"] == 32 and change["n"] == students["N"] == 64
                and change["total"] == 0, "Changed travel comparison")
        doc.append(f"| {row['school']} | {travel['lower']} | {travel['higher']} | {change['total']} | "
                   f"{-change['min']} | +{change['max']} |")
    tufts = eligible[-1]["roles"]
    student = tufts["student"]["changes"]
    prep = tufts["instructor"]["changes"]["prep_window_min"]
    require(student["adjacent_high"]["lower"] == 32 and student["adjacent_high"]["after"]["total"] == 0
            and student["gap_minutes"]["higher"] == 64 and prep["lower"] == 3
            and all(p["old"] == p["new"] for r in eligible for p in r["roles"].values()),
            "Unexpected disagreement with the examples")
    doc += [
        "", "## Who would gain and who would lose?", "",
        "On the Tufts calendar the alternative would eliminate all adjacent high-intensity pairs "
        f"({student['adjacent_high']['before']['total']:,} across the term), helping 32 students. "
        "All 64 students would also face more minutes between classes after allowing for walking, "
        "and three instructors would lose time in their shortest preparation window. Both student "
        "and instructor peak P95 would stay unchanged on each of the three calendars.", "",
        "Each line counts unique people with at least one worsened protected measure. A person "
        "with several losses counts once on that line. Different measures can involve the same people.", "",
        "| Calendar | Role | People worse / all | Peak P95 before and after | Measures that worsen |",
        "| --- | --- | ---: | ---: | --- |"
    ]
    for row in eligible:
        for role, data in row["roles"].items():
            why = ", ".join(s.replace("_", " ") for s in data["reasons"]) or "none"
            doc.append(f"| {row['school']} | {role} | {data['losses']}/{data['N']} | {data['old']} | {why} |")
    doc += [
        "", "### All changed measurements on the three hard-valid alternatives", "",
        "Counts compare the same people in both timetables. A higher preparation minimum is "
        "favorable. In this table all other higher values represent larger burdens. A preparation "
        "window is measured only when availability was declared. The last two columns are the observed "
        "extremes of individual changes in each metric’s own units.", "",
        "| Calendar | Role | Measure | Paired | Lower | Higher | Minimum Δ | Maximum Δ |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |"
    ]
    for row in eligible:
        for role, data in row["roles"].items():
            for metric, cell in sorted(data["changes"].items()):
                change = cell["difference"]
                require(change["n"] >= cell["lower"] + cell["higher"], "Overlapping directions")
                doc.append(f"| {row['school']} | {role} | {metric.replace('_', ' ')} | {change['n']} | "
                           f"{cell['lower']} | {cell['higher']} | {change['min']} | {change['max']} |")
    doc += [
        "", "## Every alternative that keeps each instructor’s section count", "",
        "A second walk over all 41 appointment products recovered 17 non-original combinations with "
        "unchanged teaching counts. Three altered the instructor contact totals, eleven hit hard "
        "constraints and the remaining three are the comparisons above. The other 24 calendars had "
        "only their original schedule after this first check. L denotes a linked lecture and B a lab.", "",
        "| Calendar | Section IDs with an appointment change | First failed check | Hard conflict types |",
        "| --- | --- | --- | --- |"
    ]
    require(len({r["school"] for r in rows}) == 17, "Alternative schedule count changed")
    for row in rows:
        reasons = ", ".join(s.replace("_", " ") for s in row["reasons"]) or "–"
        doc.append(f"| {row['school']} | {', '.join(row['edits'])} | {labels[row['category']]} | {reasons} |")
    doc += ["", "## Reproduce the check", "",
            "Run `python -m university.coordination.calendar_comfort_vetoes` to regenerate the counts "
            "from all 41 original enrollments and check the report. Append `--details` for the "
            "paired distributions. Only hard-valid options reach the workload comparison. "
            "The [original results](calendar-comfort-results.json) retain all 123 registered choices.", "",
            f"Diagnostic fingerprint `{digest(rows)}`.", ""]
    return "\n".join(doc)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--build", action="store_true")
    cli.add_argument("--details", action="store_true")
    args = cli.parse_args()
    observations = verify_all()
    body = report(observations)
    if args.build:
        with DOCUMENT.open("x", encoding="utf8", newline="\n") as stream:
            stream.write(body)
    require(DOCUMENT.read_text("utf8") == body, "Different calendar diagnostics")
    if args.details:
        import json
        print(json.dumps(observations, ensure_ascii=False, indent=2))
    else:
        print(len(observations), digest(observations))
