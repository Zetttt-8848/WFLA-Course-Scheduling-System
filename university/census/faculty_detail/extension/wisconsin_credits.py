"""UW-Madison Fall 2026 aggregate distribution of enrolled credits by academic standing."""

from __future__ import annotations

from bisect import bisect_right
from collections import Counter
import csv
from fractions import Fraction
from io import StringIO
import re
from time import sleep

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "wisconsin_credits.json"
TERM = "Fall 2026-2027"
LANDING = "https://registrar.wisc.edu/enrollment-reports/"
BASE = "https://viz.wisc.edu/views/UW-MadisonEnrollmentReport/DistributionofCredits"
URLS = {
    "default": BASE + ".csv?:showVizHome=no",
    "undergraduate": BASE + ".csv?:showVizHome=no&Student+Level=Undergraduate",
    "term_and_grid": BASE + ".pdf?:showVizHome=no",
    "facts": "https://www.wisc.edu/about/facts/",
    "notes": "https://search.data.wisc.edu/specifications/27694",
}
COLUMNS = ["Academic Level", "Credits Enrolled", "Student Level", "Count of Students"]
LEVELS = ["Freshman", "Sophomore", "Junior", "Senior"]
GROUPS = {"Undergraduate": LEVELS, "Graduate": ["Masters", "PhD"],
          "Clinical Doctorate": ["Clinical Doctorate"],
          "Special (Non-Degree)": ["College", "University", "Guest Senior", "Guest Student"]}
ORDER = [item for labels in GROUPS.values() for item in labels] + ["All"]
RULES = {"census_day": 10, "plan_demographic_update_week": 4, "level_by_accumulated_credits": True,
         "undergraduate_full_time_minimum": 12}
BANDS = ["under_12", "12_to_14", "15_to_18", "over_18"]


def parse(raw, *, ug=False):
    rows = csv.DictReader(StringIO(raw.decode("utf-8-sig")))
    check(rows.fieldnames == COLUMNS, "Unexpected CSV columns")
    parent = {level: k for k, labels in GROUPS.items() for level in labels}
    parent["All"] = "All"
    data = {k: {} for k in (LEVELS + ["All"] if ug else ORDER)}
    for r in rows:
        level, credits, category, count = (r[k] for k in COLUMNS)
        check(None not in r and level in data and parent[level] == category, "Level or filter changed")
        check(re.fullmatch(r"(?:0|[1-9]\d*)", credits) and
              re.fullmatch(r"[1-9]\d{0,2}(?:,\d{3})*", count), "Number format")
        check(credits not in data[level], "Repeated category and credit count")
        data[level][credits] = int(count.replace(",", ""))
    return data


def page_grid(raw):
    """Read only complete rows in the visible PDF viewport, never fill from clipped rows."""
    import pymupdf
    check(raw.startswith(b"%PDF-"), "PDF")
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        check(len(doc) == 1, "One dashboard page")
        text = " ".join(doc[0].get_text().split())
        check("Distribution of Credits" in text and "Student Level / Academic Level" in text and
              "Fresh..Soph.. JuniorSenior" in text and
              f"Select Term {TERM} Select Topic Academic Level Student School/Colle.. All" in text, "Term or scope")
        cuts = [188, 219, 250, 281, 311, 342, 373, 404, 434, 465, 496, 526, 557]
        labels = set()
        out = {key: {} for key in ORDER}
        for x, y, _, _, token, *_ in doc[0].get_text("words"):
            if not 150 <= y <= 394 or not 130 <= x < 557:
                continue
            idx = round((y-152)/13.5)
            check(0 <= idx <= 17 and abs(y - 152 - idx*13.5) < 1.5, "Credit label position")
            k = str(idx)
            if x < cuts[0]:
                check(token == k and k not in labels, "Row label")
                labels.add(k)
            else:
                name = ORDER[bisect_right(cuts, x) - 1]
                check(k not in out[name] and re.fullmatch(r"[1-9]\d{0,2}(?:,\d{3})*", token), "Grid number")
                out[name][k] = int(token.replace(",", ""))
    check(len(labels) == 18, "Visible full rows")
    return {"term": TERM, "topic": "Academic Level", "school_college": "All", "rows_0_17": out}


def _html(raw, name):
    from bs4 import BeautifulSoup
    text = " ".join(BeautifulSoup(raw, "html.parser").get_text(" ").split())
    if name == "notes":
        check("end of the 10th day of instruction" in text and "4th week of instruction" in text and
              "based on accumulated credits" in text and
              "Undergraduate and special students are full-time if they are enrolled in 12 or more credits" in text,
              "Census and full-time rules")
        return RULES
    row = re.search(r"Enrollment, Fall 2026 Undergraduate: ([\d,]+) Graduate: ([\d,]+) "
                    r"Special \(non-degree\): ([\d,]+) Clinical Doctorate: ([\d,]+) Total: ([\d,]+) "
                    r"New freshmen, Fall 2026 Applicants: [\d,]+ Admitted: [\d,]+ Enrolled: ([\d,]+)", text)
    check(row, "Campus controls")
    return dict(zip(["Undergraduate", "Graduate", "Special (Non-Degree)", "Clinical Doctorate",
                     "All", "New freshmen"], [int(x.replace(",", "")) for x in row.groups()]))


def _present(rows):
    return {k: {c: v for c, v in row.items() if int(c) <= 17} for k, row in rows.items()}


def _tally(rows, levels):
    counts = Counter()
    for level in levels:
        counts.update(rows[level])
    return dict(counts)


def _band(c):
    return BANDS[0 if c < 12 else 1 if c < 15 else 2 if c <= 18 else 3]


def _summary(row):
    bands = {k: 0 for k in BANDS}
    for credits, n in row.items():
        bands[_band(int(credits))] += n
    return {"students": sum(row.values()), "credit_label_times_count": sum(int(c)*n for c, n in row.items()),
            "bands": bands, "full_time": sum(row.values()) - bands["under_12"],
            "at_least_15": bands["15_to_18"] + bands["over_18"]}


def controls(f):
    check(set(f) == set(URLS) and f["notes"] == RULES, "Sources")
    all_rows, ug = f["default"], f["undergraduate"]
    for rows, levels, maximum in [(all_rows, ORDER, 26), (ug, LEVELS + ["All"], 22)]:
        check(set(rows) == set(levels) and rows["All"], "Level set")
        for row in rows.values():
            check(row and all(type(v) is int and v > 0 and k in {str(n) for n in range(maximum+1)}
                              for k, v in row.items()), "Credit labels and student counts")
        check(_tally(rows, levels[:-1]) == rows["All"], "Published totals by credit")
    check(all(ug[k] == all_rows[k] for k in LEVELS), "Undergraduate filter mismatch")
    check(f["term_and_grid"] == {"term": TERM, "topic": "Academic Level", "school_college": "All",
                                "rows_0_17": _present(all_rows)}, "CSV versus visible PDF")
    website = f["facts"]
    check(set(website) == {*GROUPS, "All", "New freshmen"} and
          all(type(v) is int and v > 0 for v in website.values()), "Institutional totals")
    for label, levels in GROUPS.items():
        check(sum(_tally(all_rows, levels).values()) == website[label], "Campus control " + label)
    check(sum(all_rows["All"].values()) == website["All"] and 0 < website["New freshmen"] <= website["Undergraduate"],
          "Independent institutional totals")
    check([sum(len(r) for r in rows.values()) for rows in (all_rows, ug, _present(all_rows))]
          == [207, 97, 173], "Publication extent")
    return {k: _summary(ug[k]) for k in LEVELS + ["All"]}


def collect():
    f, sources = {}, {}
    for name, url in URLS.items():
        raw = get(url)
        if name in ("default", "undergraduate"):
            f[name] = parse(raw, ug=name == "undergraduate")
            sleep(0.5)
        elif name == "term_and_grid":
            f[name] = page_grid(raw)
        else:
            f[name] = _html(raw, name)
        sources[name] = source_record(url, raw, f[name])
    return {"school_id": "wisc.edu", "term": TERM, "landing": LANDING, "groups": GROUPS,
            "facts": f, "sources": sources, "controls": controls(f)}


def validate(d):
    check((d["school_id"], d["term"], d["landing"], d["groups"]) == ("wisc.edu", TERM, LANDING, GROUPS), "Scope")
    check(set(d["sources"]) == set(URLS), "Files")
    for name, url in URLS.items():
        ref = d["sources"][name]
        check(ref["url"] == url and ref["selected_sha256"] == digest(d["facts"][name]), name)
    u = controls(d["facts"])
    check(u == d["controls"], "Student-load controls")
    return [{"term": TERM, "ug_joint_cells": sum(len(d["facts"]["undergraduate"][k]) for k in LEVELS),
             "undergraduates": u["All"]["students"], "undergraduate_full_time": u["All"]["full_time"],
             "undergraduate_at_least_15": u["All"]["at_least_15"],
             "freshman_standing": u["Freshman"]["students"], "new_freshmen": d["facts"]["facts"]["New freshmen"],
             "major_by_credit": None, "course_pairs": None}]


def rows():
    """Non-total undergraduate (standing, displayed enrolled credits, count), with no filled cells."""
    d = read(FILE)
    validate(d)
    u = d["facts"]["undergraduate"]
    return tuple((k, int(c), u[k][c]) for k in LEVELS for c in sorted(u[k], key=int))


def compare(histogram):
    """Compare synthetic counts on the same grid. Unknown level/load stays in the denominator."""
    reference = {(k, c): n for k, c, n in rows()}
    candidate = {}
    for level, credits, count in histogram:
        check(level in LEVELS or level is None, "Unknown standing should be None")
        check(credits is None or type(credits) is int and credits >= 0, "Credit label")
        check(type(count) is int and count >= 0 and (level, credits) not in candidate, "Invalid count or duplicate cell")
        candidate[level, credits] = count
    m, n = sum(reference.values()), sum(candidate.values())
    check(n > 0, "Positive denominator")
    missing_level = sum(v for (k, _), v in candidate.items() if k is None)
    missing_load = sum(v for (_, c), v in candidate.items() if c is None)
    unknown = sum(v for key, v in candidate.items() if None in key)
    distance = sum(abs(n * reference.get(key, 0) - m * candidate.get(key, 0))
                   for key in set(reference) | set(candidate))
    return {"reference_size": m, "comparison_size": n,
            "missing_standing": missing_level, "missing_credits": missing_load, "either_missing": unknown,
            "total_variation_over_published_histogram": str(Fraction(distance, 2*m*n)),
            "reference_only": True, "course_feasibility": None}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "wisconsin_academic_level_by_enrolled_credits", FILE,
                        "standing_by_load_only_not_program_or_course_demand")


if __name__ == "__main__":
    cli(FILE, validate, collect)
