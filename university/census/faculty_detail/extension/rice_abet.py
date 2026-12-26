"""Rice undergraduate ABET degree headcount panels as published by the Registrar."""
import re
import unicodedata

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "rice_abet.json"
PAGE = "https://engineering.rice.edu/academics/enrollment-degrees-awarded/accreditation"
URL = "https://public.tableau.com/views/RiceUniversityPublicABETProgramsEnrollment/ABETUGEnroll.pdf?:showVizHome=no"
YEARS = [2022, 2023, 2024, 2025, 2026]
DEGREES = {
    "Bioengineering": ("BSBE", "rice.edu/p/12aa00d50c36824de454"),
    "Chemical Engineering": ("BSChE", "rice.edu/p/5b59049bc5d767045497"),
    "Civil Engineering": ("BSCE", "rice.edu/p/85bf55c39e06f820fbd8"),
    "Electrical and Computer Engineering": ("BSECE", "rice.edu/p/fbb8e93be3800e78b0f1"),
    "Materials Science and NanoEngineering": ("BSMSNE", "rice.edu/p/cf477d708874fdf4cddd"),
    "Mechanical Engineering": ("BSME", "rice.edu/p/c3f9a0ceaec3075359a6"),
}


def _extract(raw):
    import pymupdf

    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        check(len(doc) == 1, "Unexpected pages")
        p = doc[0]
        words = [((x+u)/2, y, w) for x, y, u, _, w, *_ in p.get_text("words")]
        text = unicodedata.normalize("NFKC", p.get_text())
    check("Undergraduate Enrollments by Major" in text and "Office of Registrar" in text, "Source")
    columns = sorted((x, int(w)) for x, y, w in words if 91 < y < 95 and w.isdigit())
    seasons = sorted(x for x, y, w in words if 77 < y < 81 and w == "Fall")
    check([y for _, y in columns] == YEARS and len(seasons) == 5
          and all(abs(x - a) < 1 for (x, _), a in zip(columns, seasons)), "Census years")
    labels = sorted(y for x, y, w in words if w == "Bachelor")
    check(len(labels) == len(DEGREES), "Scope")
    grid = {}
    for name, y in zip(DEGREES, labels):
        title = " ".join(w for x, b, w in sorted(words) if x < 385 and abs(y-b) < 1)
        check(title == "Bachelor of Science in " + name, title)
        seq = []
        for x, year in columns:
            count = [int(w) for a, b, w in words if abs(x-a) < 1 and abs(y-b) < 1 and w.isdigit()]
            check(len(count) == 1, "Missing or duplicated cell")
            seq.append(count[0])
        grid[name] = seq
    # In this export the original PDF stream lists the rightmost column first, bottom up.
    printed = [int(n) for n in re.findall(r"^([0-9]{1,3})$", text, re.M)]
    check(printed == [grid[n][j] for j in range(4, -1, -1) for n in reversed(DEGREES)], "Coordinate mismatch")
    return {"fall": YEARS, "bs_enrollments": grid, "class_year": None, "campus_total": None}


def collect():
    raw = get(URL)
    facts = _extract(raw)
    return {"school_id": "rice.edu", "landing": PAGE, "facts": facts,
            "sources": {"registrar": source_record(URL, raw, facts)}}


def validate(data):
    f, src = data["facts"], data["sources"]["registrar"]
    check(data["school_id"] == "rice.edu" and src["url"] == URL and data["landing"] == PAGE
          and src["selected_sha256"] == digest(f), "Rice scope")
    grid = f["bs_enrollments"]
    check(f["fall"] == YEARS and f["class_year"] is None and f["campus_total"] is None
          and set(grid) == set(DEGREES), "No extrapolated grades")
    check(all(len(row) == len(YEARS) and all(type(n) is int and n > 0 for n in row)
              for row in grid.values()), "Counts")
    rows = []
    for j, year in enumerate(YEARS):
        total = sum(v[j] for v in grid.values())
        check(total == [480, 498, 526, 560, 696][j], "Year check")
        rows.append({"term": f"Fall {year}", "bs_programs": len(grid), "sum_of_cells": total,
                     "unique_enrollment": None})
    return rows


def check_catalog():
    from university.catalogs.plans.collect import candidates

    catalog = {row["program_id"]: row for row in candidates("rice.edu")}
    for major, (code, pid) in DEGREES.items():
        r = catalog[pid]
        check(r["degree"] == code and r["school_id"] == "rice.edu"
              and r["name"] == f"Bachelor of Science in {major} ({code}) Degree", "Degree mismatch")
    return len(DEGREES)


def rows():
    data = read(FILE)
    validate(data)
    for major, (code, pid) in DEGREES.items():
        for y, n in zip(YEARS, data["facts"]["bs_enrollments"][major]):
            yield {"school_id": "rice.edu", "program_id": pid, "program": major, "degree": code,
                   "term": f"Fall {y}", "count": n, "standing": None, "course_requests": None, "url": URL}


def progress_rows():
    data = read(FILE)
    yield from progress(data, validate(data), "rice_abet_census", FILE,
                        "six_bs_programs_only_no_year_level_cross_major_deduplication_or_requests")


if __name__ == "__main__":
    cli(FILE, validate, collect)
