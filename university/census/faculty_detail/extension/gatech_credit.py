"""Credit hours attempted, by GT course instruction level and USG fund group."""

from __future__ import annotations

from decimal import Decimal
from fractions import Fraction
import re

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "gatech_credit.json"
LANDING = "https://www.usg.edu/research/credit-hours/"
URLS = {
    "C1": "https://pxl-usgedu.terminalfour.net/prod01/channel_4/media/usg/research/documents/C1_ADMCE203---Credit-Hours-Generated-by-Budget-Program-Area_20272.pdf",
    "FY": "https://pxl-usgedu.terminalfour.net/prod01/channel_4/media/usg/research/documents/FY26_ADMCE206---Curriculum-Inventory-Report-by-Budget-Program-Areas.pdf",
    "C1_summary": "https://pxl-usgedu.terminalfour.net/prod01/channel_4/media/usg/research/documents/C1_ADMCE208---Semester-Credit-Hours-Summary_20272.pdf",
    "F25_summary": "https://pxl-usgedu.terminalfour.net/prod01/channel_4/media/usg/research/ADMCE208_20262_all.pdf",
    "FY_summary": "https://pxl-usgedu.terminalfour.net/prod01/channel_4/media/usg/research/documents/FY26_ADMCE208---Semester-Credit-Hours-Summary.pdf",
    "definitions": "https://pxl-usgedu.terminalfour.net/prod01/channel_4/media/usg/research/documents/ADC-Functional-and-Technical-Definitions-of-Derived-Variables.pdf",
}
GT = "Georgia Institute of Technology"
COLS = ("Lower", "Upper", "Grad/Prof", "Total")
SCOPE = {
    "C1": ["Fall 2026 Census 1", "Fall 2025 Census 1"],
    "FY": ["Summer 2025", "Spring 2026", "Fall 2025", "Fiscal Year 2026"],
}
SUMMARY = {
    "C1_summary": ("Fall 2026 Census 1 Courses Only", SCOPE["C1"][0]),
    "F25_summary": ("Fall 2025 All Courses", SCOPE["FY"][2]),
    "FY_summary": ("Fiscal Year 2026 All Courses", SCOPE["FY"][3]),
}
GROUPS = ("Group 1", "Group 2", "Group 3", "Group 4", "Group 5")
FIELDS = ["current", "previous", "difference", "pct_change", *COLS[:3]]
DEF = {"edition": "December 2026", "hours": "attempted", "Lower": [10, 20, 21, 22],
       "Upper": [30, 31, 32], "Grad/Prof_minimum": 50, "fund_groups": [1, 2, 3, 4, 5, 7],
       "separate_census1_military_group": 7}


def _number(token):
    check(re.fullmatch(r"(?:\d{1,3}(?:,\d{3})*|\d+)(?:\.\d+)?", token), token)
    d = Decimal(token.replace(",", ""))
    return str(int(d)) if d == int(d) else format(d.normalize(), "f")


def _groups(text, key):
    first = key == "C1"
    check(text.count(GT) == 1 and "Lower Upper Grad/Prof Total" in text, "GT and course level headers")
    if first:
        check("Fall Semester 2026" in text and "Census 1 Courses Only" in text and
              "Fall Semester 2025" in text, "C1 comparator")
        order = ("Fall Semester 2026", "Fall Semester 2025")
    else:
        check("Fiscal Year 2026" in text and "Sponsored and Military hours are excluded" in text, "FY scope")
        order = SCOPE[key]
    dates = re.findall(r"Total Student Credit Hours (Fall Semester 202[56]|(?:Summer|Fall) 2025|"
                       r"Spring 2026|Fiscal Year 2026)", text)
    check(dates == list(order), "Unexpected period order")
    label = r"(Group [1-5]|Subtotal|Military|Overall - Total|Total)"
    number = r" ([\d,.]+)"
    hits = re.findall(label + number * 4, text.split("Explanation of Course Groupings")[0])
    labels = [*GROUPS, "Subtotal", "Military", "Subtotal", "Overall - Total"] if first else [*GROUPS, "Total"]
    check([r[0] for r in hits] == labels * len(order), "Header or table drift")
    result = {}
    for i, period in enumerate(SCOPE[key]):
        rows = {}
        for j, (label, *vals) in enumerate(hits[i * len(labels):(i + 1) * len(labels)]):
            field = ("Military subtotal" if j == 7 else "Budget total" if j == 5 else label)
            rows[field] = [_number(v) for v in vals]
        result[period] = rows
    return result


def _summary(text, key):
    check(text.count(GT) == 1 and SUMMARY[key][0] in text and "Lower Upper Grad/Prof" in text, key)
    row = text.split(GT)[1].split(" Georgia State University ")[0].split()
    check(len(row) == len(FIELDS) and row[3].endswith("%"), "Summary heading")
    row[3] = row[3][:-1]
    return dict(zip(FIELDS, map(_number, row)))


def parse(raw, key):
    import pymupdf
    check(raw.startswith(b"%PDF-"), "Expected PDF")
    with pymupdf.open(stream=raw, filetype="pdf") as d:
        def page(n):
            return " ".join(d[n-1].get_text().split())

        if key == "definitions":
            check("Last Update: December 2026" in page(1) and
                  "attempted credit hours by fund group and level" in page(6) and
                  "Group 7 (Military)" in page(9), "Definition version")
            for label, vals in [("Lower Level", "equal to 10, 20, 21, 22"),
                                ("Upper Level", "equal to 30, 31, 32"),
                                ("Grad/Prof", "greater than or equal to 50")]:
                check(label + ": Fund Group 1, 2, 3, 4, 5, 7 and Course_Instruction_Level_Code " + vals
                      in page(9), label)
            return DEF
        if key in SCOPE:
            return _groups(page(2), key)
        return _summary(page(1), key)


def _q(v):
    check(type(v) is str and v == _number(v), "Canonical nonnegative decimal")
    return Fraction(v)


def _vector(row):
    return list(map(_q, row))


def _sum(rows):
    return [sum(col) for col in zip(*rows)]


def _diff(a, b):
    return [x - y for x, y in zip(a, b)]


def controls(facts):
    check(set(facts) == set(URLS) and facts["definitions"] == DEF, "Source list")
    tables = {}
    for family, periods in SCOPE.items():
        check(set(facts[family]) == set(periods), "Missing period")
        keys = [*GROUPS, "Budget total"]
        if family == "C1":
            keys += ["Military", "Military subtotal", "Overall - Total"]
        for t in periods:
            rows = facts[family][t]
            check(set(rows) == set(keys), t)
            x = {k: _vector(v) for k, v in rows.items()}
            check(all(len(row) == 4 and sum(row[:3]) == row[3] for row in x.values()), "Horizontal total")
            check(_sum(x[k] for k in GROUPS) == x["Budget total"], "Group total")
            if family == "C1":
                check(x["Military"] == x["Military subtotal"] and
                      _sum([x["Military"], x["Budget total"]]) == x["Overall - Total"], "Separate military")
            tables[t] = x
    for k, v in tables["Fiscal Year 2026"].items():
        check(_sum(tables[t][k] for t in SCOPE["FY"][:3]) == v, "Summer + fall + spring")
    for k, (_, term) in SUMMARY.items():
        check(set(facts[k]) == set(FIELDS), "Summary fields")
        a, b, diff, percent, *col = (_q(facts[k][f]) for f in FIELDS)
        check(col + [a] == tables[term]["Budget total"], "Independent summary")
        check(b > 0 and a - b == diff and abs(100 * diff / b - percent) <= Fraction(1, 20), "Year-over-year")
        if k == "C1_summary":
            check(b == tables["Fall 2025 Census 1"]["Budget total"][3], "Previous fall")
    return {
        "fall_2025_all_minus_census1": {
            key: [str(v) for v in _diff(tables["Fall 2025"][key], tables["Fall 2025 Census 1"][key])]
            for key in [*GROUPS, "Budget total"]},
        "undergraduate_level_budget_hours": {
            t: str(sum(x["Budget total"][:2])) for t, x in tables.items()},
    }


def collect():
    facts, sources = {}, {}
    for name, url in URLS.items():
        raw = get(url)
        facts[name] = parse(raw, name)
        sources[name] = source_record(url, raw, facts[name])
    return {"school_id": "gatech.edu", "landing": LANDING, "columns": list(COLS),
            "sources": sources, "facts": facts, "controls": controls(facts)}


def validate(d):
    check((d["school_id"], d["landing"], d["columns"]) == ("gatech.edu", LANDING, list(COLS)), "Scope")
    check(set(d["sources"]) == set(URLS), "Files")
    for name, url in URLS.items():
        s = d["sources"][name]
        check((s["url"], s["selected_sha256"]) == (url, digest(d["facts"][name])), name)
    check(d["controls"] == controls(d["facts"]), "Credit reconciliation")
    return [{"term": term, "course_group_level_cells": 15,
             "budget_lower_plus_upper_attempted_hours": d["controls"]["undergraduate_level_budget_hours"][term],
             "budget_total_hours": d["facts"][fam][term]["Budget total"][3],
             "all_courses_reporting_window": fam == "FY", "unique_students": None,
             "undergraduate_student_hours": None, "instructor_hours": None}
            for fam in SCOPE for term in SCOPE[fam]]


def credit_level(code):
    """Course instruction level only. Unclassified codes stay unclassified."""
    if code is None:
        return None
    check(type(code) is int and 0 <= code <= 99, "Two-digit instruction level")
    if code in DEF["Lower"]:
        return "Lower"
    if code in DEF["Upper"]:
        return "Upper"
    return "Grad/Prof" if code >= DEF["Grad/Prof_minimum"] else None


def matrix(term="Fall 2026 Census 1"):
    d = read(FILE)
    validate(d)
    check(any(term in periods for periods in SCOPE.values()), "Unknown term or missing census qualifier")
    family = "C1" if term in SCOPE["C1"] else "FY"
    t = d["facts"][family][term]
    return {"term": term, "columns": list(COLS[:3]), "budget": {k: t[k][:3] for k in GROUPS},
            "separate_military": t["Military"][:3] if family == "C1" else None,
            "budget_total": t["Budget total"], "student_standing": None}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "gatech_usg_course_credit_hours", FILE,
                        "attempted_course_credits_not_headcounts_or_teacher_time_census_windows_overlap")


if __name__ == "__main__":
    cli(FILE, validate, collect)
