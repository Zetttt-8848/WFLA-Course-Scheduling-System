"""Dartmouth school staffing and two separate published undergraduate margins."""
from __future__ import annotations

import re
from urllib.parse import quote

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "dartmouth.json"
INDEX = "https://www.dartmouth.edu/oir/data-reporting/factbook/"
BASE = "https://public.tableau.com/views/ENROLLMENT_0/"
DIVISIONS = ["Arts & Humanities", "Interdisciplinary Programs", "Sciences", "Social Sciences"]
DEPARTMENT_TOTALS = [14, 15, 8, 7]
LEVELS = ["First-Year", "Second-Year", "Third-Year", "Fourth-Year", "Other (5th Yr +)", "Undergraduate Total"]
FALLS = [str(i) for i in range(2017, 2027)]
YEARS = FALLS[3:]
SCHOOLS = ["Arts & Sciences", "Guarini", "Geisel", "Thayer", "Tuck"]
TENURE = ["Tenure", "Tenure-Track", "Non-Tenure-Track", "Total"]
URLS = {
    "card": INDEX + "fall_2025_factcard.pdf",
    "classes": BASE + "FallSummary.pdf?:showVizHome=no",
    **{k: BASE + "TrendsUGMajors.pdf?:showVizHome=no&Academic%20Division=" + quote(k) for k in DIVISIONS},
}
META = {
    "school_id": "dartmouth.edu", "enrollment_landing": INDEX + "enrollment.html",
    "card_edition": "2025 Fact Card", "tenure_columns": TENURE,
    "faculty_scope": "Headcount excludes Geisel faculty outside Dartmouth payroll. Guarini tenure lines in Arts & Sciences.",
    "class_years": FALLS, "declared_years": YEARS,
    "major_scope": "Declared undergraduate majors. Class not observed jointly. BE reported separately.",
    "blank": "No printed count in this cell. Not imputed as zero.",
}


def number(items, label):
    check(len(items) == 1 and re.fullmatch(r"\d+(?:,\d{3})*", items[0]), label)
    return int(items[0].replace(",", ""))


def row(words, y, left, right, tolerance=1.8):
    return [w[4] for w in sorted(words) if left <= w[0] < right and abs(y - w[1]) <= tolerance]


def classes(text, words):
    check("Fall 2026 Enrollment by School" in text and "Year 2026 School All Student Type All" in text and
          "Undergraduate Fall Enrollment by Class, Headcount" in text, "Dartmouth FallSummary selection")
    check(row(words, 439, 105, 410) == FALLS, "Fall order")
    check(row(words, 406, 40, 100) == ["Grand", "Total"] and
          "Undergraduate Arts & Sciences Guarini School of Graduate and Advanced Studies Geisel School of Medicine "
          "Thayer School of Engineering Tuck School of Business" in text, "School order")
    totals = {k: number(row(words, 406, 171 + 46 * i, 191 + 46 * i), k) for i, k in enumerate(SCHOOLS)}
    levels = {}
    for label, y in zip(LEVELS, [447, 457, 467, 476, 486, 496], strict=True):
        check(" ".join(row(words, y, 38, 100)) == label, label)
        levels[label] = [number(row(words, y, 111 + 29 * j, 130 + 29 * j), label) for j in range(len(FALLS))]
    return {"levels": levels, "school_totals_2026": totals}


def series(words, y, xs):
    values = []
    for x in xs:
        hits = row(words, y, x - 7, x + 7)
        values.append(number(hits, (x, y)) if hits else None)
    return values


def declared(words, text, division):
    check("Declared Majors of Undergraduate Students Displaying Headcount" in text and
          "2025 2026 " + division in text and "Department All Major All" in text, division)
    headings = sorted((w[0], w[4]) for w in words if abs(w[1] - 269) < 2 and w[0] > 200)
    check([v for _, v in headings] == YEARS, "Major year order")
    xs = [x for x, _ in headings]
    totals = sorted(w[1] for w in words if w[4] == "Grand" and w[0] < 47 and w[1] > 275)
    check(len(totals) == (2 if division == "Sciences" else 1), "Cropped " + division)
    grand_y = totals[0]
    labels = sorted(w[1] for w in words if 164 < w[0] < 166 and 274 < w[1] < grand_y)
    groups = {}
    items = None
    for y in labels:
        department = " ".join(row(words, y, 90, 163))
        if department:
            check(department not in groups and items is None, department)
            items = groups[department] = {"fields": {}}
        label = " ".join(row(words, y, 163, 231))
        check(items is not None and label and label not in items["fields"], label)
        line = series(words, y, xs)
        if label == "Dept. Total":
            items["total"] = line
            items = None
        else:
            items["fields"][label] = line
    check(items is None, "Incomplete department")
    division_y, = [w[1] for w in words if w[4] == "Division" and 92 < w[0] < 94 and 275 < w[1] < grand_y]
    check(row(words, division_y, 91, 160) == ["Division", "Total"], "Division total missing")
    out = {"departments": groups, "division_total": series(words, division_y, xs),
           "grand_total": series(words, grand_y, xs)}
    if division == "Sciences":
        check("Bachelor of Engineering Enrollment Displaying Headcount" in text, "BE scope")
        headers = sorted((w[0], w[4]) for w in words if grand_y + 4 < w[1] < totals[1] and w[4] in YEARS)
        check([v for _, v in headers] == YEARS, "BE order")
        centers = [x for x, _ in headers]
        y, = [w[1] for w in words if w[4] == "Engineering" and 92 < w[0] < 94
              and grand_y + 4 < w[1] < totals[1] - 3]
        out["be_separate"] = {"Engineering Sciences": series(words, y, centers),
                              "Grand Total": series(words, totals[1], centers)}
    return out


# Each row of the school charts uses its own local axis. Anchor the observed counts
# and use the legend percentages and the independent campus totals as controls.
FACULTY_POINTS = {
    "Arts & Sciences": [(1153, 5381), (1005, 5466), (946, 5523), (695, 5303)],
    "Guarini": [None, None, None, (716, 5745)],
    "Geisel": [(895, 6032), (895, 6085), (1127, 6138), (693, 5958)],
    "Thayer": [(1626, 5448), (1412, 5531), (1626, 5586), (1305, 5370)],
    "Tuck": [(1747, 5943), (1656, 6028), (1717, 6085), (1308, 5862)],
    "All": [(159, 5552), (316, 5491), (440, 5570), (263, 5615)],
}
LEGEND = {
    "Arts & Sciences": (885, 5589), "Guarini": (924, 5823), "Geisel": (884, 6225),
    "Thayer": (1482, 5680), "Tuck": (1484, 6195), "All": (205, 5722),
}
TOP = ["Economics", "Government", "Computer Science", "Engineering Sciences", "Biology"]


def fact_card(text, words):
    check("2025 Fact Card" in text and "Excludes Geisel faculty not on Dartmouth payroll" in text and
          "Tenured and Tenure-Track Guarini Professors are a part of the faculty of Arts & Sciences" in text,
          "Dartmouth faculty scope")
    check("Primary major used for Division" in text and "counted once for each major" in text,
          "Dartmouth declarations")
    faculty, percentages = {}, {}
    for school, points in FACULTY_POINTS.items():
        faculty[school] = [number(row(words, pt[1], pt[0] - 4, pt[0] + 4), pt) if pt else None for pt in points]
        x, y = LEGEND[school]
        labels = []
        for idx in ([2] if school == "Guarini" else range(3)):
            line = row(words, y, x - 5, x + 205, 3)
            check(line[0] == TENURE[idx] and re.fullmatch(r"\(\d+%\)", line[1]), school)
            labels.append(int(line[1][1:-2]))
            y += 36
        percentages[school] = labels
    schools = {name: number(row(words, 312, x - 7, x + 7), name) for name, x in zip(
        SCHOOLS, (833, 1066, 1287, 1498, 1702), strict=True)}
    schools["All"] = number(row(words, 821, 80, 120), "All")
    divisions, top = {}, {}
    for div, y in zip(DIVISIONS, [1461, 1504, 1547, 1590], strict=True):
        line = row(words, y, 470, 850, 3)
        check(" ".join(line[:-1]) == div and re.fullmatch(r"\(\d+\.\d{2}%\)", line[-1]), div)
        divisions[div] = line[-1][1:-2]
    for major, y in zip(TOP, [1327, 1418, 1509, 1599, 1690], strict=True):
        line = row(words, y, 965, 1290, 3)
        check(" ".join(line[:-1]) == major and re.fullmatch(r"\(\d+\)", line[-1]), major)
        top[major] = int(line[-1][1:-1])
    return {"faculty": faculty, "faculty_percent": percentages, "enrollment": schools,
            "primary_declared": number(row(words, 1481, 180, 235), "Declared majors"),
            "primary_division_percent": divisions, "multiple_counting_top_five": top}


def extract(raw, name):
    import pymupdf
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        p = doc[0]
        words = p.get_text("words")
        text = " ".join(p.get_text().split())
        if name == "card":
            return fact_card(text, words)
        if name == "classes":
            return classes(text, words)
        return declared(words, text, name)


def numeric(values):
    subset = [n for n in values if n is not None]
    return sum(subset) if subset else None


def check_line(line, length, blanks=False):
    check(len(line) == length and all(type(x) is int and x >= 0 or (blanks and x is None) for x in line),
          "Invalid numbers")


def check_rollup(rows, totals):
    check_line(totals, len(YEARS), True)
    for values in rows:
        check_line(values, len(YEARS), True)
    check([numeric(col) for col in zip(*rows, strict=True)] == totals, "Dartmouth declared majors")


def check_staff(card):
    faculty, legend = card["faculty"], card["faculty_percent"]
    check(set(faculty) == set(legend) == set(FACULTY_POINTS), "Faculty scope")
    for name, values in faculty.items():
        check_line(values, 4, name == "Guarini")
        if name == "Guarini":
            check(values[:3] == [None] * 3 and values[3] > 0 and legend[name] == [100], name)
            continue
        check(sum(values[:3]) == values[3] and values[3] > 0, name)
        check([round(100 * v / values[3]) for v in values[:3]] == legend[name], name)
    # Guarini explicitly prints 100% non-tenure-track, but publishes only
    # its total as a count. Do not manufacture three cells in the source.
    for i in range(4):
        tally = sum(faculty[k][i] for k in SCHOOLS if k != "Guarini")
        if i in (2, 3):
            tally += faculty["Guarini"][3]
        check(tally == faculty["All"][i], TENURE[i])


def reconcile(facts):
    card = facts["card"]
    check_staff(card)
    schools = card["enrollment"]
    check(set(schools) == set(SCHOOLS + ["All"]) and sum(schools[k] for k in SCHOOLS)
          == schools["All"], "Fall 2025 enrollment")
    levels = facts["classes"]["levels"]
    check(set(levels) == set(LEVELS), "Class scope")
    for line in levels.values():
        check_line(line, len(FALLS))
    under = levels[LEVELS[-1]]
    check([sum(parts) for parts in zip(*(levels[k] for k in LEVELS[:-1]), strict=True)] == under,
          "Class total")
    school_totals = facts["classes"]["school_totals_2026"]
    check(set(school_totals) == set(SCHOOLS) and
          under[-1] == school_totals[SCHOOLS[0]] and under[-2] == schools[SCHOOLS[0]], "Fall class controls")
    be = facts["Sciences"]["be_separate"]
    check_line(be["Grand Total"], len(YEARS))
    check(be["Engineering Sciences"] == be["Grand Total"], "BE control")
    observed, top, labels = 0, {}, []
    for division, expected in zip(DIVISIONS, DEPARTMENT_TOTALS, strict=True):
        group = facts[division]
        depts = group["departments"]
        check(len(depts) == expected, division)
        for department, data in depts.items():
            check(department and data["fields"], "Department label")
            check_rollup(list(data["fields"].values()), data["total"])
            for label, counts in data["fields"].items():
                check(label not in ("", "Dept. Total", "Division Total", "Grand Total"), label)
                labels.append((division, department, label))
                observed += sum(n is not None for n in counts)
                if label in TOP:
                    check(label not in top, label)
                    top[label] = counts[-2]
        check_rollup([data["total"] for data in depts.values()], group["division_total"])
        check(group["grand_total"] == group["division_total"], "Filter total")
    all_fields = [sum(col) for col in zip(*(facts[k]["division_total"] for k in DIVISIONS), strict=True)]
    check(all_fields[-2] == card["primary_declared"], "2025 declared total")
    check({k: f"{100 * facts[k]['division_total'][-2] / all_fields[-2]:.2f}"
           for k in DIVISIONS} == card["primary_division_percent"], "2025 primary shares")
    return {
        "department_rows": sum(DEPARTMENT_TOTALS), "field_rows": len(labels),
        "observed_field_cells": observed, "blank_field_cells": len(labels) * len(YEARS) - observed,
        "sum_of_divisions": all_fields,
        "sum_of_divisions_minus_undergraduate_class_total": [
            a - b for a, b in zip(all_fields, under[-len(YEARS):], strict=True)],
        "field_minus_card_top_five": {k: top[k] - card["multiple_counting_top_five"][k] for k in TOP},
    }


def collect():
    facts, sources = {}, {}
    for key, url in URLS.items():
        raw = get(url)
        facts[key] = extract(raw, key)
        sources[key] = source_record(url, raw, facts[key])
    data = {**META, "facts": facts, "sources": sources, "controls": reconcile(facts)}
    validate(data)
    return data


def validate(data):
    check(all(data[k] == v for k, v in META.items()), "Dartmouth metadata")
    facts = data["facts"]
    check(set(facts) == set(data["sources"]) == set(URLS), "Source selection")
    for k, url in URLS.items():
        src = data["sources"][k]
        check(src["url"] == url and src["selected_sha256"] == digest(facts[k]), k)
    checks = reconcile(facts)
    check(data["controls"] == checks, "Dartmouth controls")
    return [
        {"term": "2025", "faculty_schools": len(SCHOOLS), "faculty_headcount": facts["card"]["faculty"]["All"][-1],
         "tenure_categories": 3, "direct_ug_instruction_available": False},
        {"term": "2026-fall", "undergraduates": facts["classes"]["levels"][LEVELS[-1]][-1], "class_levels": 5,
         "departments": checks["department_rows"], "declared_fields": checks["field_rows"],
         "division_total": checks["sum_of_divisions"][-1], "joint_major_class": False},
    ]


def progress_rows():
    data = read(FILE)
    staff, enrollment = validate(data)
    yield from progress(data, [staff], "dartmouth_school_tenure", FILE,
                        "fact_card_categories_without_teaching_load")
    yield from progress(data, [enrollment], "dartmouth_class_and_declared_margins", FILE,
                        "separate_margins_without_class_by_major_or_student_requests")


if __name__ == "__main__":
    cli(FILE, validate, collect)
