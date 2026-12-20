"""Stanford IR&DS Professoriate, overlapping schools and distinct tenure totals."""
from __future__ import annotations

import re

from .common import check, digest, get, source_record

BASE = "https://tableau.stanford.edu/t/IRDS/views/Faculty/ProfessoriateFacultyby"
URLS = {k: BASE + view + ".pdf?:showVizHome=no" for k, view in
        [("school", "School"), ("tenure", "TenureStatus")]}
LANDINGS = {k: "https://irds.stanford.edu/data-findings/professoriate-faculty-" + ending
            for k, ending in [("school", "school"), ("tenure", "tenure-status")]}
YEARS = [f"{i}-{(i + 1) % 100:02d}" for i in range(2016, 2026)]
COLUMNS = {"school": ["Earth", "Sustainability", "Engineering", "Business", "Education", "Law",
                      "Humanities & Sciences", "Medicine", "Other", "Total"],
           "tenure": ["Tenure Line, Tenured", "Tenure Line, Not Tenured", "Other",
                      "University Medical Line", "Total"]}
# x-coordinate boundaries and y bounds of header and rows in each one-page PDF.
GRID = {
    "school": ([74, 99, 137, 170, 203, 237, 270, 305, 339, 369, 406], 629, 642, 747),
    "tenure": ([179, 235, 296, 354, 416, 470], 350, 374, 561),
}


def extract(raw, key):
    import pymupdf
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        check(len(doc) == 1, key)
        words = [(x, y, t) for x, y, _, _, t, *_ in doc[0].get_text("words")]
    edges, top, start, end = GRID[key]
    bands = list(zip(edges, edges[1:]))
    labels = [" ".join(t for x, y, t in sorted(words, key=lambda w: (round(w[1]), w[0]))
                       if l <= x < r and top <= y < start) for l, r in bands]
    check(labels == COLUMNS[key], f"Stanford columns changed: {labels}")
    years = sorted((y, t) for x, y, t in words if x < edges[0] and start < y < end)
    check([k for _, k in years] == YEARS, "Stanford periods changed")
    result = {}
    for y, year in years:
        row = []
        for l, r in bands:
            vals = [txt for x, b, txt in words if l <= x < r and abs(b - y) < 2]
            if vals:
                check(len(vals) == 1 and re.fullmatch(r"\d{1,3}(?:,\d{3})*", vals[0]),
                      "Stanford count")
                row.append(int(vals[0].replace(",", "")))
            else:
                row.append(None)
        result[year] = row
    return result


def reconcile(year, school, tenure):
    check(len(school) == len(COLUMNS["school"]) and len(tenure) == len(COLUMNS["tenure"]),
          "Stanford dimensions")
    blank = 1 if year < "2022-23" else 0
    check(school[blank] is None and all(type(v) is int and v >= 0 for pos, v in enumerate(school)
                                        if pos != blank)
          and all(type(v) is int and v >= 0 for v in tenure), "Stanford unavailable cells changed")
    check(school[-1] == tenure[-1] == sum(tenure[:-1]), "Stanford distinct headcount discrepancy")
    excess = sum(v for v in school[:-1] if v is not None) - school[-1]
    check(0 <= excess <= school[2], "Stanford cross-listed count")
    return excess


def collect():
    facts, sources = {}, {}
    for key, url in URLS.items():
        raw = get(url)
        facts[key] = extract(raw, key)
        sources[key] = source_record(url, raw, facts[key])
    data = {"school_id": "stanford.edu", "methodology": LANDINGS,
            "unit": "Professoriate headcount, September 1, primary appointment",
            "sources": sources, "columns": COLUMNS, "facts": facts,
            "school_sum_minus_distinct": {
                y: reconcile(y, facts["school"][y], facts["tenure"][y]) for y in YEARS}}
    validate(data)
    return data


def validate(data):
    check(data["school_id"] == "stanford.edu" and data["columns"] == COLUMNS
          and data["methodology"] == LANDINGS, "Stanford data dictionary")
    for key, url in URLS.items():
        values = data["facts"][key]
        record = data["sources"][key]
        check(set(values) == set(YEARS) and record["url"] == url and
              record["selected_sha256"] == digest(values), key)
    result = []
    for y in YEARS:
        excess = reconcile(y, data["facts"]["school"][y], data["facts"]["tenure"][y])
        check(excess == data["school_sum_minus_distinct"][y], "Stanford overlap changed")
        result.append({"term": y, "unit_counts_present": 8, "tenure_groups": 4,
                       "school_sum_minus_distinct": excess})
    return result
