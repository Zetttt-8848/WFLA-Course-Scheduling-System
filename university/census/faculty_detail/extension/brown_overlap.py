"""Audit a potential common denominator for Brown CS course marginals before any overlap calculation."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import re

from ..common import check, digest, get, source_record
from .audit import cli, progress, read
from . import brown_progression as bp

FILE = "brown_overlap.json"
CODES = [code for code in bp.COURSES["cs"] if code in bp.NAMES]
URLS = {code: bp.urls()["cs/" + code].replace(bp.CSV, bp.PDF).replace("ConcentrationView", "CourseView")
        for code in CODES}
META = {
    "school_id": "brown.edu", "graduation_years": [2024, 2025, 2026],
    "group": "Final Computer Science concentration. Major at course time not determined.",
    "source": "Course View first row for each fully labelled course in the prior Concentration View selection",
    "reference": bp.FILE, "omitted": {"CSCI1300": "Incomplete course title in reference PDF"},
    "measure": "Displayed concentrator count and whole percent of concentrators taking the course",
    "diagnostic": "Assume nearest percent and one integer denominator per row. Intersect necessary inclusive "
                  "intervals only to test consistency. No replacement denominator adopted.",
    "missing": ["confirmed shared denominator", "overlap of subjects", "term at enrollment",
                "unique students across courses", "requests"],
}


def reference():
    data = read(bp.FILE)
    bp.validate(data)
    return data["facts"]["cs"], data["sources"]["cs"]


def parse(raw, code):
    import pymupdf
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        page = doc[0]
        words = page.get_text("words")
        text = " ".join(page.get_text().split())
    check("Course Selected: " + bp.label(code) + " First-Year" in text and
          "Total Course Enrollments for Graduated Classes of 2024, 2025, and 2026" in text and
          "# Concentrators Took Course % of Concentrators Took Course Computer Science " in text and
          "Concentrations with fewer than 5" in text, "Brown Course View " + code)
    cells = [(w[0], w[4]) for w in words if 601 < w[1] < 613]
    check([s for x, s in sorted(cells) if x < 100] == ["Computer", "Science"], "First row concentration")
    n, = [int(s) for x, s in cells if 180 < x < 270 and s.isdigit()]
    percent, = [int(s[:-1]) for x, s in cells if x > 270 and re.fullmatch(r"\d+%", s)]
    return {"cs_count": n, "printed_percent": percent}


def compatible_range(n, pct):
    check(type(n) is int and type(pct) is int and n > 0 and 1 <= pct <= 100, "Counts")
    # |100n / d - p| <= 1/2, allowing either direction at ties.
    lo = max(n, (200*n + 2*pct) // (2*pct + 1))
    hi = 200*n // (2*pct - 1)
    check(lo <= hi, "No compatible denominator for row")
    return [lo, hi]


def reconcile(values):
    base, _ = reference()
    check(set(values) == set(CODES), "Course rows")
    display = base["cs_completers"]
    details = {}
    for code in CODES:
        n, pct = values[code]["cs_count"], values[code]["printed_percent"]
        check(n == base["counts"][code], "CS counts across two views " + code)
        lo, hi = compatible_range(n, pct)
        details[code] = {"diagnostic_denominator_range": [lo, hi], "displayed_total_compatible": lo <= display <= hi}
    intervals = [r["diagnostic_denominator_range"] for r in details.values()]
    lo, hi = max(a for a, _ in intervals), min(b for _, b in intervals)
    return {"displayed_total": display, "details": details,
            "necessary_intersection_only": [lo, hi] if lo <= hi else None,
            "compatible_with_displayed_total": sum(r["displayed_total_compatible"] for r in details.values()),
            "shared_denominator_confirmed": None, "pair_counts": None}


def collect():
    _, prior = reference()
    facts, sources = {}, {}
    with ThreadPoolExecutor(max_workers=2) as pool:
        for code, raw in zip(CODES, pool.map(get, URLS.values()), strict=True):
            facts[code] = parse(raw, code)
            sources[code] = source_record(URLS[code], raw, facts[code])
    data = {**META, "reference_source": prior, "facts": facts, "sources": sources,
            "controls": reconcile(facts)}
    validate(data)
    return data


def validate(data):
    _, prior = reference()
    check(all(data[k] == v for k, v in META.items()) and data["reference_source"] == prior, "Brown reference")
    check(set(data["sources"]) == set(CODES), "Sources")
    for code in CODES:
        src = data["sources"][code]
        check(src["url"] == URLS[code] and src["selected_sha256"] == digest(data["facts"][code]), code)
    ctl = reconcile(data["facts"])
    check(data["controls"] == ctl, "Brown compatibility")
    return [{"term": "graduates-2024-26", "course_rows": len(CODES), "count_matches": len(CODES),
             "percent_compatible_with_cs_total": ctl["compatible_with_displayed_total"],
             "coenrollment_inference_allowed": False}]


def progress_rows():
    data = read(FILE)
    yield from progress(data, validate(data), "brown_cs_course_denominator_audit", FILE,
                        "graduation_cohorts_not_term_specific_shared_denominator_unconfirmed")


if __name__ == "__main__":
    cli(FILE, validate, collect)
