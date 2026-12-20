"""Yale College W045. Combined junior/senior major records with cross-division weights."""
from __future__ import annotations

from collections import defaultdict
import csv
from decimal import Decimal
import io
import re

from ..common import check, digest, get, source_record
from ..yale import Documents, download
from .audit import cli, progress, read

FILE = "yale_majors.json"
URL = "https://oir.yale.edu/data-browser/student-data/degrees/junior-and-senior-majors-gender-w045"
YEARS = ("2024", "2025", "2026")
AREAS = ["Arts & Humanities", "Engineering", "Life Sciences", "Physical Sciences",
         "Social Sciences", "Specials"]
TOTAL = "Total"
UNIT = "half major record"


def halves(text):
    val = Decimal(text.replace(",", "")) * 2
    check(val >= 0 and int(val) == val, "Not a displayed half-count")
    return int(val)


def from_csv(raw):
    records = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    check(records.fieldnames == ["Year", "Division", "Department", "Gender", "Majors"], "W045 columns")
    groups = {y: defaultdict(dict) for y in YEARS}
    for row in records:
        year = row["Year"]
        if year not in YEARS:
            continue
        area, field = row["Division"], row["Department"]
        pair = groups[year][area, field]
        cat = row["Gender"]
        check(area in AREAS and field.strip() and cat in {"Men", "Women"} and cat not in pair,
              "Unexpected W045 cell")
        pair[cat] = halves(row["Majors"])
    result = {}
    for year, cells in groups.items():
        check(all(len(row) == 2 for row in cells.values()), "Unpaired W045 categories")
        result[year] = {area: {field: sum(counter.values())
                               for (a, field), counter in sorted(cells.items()) if a == area}
                        for area in AREAS}
    return result


def from_pdf(raw):
    import pymupdf
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        page = " ".join(doc[0].get_text().split())
        notes = " ".join(doc[-1].get_text().split())
        check("Yale College Undergraduate Junior & Senior Majors" in page
              and "Year 2024 2025 2026 Division" in page
              and "first and second majors" in notes and "split evenly" in notes, "W045 scope changed")
    result = {y: {} for y in YEARS}
    for area in AREAS + [TOTAL]:
        match = re.findall(re.escape(area) + r"(?: [^\d\s])?((?: [\d,]+\.\d){9})", page)
        check(len(match) == 1, area)
        cells = [halves(v) for v in match[0].split()]
        for i, year in enumerate(YEARS):
            a, b, n = cells[3*i:3*i+3]
            check(a + b == n, year)
            result[year][area] = n
    return result


def reconcile(rows, reference):
    check(set(rows) == set(AREAS) and set(reference) == set(AREAS + [TOTAL]), "Divisions changed")
    fields = defaultdict(list)
    for area, by_field in rows.items():
        check(by_field and all(type(v) is int and v >= 0 for v in by_field.values())
              and sum(by_field.values()) == reference[area], f"Cross-check {area}")
        for k, n in by_field.items():
            fields[k].append(n)
    check(sum(reference[k] for k in AREAS) == reference[TOTAL], "W045 grand total")
    check(all(sum(v) % 2 == 0 and len(set(v)) == 1 for v in fields.values()),
          "Incomplete or uneven cross-division counts")
    return {"department_label_count": len(fields),
            "division_department_cells": sum(len(v) for v in fields.values()),
            "multi_division_labels": sorted(k for k, v in fields.items() if len(v) > 1),
            "major_records": reference[TOTAL] // 2}


def collect():
    page = Documents()
    page.feed(get(URL).decode("utf8"))
    tables, sources = {}, {}
    for ext, parser in (("CSV", from_csv), ("PDF", from_pdf)):
        raw = download(page.urls[ext])
        tables[ext] = parser(raw)
        sources[ext] = dict(source_record(URL, raw, tables[ext]), selector="Download as " + ext)
    d = {"school_id": "yale.edu", "period": "Fall, juniors and seniors combined",
         "measure": "first plus second majors, split across divisions", "unit": UNIT,
         "sources": sources, "facts": tables,
         "checks": {y: reconcile(tables["CSV"][y], tables["PDF"][y]) for y in YEARS}}
    validate(d)
    return d


def validate(data):
    check(data["school_id"] == "yale.edu" and data["unit"] == UNIT
          and data["period"] == "Fall, juniors and seniors combined"
          and data["measure"] == "first plus second majors, split across divisions", "W045 metadata")
    for ext in ("CSV", "PDF"):
        src = data["sources"][ext]
        table = data["facts"][ext]
        check(src["url"] == URL and src["selector"] == "Download as " + ext
              and set(table) == set(YEARS) and digest(table) == src["selected_sha256"], ext)
    result = []
    for year in YEARS:
        counts = reconcile(data["facts"]["CSV"][year], data["facts"]["PDF"][year])
        check(counts == data["checks"][year], year)
        result.append({"term": f"{year}-fall", "levels": "junior_senior_combined",
                       "major_records": counts["major_records"], "separate_level_counts": False,
                       "distinct_students": None, "department_labels": counts["department_label_count"]})
    return result


def progress_rows():
    data = read(FILE)
    yield from progress(data, validate(data), "major_records_by_upper_level_group", FILE,
                        "combined_levels_and_multiple_majors")


if __name__ == "__main__":
    cli(FILE, validate, collect)
