"""UCSD undergraduate college × entry type and separate field and major-department margins."""

from __future__ import annotations

from collections import Counter
from fractions import Fraction
import re

from ..common import check, digest, get, source_record
from . import ucsd_reviews
from .audit import cli, progress, read

FILE = "ucsd_college.json"
HISTORY = "https://ir.ucsd.edu/_files/publications/change-2016-2017.pdf"
PROFILE = "https://ir.ucsd.edu/_files/stats-data/profile/profile-2016-2017.pdf"
COLLEGES = ("Revelle", "John Muir", "Thurgood Marshall", "Earl Warren", "Eleanor Roosevelt", "Sixth")
YEARS = (2006, 2011, 2012, 2013, 2014, 2015, 2016)
FRESH, TRANSFER, OTHER = "first_time_freshmen", "new_transfers", "remainder"
FIELDS = ("ARTS", "HUMANITIES", "ENGINEERING", "SCIENCE/MATH", "BIOLOGY", "SOCIAL SCIENCE", "SPECIAL/UNDECLARED")
DEPARTMENTS = (
    "BIOLOGY", "ECONOMICS", "MATHEMATICS", "COMPUTER SCIENCE & ENG. (CSE)", "PSYCHOLOGY",
    "ELECTRICAL & COMPUTER ENG. (ECE)", "CHEMISTRY", "MECHANICAL & AEROSPACE ENGINEERING",
    "INTERNATIONAL STUDIES", "COGNITIVE SCIENCE", "OTHER MAJOR DEPARTMENTS", "UNDECLARED",
)


def _number(s):
    check(re.fullmatch(r"[1-9]\d{0,2}(?:,\d{3})*", s), "Count format")
    return int(s.replace(",", ""))


def _grid(s):
    check(s.startswith("College " + " ".join(map(str, YEARS)) + " 10 Year"), "Year headings")
    grid = {}
    for unit in (*COLLEGES, "Total"):
        m = re.findall(re.escape(unit) + r"(?:\*| UG Enrollment)? ((?:[\d,]+ ){6}[\d,]+)(?![\d,])", s)
        check(len(m) == 1, "Missing or duplicate " + unit)
        grid[unit] = list(map(_number, m[0].split()))
    return grid


def _labels(page, y0, y1):
    # Sort rotated category names and their slanted numeric labels separately, from left to right.
    lines = []
    for block in page.get_text("dict", flags=0)["blocks"]:
        for line in block.get("lines", []):
            left, top, right, bottom = line["bbox"]
            if 300 < (left + right)/2 < 575 and y0 < (top+bottom)/2 < y1:
                lines.append((left + right, "".join(s["text"] for s in line["spans"]).strip()))
    return [s for _, s in sorted(lines)]


def _chart(page, bands, categories):
    labels = _labels(page, *bands[0])
    counts = _labels(page, *bands[1])
    if categories == DEPARTMENTS:
        check(set(labels[-3:-1]) == {"OTHER MAJOR", "DEPARTMENTS"}, "Department label")
        labels[-3:-1] = ["OTHER MAJOR DEPARTMENTS"]
    check(tuple(labels) == categories and len(counts) == len(labels), "Category order or scope")
    result = {}
    for label, count in zip(labels, counts):
        m = re.fullmatch(r"(\d+\.\d)%\s*\(([\d,]+)\)", count)
        check(m, "Published percentage and count")
        result[label] = [_number(m[2]), m[1]]
    return result


def _profile(doc):
    p = doc[1]
    check(tuple(p.rect) == (0, 0, 1170, 666), "Profile layout changed")
    s = " ".join(p.get_text().split())
    check("2016-2017 STUDENT CHARACTERISTICS" in s, "Profile year")
    reg = re.search(r"and ([\d,]+) undergraduate students", " ".join(doc[0].get_text().split()))
    fresh = re.search(r"freshmen: ([\d,]+) [\d.]+% transfers: ([\d,]+) ", s)
    total = re.search(r"A total of ([\d,]+) new students enrolled in classes in the Fall 2016 term", s)
    schools = [re.search(re.escape(name.upper()) + r" ([\d,]+) [\d.]+%", s) for name in COLLEGES]
    check(reg and fresh and total and all(schools), "Undergraduate and entrant totals")
    return {"pdf_pages": [1, 2], "total": _number(reg[1]), "new_total": _number(total[1]),
            FRESH: _number(fresh[1]), TRANSFER: _number(fresh[2]),
            "colleges": {k: _number(m[1]) for k, m in zip(COLLEGES, schools)},
            "fields": _chart(p, ((355, 424), (328, 349)), FIELDS),
            "departments": _chart(p, ((530, 610), (491, 522)), DEPARTMENTS)}


def collect():
    import pymupdf
    d = {"school_id": "ucsd.edu", "sources": {}}
    for key, url in (("history", HISTORY), ("profile", PROFILE)):
        raw = get(url, maximum=9_000_000)
        check(raw.startswith(b"%PDF-"), "Expected IR report")
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            if key == "history":
                d[key] = {"years": list(YEARS), "pdf_pages": [24, 26, 28]}
                for name, page in zip(("total", FRESH, TRANSFER), d[key]["pdf_pages"]):
                    d[key][name] = _grid(" ".join(doc[page-1].get_text().split()))
            else:
                d[key] = _profile(doc)
        d["sources"][key] = source_record(url, raw, d[key])
    return d


def _entries(h, year, unit):
    i = YEARS.index(year)
    t, f, a = (h[k][unit][i] for k in ("total", FRESH, TRANSFER))
    return {FRESH: f, TRANSFER: a, OTHER: t-f-a}


def validate(d):
    check(d["school_id"] == "ucsd.edu", "UCSD campus")
    for key, url in [("history", HISTORY), ("profile", PROFILE)]:
        s = d["sources"][key]
        check(s["url"] == url and s["selected_sha256"] == digest(d[key]), key)
    h, p = d["history"], d["profile"]
    check(h["years"] == list(YEARS) and h["pdf_pages"] == [24, 26, 28] and p["pdf_pages"] == [1, 2], "Pages")
    for key in ("total", FRESH, TRANSFER):
        g = h[key]
        check(set(g) == {*COLLEGES, "Total"} and all(len(v) == len(YEARS) for v in g.values()), "Grid")
        for i in range(len(YEARS)):
            check(all(type(g[u][i]) is int and g[u][i] >= 0 for u in g), "Count")
            check(sum(g[u][i] for u in COLLEGES) == g["Total"][i], "Across colleges")
        check(g["Total"][-1] == p[key], "Profile total")
    check(p["colleges"] == {u: h["total"][u][-1] for u in COLLEGES}, "Profile colleges")
    check(p["new_total"] == p[TRANSFER] + p[FRESH] == 8630 and p["total"] == 28127, "Profile entrants")
    for key, labels in [("fields", FIELDS), ("departments", DEPARTMENTS)]:
        table = p[key]
        check(set(table) == set(labels) and sum(v[0] for v in table.values()) == p["total"], "Distribution")
        for n, pc in table.values():
            check(type(n) is int and n >= 0 and re.fullmatch(r"\d+\.\d", pc)
                  and abs(Fraction(100*n, p["total"]) - Fraction(pc)) <= Fraction(1, 20), "Rounded profile")
    # Keep the review as independent evidence, never force either total into an incompatible source.
    math = ucsd_reviews.references()["Mathematics"]["majors_and_faculty"]["2016"][0]
    stats = []
    for year in YEARS:
        rows = [_entries(h, year, u) for u in COLLEGES]
        counts = _entries(h, year, "Total")
        check(all(x[OTHER] >= 0 for x in rows) and sum(x[OTHER] for x in rows) == counts[OTHER], "Remainder")
        row = {"term": str(year), "colleges": len(COLLEGES), **counts, "undergraduates": sum(counts.values()),
               "academic_standing": None, "college_department_cross_tab": None}
        if year == 2016:
            row.update({"field_categories": len(FIELDS), "department_categories": len(DEPARTMENTS),
                        "math_profile_minus_review": p["departments"]["MATHEMATICS"][0]-math})
        stats.append(row)
    return stats


def rows(year=2016):
    """Return one row per college × entry category. Remainder is an arithmetic residual."""
    check(type(year) is int and year in YEARS, "No report for year")
    d = read(FILE)
    validate(d)
    return [(u, k, n) for u in COLLEGES for k, n in _entries(d["history"], year, u).items()]


def margins():
    """Two unlinked margins from the 2016-17 profile only."""
    d = read(FILE)
    validate(d)
    return {k: {name: n for name, (n, _) in d["profile"][k].items()} for k in ("fields", "departments")}


def compare(histogram, year=2016):
    """No student rows. Retain missing categories when comparing with the two-way entry table."""
    reference = {(u, k): n for u, k, n in rows(year)}
    observed = Counter()
    for u, k, n in histogram:
        check(u in (*COLLEGES, None) and k in (FRESH, TRANSFER, OTHER, None), "Entry or college category")
        check((u, k) not in observed and type(n) is int and n >= 0, "Duplicate or invalid aggregate")
        observed[u, k] = n
    target, total = sum(reference.values()), sum(observed.values())
    check(total > 0, "No population")
    distance = sum(abs(Fraction(reference.get(key, 0), target) - Fraction(observed[key], total))
                   for key in set(reference) | set(observed)) / 2
    return {"year": year, "reference_total": target, "observed_total": total,
            "missing_at_least_one": sum(n for key, n in observed.items() if None in key),
            "total_variation": str(distance), "course_feasibility": None}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "ucsd_historical_college_entry_margins", FILE,
                        "entry_type_not_standing_no_cross_college_enrollment_edges")


if __name__ == "__main__":
    cli(FILE, validate, collect)
