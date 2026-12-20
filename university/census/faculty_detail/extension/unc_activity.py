"""UNC-Chapel Hill institutional and departmental instructional activity. No names or rosters."""
from __future__ import annotations

from decimal import Decimal
import re
import unicodedata

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "unc_activity.json"
URL = {"2024-25": "https://bot.unc.edu/wp-content/uploads/sites/160/2025/09/September-24-2025-University-Affairs-Committee-Meeting-Book-PUBLIC_rev-092325.pdf", "2025-26": "https://bot.unc.edu/wp-content/uploads/sites/160/2026/09/September-23-2026-University-Affairs-Committee-Meeting-Book-PUBLIC-09.21.2026.pdf"}
# Page numbers are one-based within the board packet, not the printed report.
PAGES = {
    "2024-25": {"table1": 14, "definition": 15, "table2": 16, "table3": 17, "table4": [21, 22, 23, 24],
                "government_note": 18},
    "2025-26": {"table1": 33, "definition": 34, "table2": 35, "table3": 36, "table4": [41, 42, 43, 44],
                "government_note": 44},
}
METRICS = ["organized_course_sections", "student_credit_hours", "faculty_contact_hours"]
SHARES = ["teaching", "research_creative", "service", "clinical", "published_total"]
META = {
    "school_id": "unc.edu", "source_pages": PAGES, "scope": "University of North Carolina at Chapel Hill",
    "period": "Summer sessions, Fall, Spring. Institution-wide across levels.",
    "unique_instructors": "All individuals attributed teaching, including non-faculty and part-time instructors.",
    "workplans": "Separate population of faculty with required workload plans. No one-to-one matching.",
    "workplan_percent_columns": SHARES, "activity_columns": METRICS,
    "units": ["as published, may be fractional", "credit hours times transcript-designated students",
              "50-minute contact units, including equivalent or imputed time where relevant"],
    "ownership_2025-26": "Sections and student credit hours follow course owner. Contact hours for primarily "
                         "faculty instructors follow their appointing department, otherwise the course owner.",
    "dash": "Printed dash retained as null. Never treated as an observed zero.",
    "not_observed": ["individual availability", "all instructors teaching undergraduates only",
                     "per-unit distinct instructor counts", "unique course or room counts"],
}
ARTS = "Arts & Sciences"
MED = "Medicine"
HEALTH = "Public Health"
SCHOOLS = {ARTS, "Business", "Civic Life & Leadership", "Data Sci & Society", "Dentistry", "Education",
           "Government", "Graduate School", "Info & Libr Sci", "Journalism & Media", "Law", MED, "Nursing",
           "Pharmacy", HEALTH, "Social Work"}
PREFIX = {
    "Arts and Sciences Fine Arts ": [ARTS, "Fine Arts"], "Global Programs* ": [ARTS, "Global Programs"],
    "Global Programs ": [ARTS, "Global Programs"], "Humanities ": [ARTS, "Humanities"],
    "Natural Science & Math ": [ARTS, "Natural Science & Math"],
    "Social Sciences ": [ARTS, "Social Sciences"], "Undergraduate Educ ": [ARTS, "Undergraduate Educ"],
    "Medicine Basic Sciences ": [MED, "Basic Sciences"], "Clinical ": [MED, "Clinical"],
    "Public Health ": [HEALTH],
}


def number(text):
    check(re.fullmatch(r"\d{1,3}(?:,\d{3})*", text), text)
    return int(text.replace(",", ""))


def section_count(text):
    if text == "-":
        return None
    check(re.fullmatch(r"\d{1,3}(?:,\d{3})*(?:\.\d)?", text), text)
    return float(text.replace(",", ""))


def hours(text):
    return None if text == "-" else number(text)


def heading(pages, year):
    p = PAGES[year]
    basis = pages[p["definition"]]
    broad = number(re.search(r"Most of the ([\d,]+) unique instructors", basis)[1])
    plans = number(re.search(r"not just the ([\d,]+) faculty members", basis)[1])
    check(all(s in basis for s in ("50 minutes of scheduled class time", "750 minutes per credit hour",
                                  "least one student enrolled", "labs and recitations")), year)
    headline = pages[p["table2"]]
    check("Table 2." in headline and year in headline and "Regardless of FTE or Workload Status" in headline,
          "Institution: " + year)
    check("weighted by FTE" in headline, "School workplan weighting")
    gross = re.search(r"All Faculty & Instructor Contact Hours ([\d,.]+) ([\d,]+) ([\d,]+)", headline)
    return {"unique_instructors": broad, "workplan_population": plans,
            "institution": [section_count(gross[1]), number(gross[2]), number(gross[3])]}


def workloads(pages, year):
    p = PAGES[year]
    intro = pages[p["table1"]]
    check("Table 1." in intro and year in intro, "Workload year")
    specs = re.findall(r"(All|Medicine & Dentistry Only|All Others) \(N=([\d,]+)\) ((?:\d+% ){4}100%)", intro)
    check(len(specs) == 3, "Table 1")
    table1 = {key: [number(n), *[int(v[:-1]) for v in values.split()]] for key, n, values in specs}
    section = pages[p["table3"]].split("Total Percent Arts & Sciences ", 1)[1]
    section = re.split(r"(?<=100%) Schools with Additional", section)[0]
    table3 = {}
    scope = ARTS
    for m in re.finditer(r"([^%0-9]+?) ([\d,]+) ((?:\d+% ){4}100%)", section):
        name, raw, shares = m.groups()
        name = name.strip()
        if name == "Medicine Basic Sciences":
            scope = MED
            name = "Basic Sciences"
        if name == "Total":
            label, scope = scope, ""
        elif name == "University Total":
            label = name
        else:
            label = (scope + " / " if scope else "") + name
        check(label and label not in table3, label)
        table3[label] = [number(raw), *[int(v[:-1]) for v in shares.split()]]
    discrepancy = {}
    if year == "2025-26":
        text = pages[p["table3"]].split("Table 3.")[0].split("Service Workload.")[1]
        for label in ("Government", "Civic Life & Leadership"):
            value = int(re.search(re.escape(label) + r" \((\d+)%\)", text)[1])
            discrepancy[label] = {"narrative_percent": value, "table_service_percent": table3[label][3]}
    other = pages[p["government_note"]]
    adjustment = {}
    if year == "2025-26":
        hours_text = re.search(r"for the (\d+) programs and courses offered by the School of Government in FY 2025 "
                               r"were estimated at ([\d,]+) hours", other)
        adjustment = {"basis_fy": 2025, "programs": int(hours_text[1]),
                      "estimated_hours": number(hours_text[2])}
    else:
        value = int(re.search(r"increased the School of Government.s average teaching percentage "
                              r"of total workload to (\d+)%", other)[1])
        discrepancy["Government"] = {"narrative_percent": value, "table_teaching_percent": table3["Government"][1]}
    return {"table1": table1, "table3": table3, "narrative_differences": discrepancy,
            "government_supplement": adjustment or None}


def units(pages, year):
    """Keep one row per printed unit, retaining subtotal boundaries for additive checks."""
    rows = []
    path = []
    for page in PAGES[year]["table4"]:
        body = pages[page].split("Organized Course Sections Student Credit Hours Faculty Contact Hours ", 1)[1]
        if "University Total" in body:
            body = re.split(r"(?<=\d) Schools and Departments", body)[0]
        pattern = re.compile(r"(.+?) (-|[\d,]+\.\d) (-|[\d,]+) (-|[\d,]+)(?: |$)")
        end = 0
        for match in pattern.finditer(body):
            check(match.start() == end, "Unparsed text")
            end = match.end()
            printed, sections, credits, contact = match.groups()
            name = printed
            aggregate = name.endswith(" Total")
            if name == "University Total":
                check(not path, "University boundary")
                key = []
            elif name == "Division Total":
                check(len(path) == 2, "Division boundary")
                key, path = path, []
            elif aggregate:
                key = [name.removesuffix(" Total")]
                check(key[0] in {ARTS, MED, HEALTH} and (path == [HEALTH]) == (key[0] == HEALTH), name)
                path = []
            else:
                for prefix, parent in PREFIX.items():
                    if name.startswith(prefix):
                        check(not path, "Missing subtotal before " + name)
                        name, path = name.removeprefix(prefix), parent
                        break
                key = path + [name] if name != "Health Sciences" else [MED, name]
            check(not key or (key[0] in SCHOOLS and key[-1] and not re.search(r"\d", key[-1])), printed)
            rows.append({"page": page, "printed_label": printed, "path": key, "aggregate": aggregate,
                         "values": [section_count(sections), hours(credits), hours(contact)]})
        check(end == len(body), ("Unparsed unit", body[end:][:30]))
    return rows


def parse(pages, year):
    pages = {i: unicodedata.normalize("NFKC", s) for i, s in pages.items()}
    return {**heading(pages, year), **workloads(pages, year), "table4": units(pages, year)}


def reconcile(data):
    n, plans = data["unique_instructors"], data["workplan_population"]
    check(type(n) is int and type(plans) is int and n > 0 and plans > 0, "Populations")
    majors, faculty = data["table1"], data["table3"]
    check(set(majors) == {"All", "Medicine & Dentistry Only", "All Others"}, "Top-level workplans")
    check(majors["All"] == faculty["University Total"] and majors["All"][0] == plans, "Workplan totals")
    check(majors["Medicine & Dentistry Only"][0] == faculty[MED][0] + faculty["Dentistry"][0]
          == plans - majors["All Others"][0], "Medicine and Dentistry")
    rounded = {}
    for key, row in (*majors.items(), *faculty.items()):
        check(len(row) == 6 and row[0] > 0 and row[5] == 100 and
              all(type(x) is int and 0 <= x <= 100 for x in row[1:]), key)
        diff = sum(row[1:5]) - row[5]
        if diff:
            rounded[key] = diff
    grouped = {k: v for k, v in faculty.items() if " / " not in k and k != "University Total"}
    check(set(grouped) == (SCHOOLS - {"Graduate School", "Info & Libr Sci"}) | {"Info & Library Sci"},
          "Workplan schools")
    check(sum(v[0] for v in grouped.values()) == plans, "School workplan sum")
    for key in (ARTS, MED):
        check(faculty[key][0] == sum(row[0] for k, row in faculty.items() if k.startswith(key + " / ")), key)
    table = data["table4"]
    positions = {tuple(row["path"]): row for row in table}
    check(len(positions) == len(table) and positions[()]["values"] == data["institution"], "Table 4 scope")
    check({path[0] for path in positions if len(path) == 1} == SCHOOLS, "Instructional schools")
    estimates = []
    leaves, missing = 0, 0
    for path, row in positions.items():
        check(not path or path[:-1] in positions, path)
        items = row["values"]
        check(len(items) == 3 and all(v is None or type(v) in (int, float) and v >= 0 for v in items), path)
        check(type(row["aggregate"]) is bool, "Aggregate marker")
        children = [r["values"] for k, r in positions.items() if k and k[:-1] == path]
        check(bool(children) == row["aggregate"], path)
        if not children:
            leaves += 1
            missing += items.count(None)
            continue
        gaps, deviations = [], []
        for target, column in zip(items, zip(*children, strict=True), strict=True):
            present = [Decimal(str(x)) for x in column if x is not None]
            gaps.append(len(column) - len(present))
            delta = sum(present) - Decimal(str(target)) if present and target is not None else None
            deviations.append(float(delta) if delta is not None else None)
        estimates.append({"path": list(path), "child_count": len(children), "missing_child_counts": gaps,
                          "sum_observed_minus_printed": deviations})
    return {"leaf_rows": leaves, "leaf_dashes": missing, "workplan_percent_sum_minus_100": rounded,
            "table4_reconciliations": estimates,
            "annual_contact_hours_per_unique_instructor": round(data["institution"][2] / n, 6)}


def collect():
    import pymupdf
    sources, facts = {}, {}
    for year, url in URL.items():
        raw = get(url, maximum=18_000_000)
        p = PAGES[year]
        with pymupdf.open(stream=raw, filetype="pdf") as book:
            numbers = [p["table1"], p["definition"], p["table2"], p["table3"], *p["table4"], p["government_note"]]
            pages = {i: " ".join(book[i - 1].get_text().split()) for i in numbers}
        facts[year] = parse(pages, year)
        sources[year] = source_record(url, raw, facts[year])
    doc = {**META, "facts": facts, "sources": sources, "controls": {y: reconcile(v) for y, v in facts.items()}}
    validate(doc)
    return doc


def validate(doc):
    check(all(doc[k] == v for k, v in META.items()), "UNC definitions")
    check(set(doc["facts"]) == set(doc["sources"]) == set(doc["controls"]) == set(URL), "UNC packets")
    summaries = []
    for year, x in doc["facts"].items():
        src = doc["sources"][year]
        check(src["url"] == URL[year] and src["selected_sha256"] == digest(x), year)
        agg = reconcile(x)
        check(agg == doc["controls"][year], "UNC accounting")
        summaries.append({"term": year, "unique_instructors_all_levels": x["unique_instructors"],
                          "faculty_with_plans": x["workplan_population"], "printed_units_ex_total": agg["leaf_rows"],
                          "dash_cells": agg["leaf_dashes"], **dict(zip(METRICS, x["institution"], strict=True)),
                          "annual_contact_hours_per_unique_instructor": agg["annual_contact_hours_per_unique_instructor"]})
    return summaries


def progress_rows():
    doc = read(FILE)
    yield from progress(doc, validate(doc), "unc_annual_instructional_activity_all_levels", FILE,
                        "all_levels_and_equivalent_hours_no_person_or_course_schedules")


if __name__ == "__main__":
    cli(FILE, validate, collect)
