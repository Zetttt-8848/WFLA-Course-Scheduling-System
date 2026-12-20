"""Dartmouth undergraduate D-Plan by class and term, matched to the location summary."""
from __future__ import annotations

from ..common import check, digest, get, source_record
from . import dartmouth
from .audit import cli, progress, read

FILE = "dplan.json"
URL = "https://public.tableau.com/views/EnrollmentCensus/Censussingleyear.pdf?:showVizHome=no"
TERMS = ["2025-summer", "2025-fall", "2026-winter", "2026-spring"]
META = {
    "school_id": "dartmouth.edu", "terms": TERMS,
    "landing": "https://www.dartmouth.edu/oir/data-reporting/factbook/studentcensus.html",
    "scope": "Undergraduate Enrollment by D-Plan and Class, 2025-26. Includes leave and special categories.",
    "context": "https://registrar.dartmouth.edu/students/enrollment/d-plan-changes/d-plan-petition-definitions",
    "comparison": "dartmouth.json 2025-fall Undergraduate Total",
    "null": "Printed row without a count for this term. Never inferred as zero.",
}
A, B, C, D, E, F = "6th year & Higher", "5th year", "26's", "27's", "28's", "29's"
OTHER = "Other/Unknown"
GROUPS = {
    "Resident in Hanover (R)": [A, B, C, D, E, F, "Incoming Exchange"],
    "Off Campus Program (O)": [A, C, D, E],
    "Exchange Program (X)": [C, D, E],
    "Transfer Programs (T)": [B, C, D, E],
    "Internships (I)": [A, B, C, D],
    "On Leave (L)": [A, B, C, D, E],
    OTHER: ["Spec. Comm. / HS", "DPlan Undetermined"],
}
LOCATIONS = {"On-Campus": [0], "Off-Campus": [1, 2, 3, 4, 5], "Other/Undetermined": [6]}
TOTAL = "Grand Total"


def extract(raw):
    import pymupdf
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        p = doc[0]
        text = " ".join(p.get_text().split())
        words = p.get_text("words")
    check("Undergraduate Enrollment by D-Plan and Class, 2025-26" in text and
          "Off-Campus location includes undergraduate students on leave" in text, "D-Plan coverage")
    for y, prefix in ((147, ["Location", "School"]), (322, ["D-Plan", "Class"])):
        line = dartmouth.row(words, y, 37, 455 if y == 147 else 237)
        check(line == prefix + ["Summer", "Fall", "Winter", "Spring"], "Calendar axis")
    location = {}
    for key, y in zip(LOCATIONS, (154, 199, 245), strict=True):
        check(dartmouth.row(words, y, 38, 94) == [key] and
              dartmouth.row(words, y, 95, 170) == ["Undergraduate", "Arts", "&", "Sciences"], key)
        location[key] = dartmouth.series(words, y, [193, 268, 344, 420])
    # Anchor the row at the "Class" label, not at its numeric centres.
    # Several D-Plan entries wrap at the left of the grid.
    labels = sorted(w[1] for w in words if 80 < w[0] < 82 and 326 < w[1] < 598)
    check(len(labels) == sum(len(v) + 1 for v in GROUPS.values()), "Class row count")
    plans = {}
    i = 0
    for group, classes in GROUPS.items():
        y = labels[i]
        prefix = [w[4] for w in sorted(words, key=lambda w: (round(w[1]), w[0]))
                  if 38 < w[0] < 79 and y - 2 <= w[1] < y + 7]
        check(" ".join(prefix) == group, (group, prefix))
        grid = plans[group] = {}
        for label in classes + ["Total"]:
            check(" ".join(dartmouth.row(words, labels[i], 79, 134)) == label, (group, label))
            grid[label] = terms(words, labels[i])
            i += 1
    check(dartmouth.row(words, 603, 39, 75) == ["Grand", "Total"], TOTAL)
    return {"by_location": location, "by_plan": plans, TOTAL: terms(words, 603)}


def terms(words, y):
    series = []
    for lo, hi in ((137, 156), (163, 181), (190, 208), (216, 235)):
        hits = dartmouth.row(words, y, lo, hi)
        series.append(dartmouth.number(hits, y) if hits else None)
    return series


def subtotal(lines):
    return [dartmouth.numeric(values) for values in zip(*lines, strict=True)]


def reconcile(facts):
    locations, plans = facts["by_location"], facts["by_plan"]
    check(set(locations) == set(LOCATIONS) and set(plans) == set(GROUPS), "Scope")
    rows = []
    for group, labels in GROUPS.items():
        grid = plans[group]
        check(set(grid) == set(labels + ["Total"]), group)
        for line in grid.values():
            dartmouth.check_line(line, 4, True)
        rows.extend(grid[k] for k in labels)
        check(subtotal([grid[k] for k in labels]) == grid["Total"], group)
    totals = [plans[k]["Total"] for k in GROUPS]
    for key, indexes in LOCATIONS.items():
        dartmouth.check_line(locations[key], 4)
        check(subtotal([totals[i] for i in indexes]) == locations[key], key)
    dartmouth.check_line(facts[TOTAL], 4)
    check(subtotal(totals) == subtotal(locations.values()) == facts[TOTAL], TOTAL)
    original = read(dartmouth.FILE)
    dartmouth.validate(original)
    fall = original["facts"]["classes"]["levels"]["Undergraduate Total"][dartmouth.FALLS.index("2025")]
    observed = sum(n is not None for counts in rows for n in counts)
    return {"class_lines": len(rows), "observed_cells": observed, "empty_cells": len(rows) * 4 - observed,
            "fall_2025_summary": fall, "fall_plan_minus_summary": facts[TOTAL][1] - fall,
            "fall_resident_minus_summary": locations["On-Campus"][1] - fall}


def collect():
    raw = get(URL)
    facts = extract(raw)
    data = {**META, "sources": {"census": source_record(URL, raw, facts)},
            "facts": facts, "controls": reconcile(facts)}
    validate(data)
    return data


def validate(data):
    check(all(data[k] == v for k, v in META.items()), "D-Plan metadata")
    src = data["sources"]["census"]
    facts = data["facts"]
    check(src["url"] == URL and src["selected_sha256"] == digest(facts), "D-Plan source")
    check(data["controls"] == reconcile(facts), "Census controls")
    return [{"term": t, "on_campus": facts["by_location"]["On-Campus"][i],
             "off_campus": facts["by_location"]["Off-Campus"][i],
             "other": facts["by_location"]["Other/Undetermined"][i],
             "dplan_total": facts[TOTAL][i], "dplan_categories": len(GROUPS),
             "class_cells": sum(facts["by_plan"][k][j][i] is not None
                                for k, labels in GROUPS.items() for j in labels)}
            for i, t in enumerate(TERMS)]


def iter_counts():
    """Detail cells only. Preserve nulls and original cohort or special labels."""
    data = read(FILE)
    validate(data)
    for i, term in enumerate(TERMS):
        for key, labels in GROUPS.items():
            for label in labels:
                yield term, key, label, data["facts"]["by_plan"][key][label][i]


def progress_rows():
    data = read(FILE)
    yield from progress(data, validate(data), "dartmouth_dplan_class_by_term", FILE,
                        "term_plan_includes_leave_and_other_nonstandard_states_no_requests")


if __name__ == "__main__":
    cli(FILE, validate, collect)
