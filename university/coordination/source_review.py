"""Local anonymous input and schedule review for campus-1 and exchange workbooks."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

from ..campus.protocol import cohort, digest
from ..campus.schema import Invalid
from ..exchange import workbook
from . import local_routing
from .oracle import require
from .study import read


def report(doc, record=None, *, before=None):
    """Aggregate counts only. An evidence category cannot establish a true schoolwide denominator."""
    basic = workbook.summary(doc)
    people = cohort(doc)[0]
    require(len(people) == basic["N"] and basic["pass_95"] is None, "Unexpected population")
    missing = {k: sum(not p.get(k) for p in people.values())
               for k in ("year", "disciplines", "majors", "campus")}
    unknown = Counter()
    for s in doc["sections"]:
        if (s.get("status") in ("tba", "arranged") or not s["options"]) and not (
                s.get("cancelled") or s.get("status") == "cancelled" or s.get("locked") == "CLOSED"):
            unknown["without_resolved_options"] += 1
        if "occupied" not in s:
            unknown["outside_occupancy_not_stated"] += 1
        for field in ("grading_minutes", "prep_minutes", "homework_minutes"):
            if field not in s:
                unknown[field] += 1
    coverage = {k: basic[k] for k in ("N", "enrolled_count", "covered_records", "unaccounted",
                                      "duplicates", "zero_demand", "incomplete", "missing_travel_pairs",
                                      "teachers", "rooms", "courses", "candidate_sections")}
    shortfalls = []
    if coverage["enrolled_count"] is None:
        shortfalls.append("enrollment_total_unknown")
    if coverage["unaccounted"]:
        shortfalls.append("missing_enrollment_records")
    if coverage["incomplete"]:
        shortfalls.append("incomplete_demand")
    if coverage["missing_travel_pairs"]:
        shortfalls.append("unlisted_travel_directions")
    if any(missing.values()):
        shortfalls.append("incomplete_group_labels")
    if unknown["without_resolved_options"]:
        shortfalls.append("unresolved_section_options")
    unspecified = {key: sum("available" not in x and "unavailable" not in x for x in doc[key])
                   for key in ("rooms", "teachers")}
    result = dict(evidence_type=basic["evidence_type"], scope="local_record_review",
                  population_and_resources=coverage, missing_group_fields=missing,
                  section_fields_not_stated={k: unknown[k] for k in (
                      "without_resolved_options", "outside_occupancy_not_stated", "prep_minutes",
                      "grading_minutes", "homework_minutes")},
                  without_availability_fields=unspecified, observed_gaps=shortfalls,
                  reviewed_schedule=None, formal_status="unverified", pass_95=None)
    if record is not None:
        require(record["input"] == digest(doc) == basic["input_hash"] and
                record["demand"] == basic["demand_hash"], "Changed schedule input")
        checked = local_routing.verify(doc, record, before=before)
        schedule = local_routing.aggregate(record, record["changes"])
        if checked is not None:
            require(checked["valid"] and checked["N"] == coverage["N"], "Invalid assignment totals")
            schedule.update(groups=len(checked["groups"]),
                            groups_below=sum(not g["threshold_met"] for g in checked["groups"]),
                            required=checked["required"], required_met=checked["required_met"],
                            first_choices=checked["first_choices"], alternatives=checked["approved_alternatives"])
        result["reviewed_schedule"] = schedule
    else:
        require(before is None, "A prior plan requires a protected schedule record")
    return result


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--input", type=Path, required=True, help="Private anonymous JSON or XLSX")
    cli.add_argument("--record", type=Path, help="Prior local_routing result to check against this input")
    cli.add_argument("--before", type=Path, help="Original raw allocation for protected additions")
    args = cli.parse_args(argv)
    try:
        doc = workbook.load_input(args.input)
        record = read(args.record) if args.record else None
        require(not args.record or type(record) is dict, "Invalid record")
        before = workbook.read_json(args.before.read_bytes()) if args.before else None
        require(not args.before or type(before) is dict, "Invalid baseline")
        info = report(doc, record, before=before)
    except (Invalid, ValueError, KeyError, TypeError, AttributeError, IndexError, OSError, RuntimeError) as exc:
        cli.exit(2, f"Review failed ({type(exc).__name__}). Inspect private files locally.\n")
    print(json.dumps(info, allow_nan=False, sort_keys=True))
    return 1 if record is not None and not info["reviewed_schedule"]["checked_schedule"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
