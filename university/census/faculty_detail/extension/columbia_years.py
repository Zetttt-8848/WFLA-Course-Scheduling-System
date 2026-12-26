"""BS standing tables from public indexes of three official Columbia pages."""
from __future__ import annotations

import argparse
import json
import re

from .audit import progress, read
from ..common import check, digest

FILE = "columbia_years.json"
LEVELS = ("sophomore", "junior", "senior")
YEARS = tuple(range(2018, 2024))
SOURCES = {
    "bme": (
        "Biomedical Engineering",
        "https://www.bme.columbia.edu/biomedical-engineering/academics/bs",
        "Undergraduate Enrollment and Graduation Data",
    ),
    "me": (
        "Mechanical Engineering",
        "https://www.me.columbia.edu/academics/undergraduate-program-1",
        "Enrollment and Graduation Statistics",
    ),
    "eee": (
        "Earth and Environmental Engineering",
        "https://eee-seas.ias-drupal7-content.cc.columbia.edu/academics/undergraduate-program",
        "Enrollment and Graduation Statistics",
    ),
}
# Numeric columns copied from each program-specific search result, independently
# of the row parser. The last column is the reported total, never an inference.
COLUMNS = {
    "bme": ((36,49,48,133), (35,41,52,128), (40,44,40,124),
            (44,55,47,146), (44,53,55,152), (40,57,54,151)),
    "me": ((34,55,64,153), (39,51,62,152), (39,59,54,152),
           (53,76,59,188), (43,79,79,201), (55,70,80,205)),
    "eee": ((12,13,17,42), (16,10,11,37), (10,21,10,41),
            (13,10,20,43), (13,18,11,42), (6,13,19,38)),
}


def parse_index(text):
    """Parse one complete public index table with its 2018-2023 header."""
    lines = [[v.strip() for v in line.strip().strip("|").split("|")]
             for line in text.splitlines() if "|" in line]
    header = list(map(str, YEARS))
    results = []
    fields = list(LEVELS) + ["total"]
    for i, cells in enumerate(lines):
        if cells != header:
            continue
        body = lines[i+1:i+6]
        if body and all(re.fullmatch(r":?-+:?", x) for x in body[0]):
            body = body[1:]
        if not body or body[0][0].casefold() != "sophomores":
            continue
        check(len(body) >= 4, "Incomplete enrollment table")
        rows = {}
        for name, row in zip(fields, body):
            check(len(row) == 7 and row[0].casefold().removesuffix("s") == name,
                  "Changed table order or shape")
            check(all(re.fullmatch("[0-9]+", cell) for cell in row[1:]), "Enrollment must be explicit")
            rows[name] = [int(cell) for cell in row[1:]]
        results.append(rows)
    check(len(results) == 1, "Expected one complete dated table")
    return results[0]


def make(tables):
    data = {"school_id": "columbia.edu", "tables": tables, "sources": {}}
    for key, (name, url, caption) in SOURCES.items():
        data["sources"][key] = {
            "program": name, "url": url, "caption": caption, "accessed_utc": "2026-12-26",
            "source_type": "official_page_in_search_index", "observed_sha256": None,
            "selected_sha256": digest(tables[key]),
            "snapshot_note": "as of Fall 2023" if key == "bme" else None,
        }
    return data


def records(d):
    for key, (name, url, _) in SOURCES.items():
        table = d["tables"][key]
        for i, year in enumerate(YEARS):
            yield {
                "school_id": "columbia.edu", "key": key, "program": name, "degree": "BS",
                "year_label": str(year), "semester": "Fall" if key == "bme" and year == 2023 else None,
                "first_year": None, **{level: table[level][i] for level in LEVELS},
                "reported_total": table["total"][i], "url": url,
                "source_type": d["sources"][key]["source_type"],
            }


def validate(d):
    tables = d["tables"]
    check(set(tables) == set(SOURCES) and d == make(tables), "Unexpected source or checksum")
    for key, table in tables.items():
        check(set(table) == {*LEVELS, "total"}, key)
        for vals in table.values():
            check(len(vals) == len(YEARS) and all(type(v) is int and v >= 0 for v in vals), key)
        for i, column in enumerate(COLUMNS[key]):
            measured = tuple(table[k][i] for k in (*LEVELS, "total"))
            check(sum(measured[:3]) == measured[3], (key, i, "reported total"))
            check(measured == column, (key, i, "independent transcription"))
    return [{"term": "BS " + row["program"] + " " + row["year_label"],
             "measured_levels": 3, "sophomore": row["sophomore"], "junior": row["junior"],
             "senior": row["senior"], "reported_total": row["reported_total"]}
            for row in records(d)]


def rows():
    d = read(FILE)
    validate(d)
    yield from records(d)


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "columbia_bs_standing_index", FILE,
                        "公开索引中校方原表仅列二至四年级。无第一年、转学、重叠及实际选课。末列 2023。")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("check", "replay"))
    for label in SOURCES:
        ap.add_argument("--" + label, type=argparse.FileType("r", encoding="utf8"))
    args = ap.parse_args()
    d = read(FILE)
    if args.mode == "replay":
        check(all(getattr(args, k) for k in SOURCES), "Supply --me --bme --eee UTF8 index excerpts")
        check(make({k: parse_index(getattr(args, k).read()) for k in SOURCES}) == d, "Index changed")
    print(json.dumps({"program_years": len(validate(d)), "mode": args.mode, "network": False}))
