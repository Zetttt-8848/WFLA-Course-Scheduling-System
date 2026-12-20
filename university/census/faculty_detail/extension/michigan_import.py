"""Frozen Fall 2026 calibration margins, no roster or observed course requests.

Use rows() → immutable (level, academic_unit, study_field, count) tuples.
verify(records) raises ValueError on any discrepancy; audit(records) reports denominators.
"""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

FILE = Path(__file__).with_name("umich_enrollment.json")
TERM = "FA 2026"
TOTALS = {"FRESHMAN": 5839, "SOPHOMORE": 8789, "JUNIOR": 9200, "SENIOR": 12778}
EXCLUDED = {"NCFD": 339, "MASTER": 8920, "DOCTORATE": 5578, "GRAD-PROFESSIONAL": 2738}
COLUMNS = ("level", "academic_unit", "study_field", "count")
CENSUS_SHA = "9ed70ad9d8608f23324b5dcfc83a638e6210150cc5182556f5306fa53df19b70"
ROWS_SHA = "30914e5e7bb5104d03f5e62b5092a48ae44913856d55973ade98d2fa51f8a253"
Row = tuple[str, str, str, int]


def _digest(obj):
    payload = json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return sha256(payload.encode("utf8")).hexdigest()


def _need(condition, issue):
    if not condition:
        raise ValueError(issue)


def _reference():
    # Read the immutable publication afresh. No use of the scraper, its reported checks or the solver.
    d = json.loads(FILE.read_text("utf8"))
    _need(d["school_id"] == "umich.edu" and d["unit"] == "COUNT DISTINCT STUDENT", "Unexpected report")
    data = d["facts"][TERM]
    _need(_digest(data) == CENSUS_SHA, "Fall 2026 reference differs from the frozen version")
    return data


def audit(records):
    ref = _reference()
    by_level, by_group, seen = Counter(), Counter(), {}
    for r in records:
        _need(type(r) in (tuple, list) and len(r) == 4, "Expected a four-value record")
        level, unit, field, n = r
        _need(all(type(k) is str and k.strip() and k != "All" for k in r[:3]), "Subtotal or malformed field")
        _need(level in TOTALS and type(n) is int and n > 0, "Invalid level or count")
        triple = level, unit, field
        _need(triple not in seen, "Duplicate margin")
        _need(ref[level].get(unit, {}).get(field) == n, "Cell differs from the registrar export")
        seen[triple] = n
        by_level[level] += n
        by_group[level, unit] += n
    _need(by_level == TOTALS and len(seen) == 385, "Incomplete study population")
    levels, school = ref["levels"], ref["summary"]
    _need(set(levels) == {*TOTALS, *EXCLUDED, "All"}, "Unknown level")
    campus = Counter()
    for label, expected in (TOTALS | EXCLUDED).items():
        compare = {group: n for group, n in levels[label].items() if group != "All"}
        _need(sum(compare.values()) == levels[label]["All"] == expected, "Academic-level mismatch")
        campus.update(compare)
        if label in TOTALS:
            actual = {g: n for (l, g), n in by_group.items() if l == label}
            _need(actual == compare and ref[label]["All"] == {"All": expected}, "Academic-unit mismatch")
    _need(campus == {k: v for k, v in school.items() if k != "All"}
          and sum(campus.values()) == school["All"] == levels["All"]["All"] == 54181,
          "University-wide controls do not reconcile")
    canonical = [(level, unit, field, n) for level in TOTALS
                 for (k, unit, field), n in sorted(seen.items()) if k == level]
    _need(_digest(canonical) == ROWS_SHA, "Unexpected canonical margin signature")
    return {"school_id": "umich.edu", "term": TERM, "group_rows": len(seen),
            "academic_units": len({r[1] for r in seen}), "study_field_labels": len({r[2] for r in seen}),
            "unit_field_pairs": len({r[1:] for r in seen}), "by_level": dict(TOTALS),
            "four_levels_sum": sum(by_level.values()), "excluded": dict(EXCLUDED),
            "all_levels": school["All"], "canonical_rows_sha256": ROWS_SHA,
            "joint_course_requests_observed": False}


def verify(records):
    audit(records)
    return True


def rows() -> tuple[Row, ...]:
    data = _reference()
    records = tuple((level, unit, field, n)
                    for level in TOTALS
                    for unit, fields in sorted(data[level].items()) if unit != "All"
                    for field, n in sorted(fields.items()))
    verify(records)
    return records


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf8")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--json", action="store_true", help="Include canonical rows and their column labels")
    args = p.parse_args()
    records = rows()
    report = audit(records)
    if args.json:
        report.update(columns=COLUMNS, rows=records)
    print(json.dumps(report, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
