"""UCLA public APB enrollment and payroll, preserving two different units."""
from __future__ import annotations

import csv
from decimal import Decimal
import io
import re

from ..common import check, digest, get, source_record
from ..common import read as archived
from .audit import cli, progress, read

FILE = "ucla_profile.json"
ROOT = "https://public.tableau.ucla.edu/t/apb/views/"
HR = ROOT + "WORKFORCEWeb/Workforce"
URLS = {
    "enrollment": ROOT + "EnrollmentDashboardPublic/EnrollmentData.pdf?:showVizHome=no",
    "workforce": HR + ".csv",
    "printed": HR + ".pdf",
    "method": "https://apb.ucla.edu/file/7a4cbcc2-131f-4477-a8cf-3cc2cb3ecd90",
}
YEARS = [str(i) for i in range(2019, 2027)]
OCTOBERS = YEARS[3:]
GROUPS = ["Undergraduate Freshman", "Undergraduate Transfer", "Graduate", "Interns / Residents"]
STATUS = ["Total", "New", "Continuing/Returning"]
WORKFORCE = ["Ladder and Equivalent Faculty", "Clinical Faculty", "Other Faculty",
             "Lecturer", "Postdoctoral Scholar", "Medical Intern/Resident",
             "Other Academic - Non-Student", "All"]
SUBTOTAL = "Subtotal Academic - Non-Student"
META = {
    "school_id": "ucla.edu",
    "headcount": "https://apb.ucla.edu/campus-statistics/enrollment",
    "payroll": "https://apb.ucla.edu/campus-statistics/workforce",
    "headcount_scope": "Fall week 3, all schools, published student counts by entry route and status",
    "payroll_scope": "October, all organizations, Academic - Non-Student FTE, CSV All = " + SUBTOTAL,
    "enrollment_years": YEARS, "payroll_years": OCTOBERS,
}
METHOD = {"published": "2026-08-26", "first_accounting_period": "2026-10", "cap_per_employee": 1}


def cells(words, x, y, width):
    return [w[4] for w in words if abs(w[1] - y) < 2.4 and abs(w[0] - x) < width]


def value_at(words, x, y):
    hits = cells(words, x, y, 12)
    check(len(hits) == 1 and re.fullmatch(r"\d{1,3}(?:,\d{3})*", hits[0]), (x, y, hits))
    return int(hits[0].replace(",", ""))


def enrollment(text, words):
    check("Student Level All" in text and "School All" in text and "Show Quarters Fall" in text, "UCLA scope")
    check("Total Undergraduate Freshman Total New Continuing/Returning Transfer Total New Continuing/Returning "
          "Graduate Not Applicable Total New Continuing/Returning Interns / Residents Not Applicable Total New "
          "Continuing/Returning" in text, "UCLA status rows")
    check(cells(words, 52, 404, 10) == ["Undergraduate"] and
          cells(words, 118, 382, 6) == ["Freshman"] and cells(words, 120, 426, 6) == ["Transfer"],
          "UCLA entry routes")
    out = {}
    for i, year in enumerate(YEARS):
        x = 240 + 42.86 * i
        code = year[2:] + "-" + str(int(year) + 1)[2:]
        check(cells(words, x, 331, 8) == [code] and cells(words, x, 340, 8) == ["Fall"], year)
        entry = out[year] = {"Total": value_at(words, x, 353)}
        for j, group in enumerate(GROUPS):
            row = entry[group] = {}
            for k, status in enumerate(STATUS):
                y = 367 + 14.76 * (j * 3 + k)
                check(cells(words, 176, y, 16) == [status], group)
                row[status] = value_at(words, x, y)
    return out


def workforce(raw):
    table = csv.reader(io.StringIO(raw.decode("utf-8-sig")))
    check(next(table) == ["Period", "Workforce Category", "Sum of FTE/Headcount Measure"], "UCLA header")
    out = {year: {} for year in OCTOBERS}
    for term, key, number in table:
        year = term.removeprefix("Oct ")
        check(year in out and term == "Oct " + year and key in WORKFORCE and key not in out[year], term)
        check(re.fullmatch(r"\d{1,3}(?:,\d{3})*\.\d{1,9}", number), number)
        out[year][key] = number.replace(",", "")
    return out


def printed(text, words):
    check("Clinical Faculty FTE" in text and "Organization/Division All" in text,
          "UCLA FTE selection")
    out = {}
    for i, year in enumerate(OCTOBERS):
        x = 202 + 44.3 * i
        check(cells(words, x - 12, 135, 5) == ["Oct"] and cells(words, x, 135, 5) == [year], year)
        row = out[year] = {}
        for j, key in enumerate(WORKFORCE):
            y = 145.3 + j * 11.3
            label = " ".join(cells(words, 91, y, 86))
            check(label == (key if key != "All" else SUBTOTAL), label)
            row[key] = value_at(words, x, y)
    return out


def method(text, _words):
    check("Updated: August 26, 2026" in text and "Beginning with October 2026" in text and
          "based on accounting date rather than earn date" in text and
          "a cap of 1.0" in text, "UCLA payroll change")
    return METHOD.copy()


def extract(key, raw):
    if key == "workforce":
        return workforce(raw)
    import pymupdf
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        p = doc[0]
        return {"enrollment": enrollment, "printed": printed, "method": method}[key](
            " ".join(p.get_text().split()), p.get_text("words"))


def undergraduate(row, status="Total"):
    return sum(row[group][status] for group in GROUPS[:2])


def reconcile(values):
    check(values["method"] == METHOD, "UCLA payroll method")
    check(set(values["workforce"]) == set(values["printed"]) == set(OCTOBERS), "October series")
    check(set(values["enrollment"]) == set(YEARS), "Fall series")
    offsets = {}
    for year in OCTOBERS:
        exact = values["workforce"][year]
        rounded = values["printed"][year]
        check(set(exact) == set(rounded) == set(WORKFORCE), "FTE categories")
        for k, v in exact.items():
            check(isinstance(v, str) and re.fullmatch(r"\d+\.\d{1,9}", v) and
                  type(rounded[k]) is int and round(Decimal(v)) == rounded[k], k)
        gap = sum(Decimal(exact[k]) for k in WORKFORCE[:-1]) - Decimal(exact["All"])
        check(abs(gap) <= Decimal("0.000000001"), "FTE discrepancy")
        offsets[year] = format(gap, ".9f")
    for row in values["enrollment"].values():
        check(set(row) == set(GROUPS + ["Total"]) and type(row["Total"]) is int, "Level rows")
        for group in GROUPS:
            item = row[group]
            check(set(item) == set(STATUS) and all(type(v) is int and v >= 0 for v in item.values()), group)
            check(item["Total"] == item["New"] + item["Continuing/Returning"], "Enrollment status")
        check(sum(row[group]["Total"] for group in GROUPS) == row["Total"], "All students")
    differences = {"seven_categories_minus_subtotal_fte": offsets}
    for source, file in (("ucop", "../uc.json"), ("cds", "../cds.json")):
        control = {}
        for record in archived(file):
            if record["school_id"] != "ucla.edu":
                continue
            year = str(record["fall_year"]) if source == "ucop" else record["edition"][:4]
            row = values["enrollment"][year]
            control[year] = {
                "ug": undergraduate(row) - record["undergraduates"],
                "all_including_interns_residents": row["Total"] - record["students_total"],
                "all_excluding_interns_residents": row["Total"] - row[GROUPS[3]]["Total"] - record["students_total"],
            }
        check(set(control) == ({"2024", "2025"} if source == "ucop" else {"2025"}), "UCLA controls")
        differences["apb_minus_" + source] = control
    return differences


def collect():
    sources, facts = {}, {}
    for key, url in URLS.items():
        raw = get(url)
        facts[key] = extract(key, raw)
        sources[key] = source_record(url, raw, facts[key])
    data = {**META, "facts": facts, "sources": sources, "differences": reconcile(facts)}
    validate(data)
    return data


def validate(data):
    check(all(data[k] == v for k, v in META.items()), "APB metadata")
    values = data["facts"]
    check(set(values) == set(data["sources"]) == set(URLS), "Source selection")
    for k, url in URLS.items():
        src = data["sources"][k]
        check(src["url"] == url and src["selected_sha256"] == digest(values[k]), k)
    check(data["differences"] == reconcile(values), "UCLA differences")
    row = values["enrollment"]["2026"]
    staff = values["workforce"]["2026"]
    return [
        {"term": "2026-fall", "undergraduates": undergraduate(row), "new_ug": undergraduate(row, "New"),
         "entry_routes": 2, "fall_snapshots": len(YEARS), "academic_year_by_major": False},
        {"term": "2026-10", "workforce_categories": 7, "nonstudent_academic_subtotal_fte": float(staff["All"]),
         "october_snapshots": len(OCTOBERS), "payroll_method_changed": True, "ug_teaching_load": False},
    ]


def progress_rows():
    data = read(FILE)
    a, b = validate(data)
    yield from progress(data, [a], "ucla_apb_entry_route", FILE, "entry_route_without_major_or_class_level")
    yield from progress(data, [b], "ucla_apb_payroll", FILE, "payroll_fte_without_course_assignments")


if __name__ == "__main__":
    cli(FILE, validate, collect)
