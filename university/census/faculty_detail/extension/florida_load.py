"""UF all-campus historical student types, credit load and instructional activity. No projections."""

from __future__ import annotations

import re

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "florida_load.json"
URLS = {
    "2026": "https://www.flbog.edu/wp-content/uploads/2026/06/2026-UF-Accountability-Plan.pdf",
    "2025": "https://www.flbog.edu/wp-content/uploads/2025/06/UF-Accountability-Plan.pdf",
    "2015-16": "https://www.flbog.edu/wp-content/uploads/UF_2015-16_Accountability_Report_FINAL.pdf",
}
PAGES = {"2026": [25, 26, 27, 38], "2025": [22, 23, 24], "2015-16": [31, 32]}
LEVELS = ["LOWER", "UPPER", "GRAD 1", "GRAD 2", "TOTAL"]
METHOD = ["All Distance (100%)", "Primarily Dist. (80-99%)", "Flex", "Hybrid (50-79%)", "Classroom (0-49%)"]
ENTRY = ["FTIC: New", "FTIC: Returning", "Transfer: FCS w/ AA", "Other Undergraduates",
         "Post-Baccalaureates", "Subtotal"]
CLASS = ["Fewer than 30 Students", "30 to 49 Students", "50 to 99 Students", "100 or More Students"]
ROLE = ["Faculty", "Adjunct Faculty", "Graduate Students", "Other Instructors"]
SCH = "Percent of Baccalaureate-Seeking Resident Undergraduates Earning 15+ Credits"
FIELDS = {"fall_enrollment": ENTRY, "course_level_fte": LEVELS, "method_pct": METHOD,
          "historical_class_size_pct": CLASS, "historical_credit_pct": ROLE, "fall_load_pct": SCH}


def _series(text, label, width, *, percent=False):
    """Fetch only the first five historical columns after verifying the whole row width."""
    element = r" (\d+)%" if percent else r" (\d{1,3}(?:,\d{3})*)"
    match = re.search(re.escape(label) + element * width + r"(?![,\d%])", text)
    check(match, label)
    return [int(s.replace(",", "")) for s in match.groups()[:5]]


def _historical(text, label):
    hit = re.search(re.escape(label) + r" ([\d,]+)" * 5 + r" \. \. \. \. \.", text)
    check(hit, label)
    return [int(s.replace(",", "")) for s in hit.groups()]


def _table(text, labels, periods, width, *, percent=False):
    cols = [_series(text, k, width, percent=percent) for k in labels]
    return {period: [col[i] for col in cols] for i, period in enumerate(periods)}


def _ay(t):
    return f"{t}-{str(t+1)[2:]}"


def _plan(pages, edition):
    first = int(edition) - 5
    fall = [str(k) for k in range(first, first+5)]
    years = [_ay(k) for k in range(first-1, first+4)]
    headcount, load, modes = pages[:3]
    for s in pages:
        check(edition + " ACCOUNTABILITY PLAN University of Florida" in s, "Plan edition")
    if edition == "2026":
        check("Term Credit Hours Earned" in pages[3] and "excludes audited courses" in pages[3],
              "Earning credit rule")
    check("all degree-seeking students, all campuses" in headcount and " ".join(fall) in headcount,
          "Scope and actual terms")
    check(" ".join(years) in load and " ".join(years) in modes.replace("- ", "-"), "FTE years")
    total, detail = headcount.split("Fall Headcount Enrollment by Student Type")
    actual = _historical(total, "ACTUAL")
    students = _table(detail, ENTRY, fall, 10)
    check(actual == [students[k][-1] for k in fall], "Headcounts versus ACTUAL")
    threshold = _historical(load.split(SCH)[1], "ACTUAL")
    check("undergraduate credit hours by 30" in load and "graduate credit hours by 24" in load, "FTE formula")
    annual = _table(load, LEVELS, years, 11)
    method = modes.split("UNDERGRADUATE ")[1]
    ug, grad = method.split("GRADUATE ")
    return {"fall_enrollment": students, "fall_load_pct": dict(zip(fall, threshold)),
            "course_level_fte": annual, "ug_method_pct": _table(ug, METHOD, years, 11),
            "grad_method_pct": _table(grad, METHOD, years, 11)}


def _legacy(pages):
    size = pages[0].split("TABLE 4K. Undergraduate Course Offerings ")[1]
    posts = pages[1].split("TABLE 4L. Percentage of Undergraduate Credit Hours Taught by Instructor Type ")[1]
    fall = [str(y) for y in range(2011, 2016)]
    years = [_ay(y) for y in range(2011, 2016)]
    check(size.startswith(" ".join("Fall " + k for k in fall)), "Sections period")
    check(posts.startswith(" ".join(years)) and "allocation of section effort" in posts, "Teaching period")
    return {"fall_sections": dict(zip(fall, _series(size, "Number of Course Sections", 5))),
            "size_pct": _table(size, CLASS, fall, 5, percent=True),
            "credit_pct": _table(posts, ROLE, years, 5, percent=True)}


def parse(raw, edition):
    import pymupdf
    check(raw.startswith(b"%PDF-"), "PDF")
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        p = [" ".join(doc[n-1].get_text().split()) for n in PAGES[edition]]
    return _legacy(p) if edition == "2015-16" else _plan(p, edition)


def _row(row, n, *, pct=False):
    check(type(row) is list and len(row) == n and all(type(x) is int and x >= 0 for x in row), "Values")
    if pct:
        check(all(v <= 100 for v in row) and abs(sum(row) - 100) <= 2, "Whole percentage points")


def _controls(facts):
    check(set(facts) == set(URLS), "Reports")
    deltas = {}
    for year in ("2025", "2026"):
        t = facts[year]
        check(set(t) == {"fall_enrollment", "fall_load_pct", "course_level_fte", "ug_method_pct",
                          "grad_method_pct"}, "Tables")
        for k, cells in t.items():
            first = int(year) - 5
            terms = {str(i) if k.startswith("fall") else _ay(i-1) for i in range(first, first+5)}
            check(set(cells) == terms, "No projected terms")
            for period, v in cells.items():
                if k == "fall_enrollment":
                    _row(v, 6)
                    check(sum(v[:-1]) == v[-1], (period, "Degree-seeking students"))
                elif k == "fall_load_pct":
                    check(type(v) is int and 0 <= v <= 100, "Earning threshold")
                elif k == "course_level_fte":
                    _row(v, 5)
                    check(abs(sum(v[:4]) - v[-1]) <= 2, "Annual FTE")
                else:
                    _row(v, 5, pct=True)
        deltas[year] = {"fte_components_minus_total": {y: sum(v[:-1]) - v[-1]
                         for y, v in t["course_level_fte"].items()}}
        for k in ("ug_method_pct", "grad_method_pct"):
            deltas[year][k + "_minus_100"] = {y: sum(v) - 100 for y, v in t[k].items()}
    changes = {}
    for k, table in facts["2026"].items():
        older = facts["2025"][k]
        for t in sorted(table.keys() & older.keys()):
            a, b = table[t], older[t]
            if a != b:
                changes[f"{k}/{t}"] = [x-y for x, y in zip(a, b)] if type(a) is list else a-b
    check(changes == {"course_level_fte/2020-21": [0, 0, 1, 0, 0]}, "Edition differences changed")
    old = facts["2015-16"]
    check(set(old) == {"fall_sections", "size_pct", "credit_pct"} and
          set(old["fall_sections"]) == set(old["size_pct"]) == {str(t) for t in range(2011, 2016)}
          and set(old["credit_pct"]) == {_ay(t) for t in range(2011, 2016)}, "Historical terms")
    for y in range(2011, 2016):
        n = old["fall_sections"][str(y)]
        check(type(n) is int and n > 0, "Historical classroom sections")
        _row(old["size_pct"][str(y)], 4, pct=True)
        _row(old["credit_pct"][_ay(y)], 4, pct=True)
    deltas["historical_size_pct_minus_100"] = {k: sum(v)-100 for k, v in old["size_pct"].items()}
    deltas["historical_credit_pct_minus_100"] = {k: sum(v)-100 for k, v in old["credit_pct"].items()}
    deltas["newer_minus_older_differences_only"] = changes
    return deltas


def collect():
    facts, sources = {}, {}
    for year, url in URLS.items():
        raw = get(url)
        facts[year] = parse(raw, year)
        sources[year] = source_record(url, raw, facts[year])
    return {"school_id": "ufl.edu", "pages": PAGES, "fields": FIELDS, "facts": facts,
            "sources": sources, "controls": _controls(facts)}


def _combined(d, table):
    return {**d["facts"]["2025"][table], **d["facts"]["2026"][table]}


def validate(d):
    check((d["school_id"], d["fields"], d["pages"]) == ("ufl.edu", FIELDS, PAGES), "Scope")
    check(set(d["sources"]) == set(URLS), "Sources")
    for year, url in URLS.items():
        s = d["sources"][year]
        check(s["url"] == url and s["selected_sha256"] == digest(d["facts"][year]), "Source integrity")
    check(d["controls"] == _controls(d["facts"]), "Controls")
    stats = []
    for y, v in _combined(d, "fall_enrollment").items():
        stats.append({"term": "Fall " + y, "all_campuses_degree_seeking_ug": v[-1],
                      "resident_baccalaureate_15plus_earned_pct": _combined(d, "fall_load_pct")[y],
                      "eligible_denominator": None, "four_standing_breakdown": None})
    for y, v in _combined(d, "course_level_fte").items():
        stats.append({"term": y, "all_campuses_lower_fte": v[0], "all_campuses_upper_fte": v[1],
                      "ug_mode_pct_cells": 5, "actual_teachers": None})
    old = d["facts"]["2015-16"]
    for y, v in old["credit_pct"].items():
        stats.append({"term": y, "historical_ug_fundable_credit_pct_by_role": dict(zip(ROLE, v)),
                      "historical_fall_sections": old["fall_sections"][y[:4]], "actual_teachers": None})
    return stats


def load_reference():
    d = read(FILE)
    validate(d)
    return {"fall": {k: {"ug_all_campuses": dict(zip(ENTRY, v)),
                         "pct_resident_baccalaureate_15plus_earned": _combined(d, "fall_load_pct")[k],
                         "eligible_denominator": None} for k, v in _combined(d, "fall_enrollment").items()},
            "annual": {k: {"course_fte": dict(zip(LEVELS, v)),
                           "ug_method_pct": dict(zip(METHOD, _combined(d, "ug_method_pct")[k])),
                           "grad_method_pct": dict(zip(METHOD, _combined(d, "grad_method_pct")[k]))}
                       for k, v in _combined(d, "course_level_fte").items()},
            "legacy": d["facts"]["2015-16"]}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "uf_all_campus_earned_load_and_teaching", FILE,
                        "mixed_campuses_earned_load_subset_and_historical_staff_roles_only")


if __name__ == "__main__":
    cli(FILE, validate, collect)
