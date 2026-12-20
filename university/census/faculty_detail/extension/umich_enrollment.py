"""Ann Arbor registrar, four named academic levels × field × academic group."""
from __future__ import annotations

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import io
import re
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "umich_enrollment.json"
PAGE = "https://ro.umich.edu/reports/current-reports"
BASE = "https://tableau.dsc.umich.edu/t/UM/views/ENROLLMENT/"
YEARS = ("FA 2024", "FA 2025", "FA 2026")
LEVELS = ("FRESHMAN", "SOPHOMORE", "JUNIOR", "SENIOR")
REMAINDER = ("NCFD", "MASTER", "DOCTORATE", "GRAD-PROFESSIONAL")
TERM = "calc REPORTING TERM DESCRIPTION"
FIELD = "calc STUDY FIELD DESCRIPTION"
ACADEMIC = "calc ACADEMIC LEVEL GROUP DESCRIPTION"
SCHOOL = "STUDENT ACADEMIC GROUP DESCRIPTION group"
COUNT = "COUNT DISTINCT STUDENT"
HEADERS = {"levels": [ACADEMIC, TERM, SCHOOL, COUNT],
           "summary": [TERM, SCHOOL, "Max. REPORTING TERM", COUNT],
           "fields": [TERM, FIELD, SCHOOL, COUNT]}
URLS = {
    "summary": BASE + "UMENROLLMENT.csv",
    "levels": BASE + "ACADEMICLEVEL.csv",
    **{level: BASE + "STUDYFIELD.csv?" + urlencode({ACADEMIC: level}) for level in LEVELS},
}


def parse(raw, key):
    field_table = key in LEVELS
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    check(reader.fieldnames == HEADERS["fields" if field_table else key], "Registrar CSV headings")
    result = {y: {} for y in YEARS}
    for row in reader:
        term = row[TERM]
        if term not in YEARS:
            continue
        group, value = row[SCHOOL], row[COUNT]
        check(group.strip() and re.fullmatch(r"\d{1,3}(?:,\d{3})*", value), "Invalid group count")
        target = result[term]
        if key == "levels":
            check(row[ACADEMIC] in (*LEVELS, *REMAINDER, "All"), row[ACADEMIC])
            target = target.setdefault(row[ACADEMIC], {})
        elif field_table:
            check(bool(row[FIELD].strip()) and (group == "All") == (row[FIELD] == "All"),
                  "Unexpected STUDYFIELD subtotal")
            target = target.setdefault(group, {})
            group = row[FIELD]
        check(group not in target, f"Duplicate: {key} {term} {group}")
        target[group] = int(value.replace(",", ""))
    return result


def fetch(key):
    # Public Tableau CSVs can take over 45 seconds to render.
    path = URLS[key]
    req = Request(path, headers={"User-Agent": "University aggregate research/1.0"})
    try:
        with urlopen(req, timeout=105) as response:
            raw = response.read(1_000_001)
        check(0 < len(raw) <= 1_000_000, "Unexpected registrar file size")
    except TimeoutError:
        raw = get(path, maximum=1_000_000)
    selected = parse(raw, key)
    return key, source_record(path, raw, selected), selected


def reconcile(annual):
    summary, reported = annual["summary"], annual["levels"]
    check(set(reported) == {*LEVELS, *REMAINDER, "All"}, "Levels changed")
    check(reported["All"] == {"All": summary["All"]}, "Summary and academic level totals differ")
    by_group = defaultdict(int)
    for level in (*LEVELS, *REMAINDER):
        locations = reported[level]
        check(sum(v for group, v in locations.items() if group != "All") == locations["All"], level)
        for group, n in locations.items():
            by_group[group] += n
    check(dict(by_group) == summary, "Academic group totals differ from summary")
    result = {}
    for level in LEVELS:
        fields = annual[level]
        control = reported[level]
        grouped = {group: sum(row.values()) for group, row in fields.items()}
        check(fields.get("All") == {"All": control["All"]}, f"Filter failed for {level}")
        check(grouped == control, f"Study fields do not sum to official academic groups: {level}")
        result[level] = {"reported": control["All"], "groups": len(control) - 1,
                         "reported_group_field_pairs": sum(len(row) for g, row in fields.items() if g != "All")}
    named = sum(v["reported"] for v in result.values())
    return {"levels": result, "four_levels_sum": named, "all_levels": summary["All"],
            "outside_four_levels": summary["All"] - named}


def collect():
    with ThreadPoolExecutor(max_workers=2) as pool:
        pieces = list(pool.map(fetch, URLS))
    sources = {k: src for k, src, _ in pieces}
    data = {y: {k: rows[y] for k, _, rows in pieces} for y in YEARS}
    result = {"school_id": "umich.edu", "landing": PAGE,
              "unit": COUNT, "group": SCHOOL, "level": ACADEMIC, "study_field": FIELD,
              "sources": sources, "facts": data,
              "checks": {y: reconcile(annual) for y, annual in data.items()}}
    validate(result)
    return result


def validate(d):
    check(d["school_id"] == "umich.edu" and d["landing"] == PAGE and d["unit"] == COUNT
          and d["group"] == SCHOOL and d["level"] == ACADEMIC and d["study_field"] == FIELD,
          "Michigan dimensions")
    check(set(d["sources"]) == set(URLS) and set(d["facts"]) == set(YEARS), "Michigan coverage")
    for key, path in URLS.items():
        src = d["sources"][key]
        selection = {y: d["facts"][y][key] for y in YEARS}
        check(src["url"] == path and src["selected_sha256"] == digest(selection), key)
    summary = []
    for year, annual in d["facts"].items():
        checks = reconcile(annual)
        check(d["checks"][year] == checks, year)
        summary.append({"term": year[-4:] + "-fall", "academic_levels": 4,
                        "four_levels_sum": checks["four_levels_sum"],
                        "enrollment_all_levels": checks["all_levels"],
                        "reported_cells": sum(x["reported_group_field_pairs"]
                                              for x in checks["levels"].values())})
    return summary


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "academic_level_school_study_field", FILE,
                        "reported_fields_without_joint_course_requests")


if __name__ == "__main__":
    cli(FILE, validate, collect)
