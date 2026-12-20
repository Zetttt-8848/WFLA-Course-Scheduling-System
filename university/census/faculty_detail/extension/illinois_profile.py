"""Illinois Campus Profile, enrollment by standing and published teaching volume."""
from __future__ import annotations

import csv
from decimal import Decimal
import io
import re

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "illinois_profile.json"
URL = "https://tableau.admin.uillinois.edu/views/CampusProfile/CampusProfile.csv"
PAGE = "https://dair.illinois.edu/access-data/campus-profile/"
FAQ = "https://dair.illinois.edu/about-dair/frequently-asked-questions/"
CAMPUS = ("XXX-XX-XXX-XXX", "Campus Total")
YEARS = [f"{k}-{k+1}" for k in range(2017, 2027)]
ITEMS = {
    "1400": "FTE Vis Faculty -All$$",
    "1401": "FTE Oth Spec Fac -All$$",
    "1420": "FTE Spec Faculty -All$$",
    "1424": "FTE Clinical Fac -All$$",
    "1428": "FTE Teaching Fac -All$$",
    "1432": "FTE Research Fac -All$$",
    "1436": "FTE Instructors -All$$",
    "1437": "FTE Lecturers -All$$",
    "1480": "FTE Teaching Assts-All$$",
    "1603": "Tenure Sys Fac Headcount",
    "1610": "Visiting Faculty Hdc",
    "1611": "Other Spec Fac Hdc",
    "1620": "Specialized Fac Headcount",
    "1624": "Clinical Faculty Hdc",
    "162A": "Teaching Faculty Hdc",
    "162E": "Research Faculty Hdc",
    "162I": "Instructors Hdc",
    "162J": "Lecturers Hdc",
    "3210": "Faculty Annualized State FTE",
    "3280": "% Instructional FTE",
    "3290": "% Thesis Supervision FTE",
    "3701": "Freshmen",
    "3711": "Sophomores",
    "3721": "Juniors",
    "3731": "Seniors",
    "3741": "Nondegree/second bachelor",
    "4100": "All Undergraduates",
    "4552": "Undergraduate Minors",
    "4560": "Second Majors-Undergrad",
    "5200": "Total IUs Offered",
    "5220": "100 level",
    "5240": "200 level",
    "5260": "300 level",
    "5280": "400 level",
    "5290": "500+ level",
    "5620": "% IUs taught to undergrads",
    "6140": "Total IUs paid on unit funds",
    "6160": "Undergrad Paid IUs",
    "6170": "Grad/Prof Paid IUs",
    "6221": "Total IUs % Faculty",
    "6230": "Total IUs % Grad asst",
    "6240": "Total IUs % Spec Faculty",
    "6251": "100 lvl IUs % Faculty",
    "6260": "100 lvl IUs % Grad asst",
    "6270": "100 lvl IUs % Spec Faculty",
    "6351": "Undergrad IUs % Fac",
    "6352": "Undergrad IUs % Grad asst",
    "6353": "Undergrad IUs % Spec Faculty",
    "6447": "Undergrad IUs",
    "6500": "Undergrad Class Sections",
    "6535": "All Class Sections offered",
    "6540": "100 level sections",
    "6560": "200 level sections",
    "6580": "300 level sections",
    "6590": "400 level sections",
    "6600": "500+ level sections",
    "6690": "Faculty-taught cls sectns",
}
PCT = {"3280", "3290", "5620", "6221", "6230", "6240", "6251", "6260", "6270",
       "6351", "6352", "6353"}
UNITS = {k: ("tenths_of_percent" if k in PCT else "hundredths_of_FTE" if k.startswith("14") or k == "3210"
             else "headcount" if k.startswith(("16", "37", "41")) else "sections" if k >= "6500"
             else "instructional_units" if k >= "5200" else "program_records")
         for k in ITEMS}
HEADERS = ["cf.YearLabel", "Item", "Item Description", "Unit Code", "Unit Name", "cf.ExportValue"]


def parse(raw):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    check(reader.fieldnames == HEADERS, "Illinois profile columns")
    result = {y: {} for y in YEARS}
    for row in reader:
        year, item = row["cf.YearLabel"], row["Item"]
        check((row["Unit Code"], row["Unit Name"]) == CAMPUS and year in YEARS, "Wrong unit or year")
        if item not in ITEMS:
            continue
        check(" ".join(row["Item Description"].split()) == ITEMS[item], item)
        check(item not in result[year], "Repeated item")
        text = row["cf.ExportValue"]
        check(re.fullmatch(r"(?:\d{1,3}(?:,\d{3})*|\d+)(?:\.\d+)?", text), (item, text))
        mult = {"tenths_of_percent": 10, "hundredths_of_FTE": 100}.get(UNITS[item], 1)
        amount = Decimal(text.replace(",", "")) * mult
        check(int(amount) == amount, (item, text))
        result[year][item] = int(amount)
    return {y: {k: cells.get(k) for k in ITEMS} for y, cells in result.items()}


def reconcile(row):
    check(set(row) == set(ITEMS), "Incomplete dictionary")
    check(all(v is None or type(v) is int and v >= 0 for v in row.values()), "Invalid amount")
    check(all(row[k] is None or row[k] <= 1000 for k in PCT), "Invalid percent")
    result = {}
    for total, parts in [
        ("4100", "3701 3711 3721 3731 3741"),
        ("1620", "1624 162A 162E 162I 162J 1610 1611"),
        ("1420", "1424 1428 1432 1436 1437 1400 1401"),
        ("6535", "6540 6560 6580 6590 6600"),
        ("6447", "5220 5240 5260 5280"),
        ("5200", "5220 5240 5260 5280 5290"),
        ("6140", "6160 6170"),
    ]:
        cells = [row[k] for k in parts.split()]
        if row[total] is None:
            check(all(n is None for n in cells), "Incomplete aggregate")
            result[total] = None
            continue
        check(None not in cells, "Incomplete components")
        result[total] = sum(cells) - row[total]
        if total not in ("5200", "6140"):
            check(result[total] == 0, total)
    for cohort, items in [("all", "6221 6230 6240"), ("100_level", "6251 6260 6270"),
                          ("undergrad", "6351 6352 6353")]:
        vals = [row[k] for k in items.split()]
        if None in vals:
            check(all(v is None for v in vals), cohort)
            result[cohort] = None
        else:
            # A percentage rounded to tenths can shift the sum of three cells by 0.1.
            result[cohort] = sum(vals) - 1000
            check(abs(result[cohort]) <= 1, cohort)
    return result


def collect():
    raw = get(URL)
    rows = parse(raw)
    data = {"school_id": "illinois.edu", "landing": PAGE, "definition_page": FAQ,
            "unit_label": list(CAMPUS), "items": ITEMS, "units": UNITS,
            "sources": {"standard": source_record(URL, raw, rows)}, "facts": rows,
            "visible_minus_reference": {y: reconcile(r) for y, r in rows.items()}}
    validate(data)
    return data


def validate(d):
    check(d["school_id"] == "illinois.edu" and d["landing"] == PAGE and d["definition_page"] == FAQ
          and d["unit_label"] == list(CAMPUS) and d["items"] == ITEMS and d["units"] == UNITS, "Profile metadata")
    check(set(d["facts"]) == set(YEARS) and d["sources"]["standard"]["url"] == URL
          and d["sources"]["standard"]["selected_sha256"] == digest(d["facts"]), "Profile facts")
    result = []
    for year in YEARS:
        row = d["facts"][year]
        check(d["visible_minus_reference"][year] == reconcile(row), year)
        check(row["4100"] is not None and row["6500"] is not None, "Missing headcount or sections")
        result.append({"term": year, "campus_total_only": True, "undergraduates": row["4100"],
                       "undergrad_class_sections": row["6500"], "undergrad_IU": row["6447"],
                       "unknown_cells": sum(v is None for v in row.values()),
                       "undergraduate_instructor_headcount": None})
    return result


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "campus_profile_teaching", FILE,
                        "no_individual_instructor_counts_or_program_cross_tab")


if __name__ == "__main__":
    cli(FILE, validate, collect)
