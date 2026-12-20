"""UCOP Employee FTE. Extract only Faculty from public Location aggregates."""
from __future__ import annotations

import csv
from decimal import Decimal
from functools import lru_cache
import io
import re
from urllib.parse import urlencode

from .common import check, digest, get, source_record

ARCHIVE = "uc_locations.json"
LANDING = "https://www.universityofcalifornia.edu/about-uc/information-center/uc-employees-full-time-equivalent-fte"
BASE = "https://visualizedata.ucop.edu/t/Public/views/EmployeeFTE_0/"
CAMPUSES = {"ucla.edu": "Los Angeles", "ucsd.edu": "San Diego", "ucdavis.edu": "Davis",
            "uci.edu": "Irvine", "berkeley.edu": "Berkeley"}
TOTAL = "Grand Total"
LOCATIONS = sorted(set(CAMPUSES.values()) | {"San Francisco", "Santa Barbara", "Santa Cruz",
                                            "Riverside", "Merced", "UCOP", "ANR", "ASUCLA", TOTAL})
RANKS = ["Faculty - Ladder-rank and Equivalent", "Faculty - Clinical/In-Residence/Adjunct",
         "Faculty - Lecturers"]
COLUMNS = RANKS + ["Faculty"]
MEASURES = {"Headcount": "Headcount Primary", "FTE": "Fte Base"}
MONTH = "October 2026"


def url(metric, index):
    path = BASE + metric
    if index == "control":
        return path + ".csv"
    if index == 3:
        return path + ".pdf"
    return path + ".pdf?" + urlencode({"Pers Prgm Cto (group)": RANKS[index]})


def number(txt, metric):
    pattern = r"(?:\d{1,3}(?:,\d{3})*|\d+)" + (r"\.\d" if metric == "FTE" else "")
    check(re.fullmatch(pattern, txt), f"Invalid {metric} display precision")
    return int(Decimal(txt.replace(",", "")) * (10 if metric == "FTE" else 1))


def control(raw, metric):
    table = csv.reader(io.StringIO(raw.decode("utf-8-sig")))
    check(next(table) == ["Month, Year of Eff date", "Pers Prgm Academic",
                          "Pers Prgm Cto (group)", MEASURES[metric]], "Unknown UCOP heading")
    entries = {}
    for month, kind, group, text in table:
        if month == MONTH and kind == "Academic" and group.startswith("Faculty - "):
            check(group not in entries, "Duplicate system figure")
            entries[group] = number(text, metric)
    check(set(entries) == set(RANKS), "Unexpected faculty grouping")
    return [entries[k] for k in RANKS]


def parse_grid(words, metric, filtered):
    # The bottom-right table on page 1 is the only Location table used here.
    region = sorted((x, y, word) for x, y, _, _, word, *_ in words if x >= 219 and 430 < y < 676)
    heading = " ".join(t for x, y, t in region if 432 < y < 445)
    check(heading == MONTH, "Location table period changed")
    left, right = (470, 520) if filtered else (330, 380)
    check([t for x, y, t in region if left < x < right and 450 < y < 470] == ["Faculty"],
          "Location table Faculty column changed")
    values = {}
    for x, y, t in region:
        if not (219 <= x <= 225 and y > 478):
            continue
        row = [(a, txt) for a, b, txt in region if abs(y - b) < 3]
        name = " ".join(txt for a, txt in row if a < 285)
        check(name in LOCATIONS and name not in values, "Unexpected or repeated UC location")
        faculty = [txt for a, txt in row if left < a < right]
        check(len(faculty) <= 1, "Multiple values per cell")
        if filtered:
            check(faculty and faculty == [txt for a, txt in row if 330 < a < 380],
                  "Filtered row total should equal its sole faculty column")
        values[name] = number(faculty[0], metric) if faculty else None
    if not filtered:
        check(set(values) == set(LOCATIONS), "Locations changed")
    check(TOTAL in values and all(values.get(k) is not None for k in CAMPUSES.values()),
          "Target location absent")
    return {k: values.get(k) for k in LOCATIONS}


def extract(raw, metric, index):
    import pymupdf
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        page = doc[0]
        text = " ".join(page.get_text().split())
        check(text.startswith("Employee " + metric) and
              "Snapshot month October 2026 Full-time/ Part-time All Location type All Location All" in text,
              "Unexpected UC filter")
        if index != 3:
            check("Academic " + RANKS[index] + " Total Grand Total" in text,
                  "Faculty filter did not take effect")
        return parse_grid(page.get_text("words"), metric, index != 3)


def residual(values, total, metric):
    if total is None:
        check(all(x is None for x in values), "Unexpected blank total")
        return None
    visible = [v for v in values if v is not None]
    check(visible and all(type(v) is int and v >= 0 for v in visible + [total]), "Invalid number")
    delta = sum(visible) - total
    # n rounded cells + one separately rounded total, each within half a display unit.
    bound = len(visible) + 1 if metric == "FTE" else 0
    check(2 * abs(delta) <= bound, "UC location or personnel breakdown does not reconcile")
    return delta


def balances(rows, metric):
    check(set(rows) == set(LOCATIONS) and all(len(row) == len(COLUMNS) for row in rows.values()),
          "Wrong dimensions")
    check(all(None not in rows[k] for k in CAMPUSES.values()), "Incomplete selected location")
    return {
        "within_location": {k: residual(r[:3], r[3], metric) for k, r in rows.items()},
        "across_locations": [residual([rows[k][i] for k in LOCATIONS if k != TOTAL],
                                      rows[TOTAL][i], metric) for i in range(4)],
    }


@lru_cache(maxsize=1)
def collect():
    sources, facts, balance = {}, {}, {}
    for metric in MEASURES:
        columns = []
        for i in range(4):
            path = url(metric, i)
            raw = get(path)
            cols = extract(raw, metric, i)
            sources[f"{metric}-{i}"] = source_record(path, raw, cols)
            columns.append(cols)
        rows = facts[metric] = {k: [col[k] for col in columns] for k in LOCATIONS}
        balance[metric] = balances(rows, metric)
        path = url(metric, "control")
        raw = get(path)
        system = control(raw, metric)
        check(system == rows[TOTAL][:3], "CSV and filtered PDF totals disagree")
        sources[f"{metric}-control"] = source_record(path, raw, system)
    data = {"landing": LANDING, "locations": CAMPUSES, "term": "2026-10", "columns": COLUMNS,
            "units": {"Headcount": "primary appointment, persons", "FTE": "all positions, tenths"},
            "scope": "All location types and appointment fractions. Not campus-only teaching counts.",
            "facts": facts, "visible_minus_reported": balance, "sources": sources}
    validate(data)
    return data


def validate(data):
    check(data["landing"] == LANDING and data["term"] == "2026-10"
          and data["columns"] == COLUMNS and data["locations"] == CAMPUSES, "UCOP dimensions")
    check(data["units"] == {"Headcount": "primary appointment, persons", "FTE": "all positions, tenths"}
          and set(data["facts"]) == set(MEASURES) and len(data["sources"]) == 10, "UCOP measures")
    for metric in MEASURES:
        rows = data["facts"][metric]
        check(balances(rows, metric) == data["visible_minus_reported"][metric], "Residuals differ")
        for i in [0, 1, 2, 3, "control"]:
            record = data["sources"][f"{metric}-{i}"]
            selection = rows[TOTAL][:3] if i == "control" else {k: r[i] for k, r in rows.items()}
            check(record["url"] == url(metric, i) and record["selected_sha256"] == digest(selection),
                  "Source filter or totals changed")
    return [{"term": "2026-10", "location_types": "all", "faculty_groups": 3,
             "headcount_primary": True, "fte_tenths": True, "campus_only": False}]
