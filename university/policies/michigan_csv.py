"""Offline, scoped cross-check of an authorized Ann Arbor Fall 2026 all-classes CSV.

This is a strict field adapter, not an assertion that the registrar export uses
these literal headers. Unknown columns, including instructor, are never emitted.
"""
import argparse
import csv
from datetime import date
import json
from pathlib import Path
import re

from . import _clock, _days
from .michigan import ECON_PLAN, rules, sections

FIELDS = {"subject": "SUBJECT", "catalog": "CAT #", "class_id": "CLASS #", "section": "SEC",
          "component": "CMP", "days": "DAYS", "time": "CLASS TIME"}
OPTIONAL = ("credits", "start", "end", "section_max", "first", "last", "room",
            "enrollment_code", "reserve_code", "waitlist_code", "consent_code")


def _day(value):
    value = re.sub("[ ,/]+", "", value.upper())
    for source, day in (("MO", "M"), ("TU", "T"), ("WE", "W"), ("TH", "R"),
                        ("FR", "F"), ("SA", "S"), ("SU", "U")):
        value = value.replace(source, day)
    _days(value)
    return value


def _hour(token):
    match = re.fullmatch(r"(\d{1,2}):([0-5]\d)\s*([AP]M?)?", token.strip().upper())
    if not match:
        raise ValueError("Review time notation")
    h, m, suffix = match.groups()
    hour = int(h)
    if suffix:
        if not 1 <= hour <= 12:
            raise ValueError("Review 12-hour clock")
        hour = hour % 12 + (12 if suffix.startswith("P") else 0)
    return f"{hour:02d}:{m}"


def _mapped(row, cols, key, regex):
    value = row[cols[key]].strip() if key in cols else ""
    if value and not re.fullmatch(regex, value):
        raise ValueError("Check mapped " + key)
    return value or None


def _parse(row, cols, course):
    def field(key, regex):
        return _mapped(row, cols, key, regex)

    code = field("class_id", r"[0-9]{5}")
    section = field("section", r"[0-9]{3}")
    component = field("component", "LEC|DIS|LAB|REC|IND|SEM|PSI")
    if not code or not section or not component:
        raise ValueError("Check class identifiers")
    days = row[cols["days"]].strip()
    if "time" in cols:
        span = row[cols["time"]].strip()
        tokens = re.split(r"\s*[-–]\s*", span) if span.upper() not in ("", "ARR", "TBA") else []
    else:
        tokens = [row[cols[k]].strip() for k in ("start", "end")]
        if all(t.upper() in ("", "ARR", "TBA") for t in tokens):
            tokens = []
    if not tokens and days.upper() in ("", "ARR", "TBA"):
        days = start = end = None
    else:
        days = _day(days)
        if len(tokens) != 2 or bool(re.search("[AP]", tokens[0], re.I)) != bool(re.search("[AP]", tokens[1], re.I)):
            raise ValueError("Use 24-hour clock or explicit AM/PM on both endpoints")
        start, end = map(_hour, tokens)
        _clock(start, end)
    first, last = [field(k, r"2026-\d\d-\d\d") for k in ("first", "last")]
    if bool(first) != bool(last) or first and date.fromisoformat(first) > date.fromisoformat(last):
        raise ValueError("Check dated interval")
    capacity = field("section_max", r"[0-9]{1,5}")
    return dict(course=course, class_id=code, section=section, component=component,
                first=first, last=last, days=days, start=start, end=end,
                credits=field("credits", r"\d{1,2}(?:\.\d{1,2})?(?:\s*-\s*\d{1,2}(?:\.\d{1,2})?)?"),
                room=field("room", r"(?=.*[0-9])[A-Z0-9][A-Z0-9 -]{0,22}"),
                section_max=int(capacity) if capacity else None,
                enrollment_code=field("enrollment_code", "[APS]"), reserve_code=field("reserve_code", "R"),
                waitlist_code=field("waitlist_code", "W"), consent_code=field("consent_code", "[DI]"),
                linked_class_id=None, verified_eligibility=None, seat_available=None)


def extract(handle, *, retrieved, headers=None):
    """Use only with an authorized all-classes export of the specified edition."""
    if not isinstance(retrieved, str) or date.fromisoformat(retrieved).isoformat() != retrieved:
        raise ValueError("Use ISO retrieval date")
    if headers is not None and (not isinstance(headers, dict) or
                                set(headers) - set(FIELDS) - set(OPTIONAL)):
        raise ValueError("Unknown header mapping")
    cols = dict(FIELDS, **(headers or {}))
    if "start" in cols or "end" in cols:
        if "time" in (headers or {}) or not {"start", "end"} <= cols.keys():
            raise ValueError("Map either a span or two endpoints")
        cols.pop("time")
    reader = csv.DictReader(handle, strict=True)
    names = reader.fieldnames or []
    if (not all(isinstance(v, str) and v.strip() for v in cols.values()) or len(set(names)) != len(names) or
            len(set(cols.values())) != len(cols) or not set(cols.values()) <= set(names)):
        raise ValueError("Check CSV header map against the supplied file")
    rows, ids = [], {}
    for row in reader:
        if None in row or any(x is None for x in row.values()):
            raise ValueError(f"Unexpected column count at row {reader.line_num}")
        course = row[cols["subject"]].strip() + " " + row[cols["catalog"]].strip()
        if course not in ECON_PLAN:
            continue
        try:
            item = _parse(row, cols, course)
        except (TypeError, ValueError, KeyError) as exc:
            raise ValueError(f"Review target fields on CSV row {reader.line_num}") from exc
        signature = (course, item["section"], item["component"])
        if ids.setdefault(item["class_id"], signature) != signature:
            raise ValueError("Unresolved shared ID or inconsistent component")
        rows.append(item)
    if not rows:
        raise ValueError("No exact target course codes found")
    csp = {r["class_id"]: (r["course"], r["section"], r["component"]) for r in sections()
           if r["course"] in ECON_PLAN}
    return dict(school_id="umich.edu", term="2026-fall", edition_basis="operator_attestation",
                source=rules()["attempts"][0]["url"], retrieved=retrieved,
                csp_identity_matches=sorted(k for k, identity in csp.items() if ids.get(k) == identity),
                csp_absent_or_different=sorted(k for k, identity in csp.items() if ids.get(k) != identity),
                source_rows=len(rows), class_count=len(ids), target_count=len(ECON_PLAN),
                matched_courses=sorted({r["course"] for r in rows}), records=rows)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("all_classes_csv", type=Path)
    cli.add_argument("--retrieved", required=True)
    cli.add_argument("--edition", required=True, choices=["umich-ann-arbor-FA2026-all"])
    cli.add_argument("--headers", type=Path, help="JSON mapping of internal fields to literal source column names")
    cli.add_argument("--output", type=Path, help="New local file for extracted facts; defaults to counts only")
    args = cli.parse_args()
    mapping = json.loads(args.headers.read_text("utf-8-sig")) if args.headers else None
    with args.all_classes_csv.open(encoding="utf-8-sig", newline="") as file:
        result = extract(file, retrieved=args.retrieved, headers=mapping)
    if args.output:
        with args.output.open("x", encoding="utf8") as out:
            json.dump(result, out, indent=2)
            out.write("\n")
    print(json.dumps({k: v for k, v in result.items() if k != "records"}, indent=2))
