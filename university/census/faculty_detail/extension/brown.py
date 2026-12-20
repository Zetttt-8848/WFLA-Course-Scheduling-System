"""Brown CDS and public Courses Factbook. Never infer class capacity or individual records."""
from __future__ import annotations

import csv
from decimal import Decimal
import io
import re

from ..common import check, digest, get, source_record
from .audit import cli, progress, read
from .class_size import BANDS, analyze

FILE = "brown.json"
BASE = "https://tableau.brown.edu/t/PublicContent/views/"
CDS = BASE + "CommonDataSet/I-FacultyClassSize"
COURSES = BASE + "CoursesFactbook/"
PDF = ".pdf?:showVizHome=no"
CSV = ".csv?:showVizHome=no"
LEVELS = ["All", "Undergraduate", "Graduate"]
URLS = {
    "cds": CDS + PDF, "bands": CDS + CSV, "course_counts": COURSES + "Counts" + PDF,
    "divisions": COURSES + "Counts" + CSV,
    **{k: COURSES + "Enrollments" + PDF + ("&Student%20Level=" + k if k != "All" else "") for k in LEVELS},
}
YEARS = [f"{y}-{y-1999}" for y in range(2016, 2026)]
AREAS = ["Humanities", "Life and Medical Sciences", "Physical Sciences", "Social Sciences"]
META = {
    "school_id": "brown.edu", "cds_landing": "https://oir.brown.edu/institutional-data/common-data-set",
    "courses_landing": "https://oir.brown.edu/institutional-data/factbooks/courses",
    "cds_term": "2025-fall", "class_section_bands": BANDS,
    "course_years": YEARS, "course_selection": "Primary Meeting, Fall & Spring",
    "enrollment_unit": "Course enrollments across all course levels, split by student level",
    "course_unit": "Distinct count of Course Reference Number, all course levels",
}


def csv_rows(raw):
    return list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))


def parse_counts(raw):
    rows = csv_rows(raw)
    check(rows[0] == ["Academic Year Reporting", "Discipline for Report", "Course Level for Report",
                      "Course Type", "Distinct count of Course Reference Number",
                      "% of Total Distinct count of Course Reference Number"], "Brown course fields")
    out = {y: {} for y in YEARS}
    for year, key, level, kind, n, pct in rows[1:]:
        check(year in YEARS and key in AREAS and level == "*" and kind == "Primary Meeting"
              and key not in out[year] and pct.endswith("%"), "Brown course scope")
        out[year][key] = {"distinct_crn": int(n.replace(",", "")), "percent": pct[:-1]}
    return out


def parse_bands(raw):
    rows = csv_rows(raw)
    check(rows[0] == ["Class Sections Label", "Undergraduate Class Size", "Fall Term for Class Size",
                      "Count (Class Size)"], "I3 bands")
    out = {}
    for label, band, term, count in rows[1:]:
        k = "Total" if band == "All" else band
        check(k in BANDS and k not in out and term == "Fall 2025" and label == "Class Sections", label)
        out[k] = int(count.replace(",", ""))
    return [out[k] for k in BANDS]


def grid(words, left, right, top, bottom):
    return [w[4] for w in sorted(words) if left <= w[0] < right and top <= w[1] < bottom]


def numbers(words, left, right, top, bottom, length):
    output = [int(x.replace(",", "")) for x in grid(words, left, right, top, bottom)
              if re.fullmatch(r"\d+(?:,\d{3})*", x)]
    check(len(output) == length, (top, output))
    return output


def cds(text, words):
    check("Brown University Common Data Set 2025-2026" in text and "I3 Undergraduate Class Size" in text
          and "Full-Time Part-Time Total A Total number of instructional faculty" in text
          and "I1 Number of Instructional Faculty Members in Each Category for Fall 2025" in text, "Brown CDS")
    check("Undergraduate Class Size " + " ".join(BANDS) in text, "I3 fields")
    faculty = numbers(words, 103, 145, 73, 76, 3)
    return {"instructional_staff": dict(zip(("full_time", "part_time", "total"), faculty, strict=True)),
            "sections": numbers(words, 53, 128, 164, 167, 8)}


def annual(text, words, key):
    check("2025-2026 Click on count" in text and "Select Course Type Primary Meeting" in text
          and "Select Terms Fall & Spring" in text and "Summer 2021 courses" in text, key)
    if key == "course_counts":
        check("Select Course Level All" in text and "Number of Courses by Division and Academic Year" in text, key)
    else:
        check("Select Student Level " + key + " Select Terms" in text and
              "Course Enrollments by Division and Academic Year" in text, key)
    check(grid(words, 40, 307, 399, 404) == YEARS, key + " years")
    totals = numbers(words, 40, 307, 284, 386, len(YEARS))
    check("Humanities" in text and "Life & Medical Sciences" in text and "Physical Sciences" in text
          and "Social Sciences" in text, "Brown divisions")
    latest = numbers(words, 40, 307, 258, 270, 5)
    return {"year_totals": totals, "latest": dict(zip(AREAS + ["University"], latest, strict=True))}


def extract(raw, key):
    if key == "bands":
        return parse_bands(raw)
    if key == "divisions":
        return parse_counts(raw)
    import pymupdf
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        p = doc[0]
        text = " ".join(p.get_text().split())
        words = p.get_text("words")
        return cds(text, words) if key == "cds" else annual(text, words, key)


def reconcile(facts):
    staff = facts["cds"]["instructional_staff"]
    check(all(type(n) is int and n > 0 for n in staff.values())
          and staff["full_time"] + staff["part_time"] == staff["total"], "Brown I1")
    check(facts["cds"]["sections"] == facts["bands"], "Brown section alignment")
    info = analyze(facts["bands"])
    check(info["complete_bands_and_total"], "Brown I3")
    for key in [*LEVELS, "course_counts"]:
        view = facts[key]
        check(len(view["year_totals"]) == len(YEARS) and set(view["latest"]) == {*AREAS, "University"},
              "Brown coverage")
        check(all(type(n) is int and n > 0 for n in [*view["year_totals"], *view["latest"].values()]), key)
        check(view["year_totals"][-1] == view["latest"]["University"], key + " latest")
        if key in LEVELS:
            check(sum(view["latest"][k] for k in AREAS) == view["latest"]["University"], key)
    for area in AREAS:
        check(facts["Undergraduate"]["latest"][area] + facts["Graduate"]["latest"][area] ==
              facts["All"]["latest"][area], area)
    check(set(facts["divisions"]) == set(YEARS), "Years")
    differences = {}
    for i, year in enumerate(YEARS):
        check(facts["Undergraduate"]["year_totals"][i] + facts["Graduate"]["year_totals"][i] ==
              facts["All"]["year_totals"][i], year + " student levels")
        group = facts["divisions"][year]
        check(set(group) == set(AREAS), year + " course coverage")
        total = facts["course_counts"]["year_totals"][i]
        for k, row in group.items():
            n = row["distinct_crn"]
            check(type(n) is int and n > 0 and
                  abs(Decimal(row["percent"]) - Decimal(100 * n) / total) <= Decimal("0.000000001"),
                  year + " course share " + k)
            if year == YEARS[-1]:
                check(facts["course_counts"]["latest"][k] == n, k)
        differences[year] = sum(group[k]["distinct_crn"] for k in AREAS) - total
    return {"division_crn_sum_minus_university": differences, "section_estimates": info}


def collect():
    sources, facts = {}, {}
    for k, url in URLS.items():
        raw = get(url)
        facts[k] = extract(raw, k)
        sources[k] = source_record(url, raw, facts[k])
    data = {**META, "facts": facts, "sources": sources, "controls": reconcile(facts)}
    validate(data)
    return data


def validate(data):
    check(all(data[k] == v for k, v in META.items()), "Brown metadata")
    facts = data["facts"]
    check(set(facts) == set(data["sources"]) == set(URLS), "Brown sources")
    for k, url in URLS.items():
        src = data["sources"][k]
        check(src["url"] == url and src["selected_sha256"] == digest(facts[k]), k)
    check(data["controls"] == reconcile(facts), "Brown controls")
    return [
        {"term": "2025-fall", "sections": facts["bands"][-1], "size_bands": 7, "subsections_complete": False,
         "instructional_staff": facts["cds"]["instructional_staff"]["total"]},
        {"term": "2025-26", "undergraduate_enrollments": facts["Undergraduate"]["latest"]["University"],
         "graduate_enrollments": facts["Graduate"]["latest"]["University"],
         "distinct_crn": facts["course_counts"]["latest"]["University"],
         "areas": len(AREAS), "years": len(YEARS)},
    ]


def progress_rows():
    data = read(FILE)
    staff, courses = validate(data)
    yield from progress(data, [staff], "brown_cds_i1_i3", FILE,
                        "instructional_staff_and_size_bands_without_ug_appointments")
    yield from progress(data, [courses], "brown_primary_enrollments", FILE,
                        "course_enrollments_not_student_headcounts_or_individual_demand")


if __name__ == "__main__":
    cli(FILE, validate, collect)
