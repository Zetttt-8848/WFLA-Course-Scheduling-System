"""Recheck archived section windows independently of the USC meeting parser."""
from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
import re

from ...model import read_json
from ...verify import require

BASE = Path(__file__).resolve().parent
ARCHIVE = BASE.parents[2] / "policies" / "usc-fall" / "ARCH_ARCH.json"


def _read_csv(name):
    with (BASE.parent / "reach15" / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _times(text):
    """Accept the actual printed patterns only, with independent 12-hour clock conversion."""
    parts = text.split(", ")
    days = parts[:-1]
    require(days and len(set(days)) == len(days) and set(days) <= {"Mon", "Tue", "Wed", "Thu", "Fri"},
            "unexpected class days")
    start, stop = parts[-1].split("-")
    require(re.fullmatch(r"\d\d?:\d\d [ap]m", stop), "invalid finish")
    if " " not in start:
        start += stop[-3:]
    # Match exactly the explicit English suffixes, independent of OS locale.
    def as_minutes(clock):
        value, marker = clock.split()
        parsed = datetime.strptime(value, "%H:%M")
        require(1 <= parsed.hour <= 12 and marker in ("am", "pm"), "invalid clock")
        return (parsed.hour % 12) * 60 + parsed.minute + 720 * (marker == "pm")
    length = as_minutes(stop) - as_minutes(start)
    require(0 < length < 12*60, "unordered times")
    return len(days), length, as_minutes(start)


def verify(rows, semesters):
    baseline = _read_csv("fall_checks.csv")
    courses = {entry["course"]: entry["rows"] for entry in read_json(ARCHIVE)["records"]}
    require(len(rows) == len(baseline) == 21, "sample size mismatch")
    for observed, old in zip(rows, baseline, strict=True):
        code = old["printed_architecture_code"]
        require(code == "ARCH " + observed["printed"] and int(old["sample_year"]) == observed["year"] and
                int(old["sample_semester_ordinal"]) == observed["semester"], "course mapping")
        require(observed["same_number"] == (observed["index_number"].upper() == observed["printed"]) and
                observed["same_units"] == (observed["index_units"] == observed["plan_units"]),
                "outstanding comparison suppressed")
        index_entries = courses.get("ARCH " + observed["index_number"].upper(), [])
        require(observed["index_sections"] == [item["section"] for item in index_entries],
                "index-based match changed")
        require(all(k in observed and observed[k] is None for k in ("student_load", "approval", "eligible", "seats")),
                "unobserved enrollment or burden asserted")
        timed = observed["teaching"]
        if code not in courses:
            require(not old["fall_2026_section"] and timed is None, "unmatched course given a section")
            continue
        section, = courses[code]
        days, span, start = _times(section["schedule"])
        units = int(float(section["units"]))
        require(timed["section"] == old["fall_2026_section"] == section["section"] and
                timed["time"] == old["fall_displayed_time"] == section["schedule"] and
                timed["component"] == section["component"] and timed["units"] == units and
                timed["plan_units_agree"] == (observed["plan_units"] == units), "section correspondence")
        require((timed["meetings"], timed["elapsed_minutes"], timed["longest_window"]) == (days, span*days, span)
                and timed["early_single_170"] == (days == 1 and span == 170 and start < 840),
                "weekly elapsed time or review flag")
        require(timed["assumed_weeks"] == 15 and timed["unit_basis_minutes_per_week"] == units * 50 and
                timed["unit_basis_minutes_per_term"] == units * 15 * 50 and
                timed["lecture_outside_hours_per_week"] == (units*2 if section["component"] == "Lecture" else None)
                and timed["four_unit_floor_with_rationale"] == (3*50 if units == 4 else None),
                "policy comparison")
        require(all(k in timed and timed[k] is None for k in ("policy_application", "approved_reduction",
                "session_weeks", "actual_instruction_minutes", "actual_study_time")),
                "unknown classroom, approval or burden information asserted")

    source = _read_csv("ordinal_semesters.csv")
    require(len(source) == len(semesters) == 26, "semester count")
    for row, original in zip(semesters, source, strict=True):
        require((row["degree"], row["year"], row["semester"], row["source"], row["check"]) ==
                (original["degree"], int(original["year"]), int(original["semester_ordinal"]),
                 original["source"], original["check"]), "degree or edition mismatch")
        for key, key2 in (("printed", "printed_units"), ("minimum", "listed_minimum"), ("maximum", "listed_maximum")):
            require(row[key] == int(original[key2]) and row[key+"_reference"] == 3*int(original[key2]),
                    "credit reference discrepancy")
        require(row["named_season"] is None and row["actual_workload"] is None, "inferred semester")
