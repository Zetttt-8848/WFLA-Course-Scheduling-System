"""Fall census rows in the 12 Whiting residential B.S. catalog pages, distinct from departmental AY data."""
from collections import defaultdict
import re

from ..common import check, digest, get, source_record
from . import hopkins_cs as department
from .audit import cli, progress, read

FILE = "hopkins_census.json"
FIELDS = ["First-Year", "Sophomore", "Junior", "Senior"]
HEADER = ["Term", "Total", *FIELDS]
IDS = {
    "jhu.edu/p/2e81833031d77aae6d8e": "Applied Mathematics and Statistics",
    "jhu.edu/p/60ae23416d89c34f5d3a": "Biomedical Engineering",
    "jhu.edu/p/be1f736c8155ef3fbdcf": "Chemical and Biomolecular Engineering",
    "jhu.edu/p/95303e5b2fb0e15cad55": "Civil Engineering",
    "jhu.edu/p/31ff5645a61d23f80bd2": "Computer Engineering",
    "jhu.edu/p/5f35ff75b37ca626191c": "Computer Science",
    "jhu.edu/p/d4cf195332728e3f8b73": "Electrical Engineering",
    "jhu.edu/p/dedcc3ad9d401d9400c3": "Engineering Mechanics",
    "jhu.edu/p/fe7f2200404ab769272b": "Environmental Engineering",
    "jhu.edu/p/0495427b6efa31fc7248": "Materials Science and Engineering",
    "jhu.edu/p/85391589baac62035752": "Mechanical Engineering",
    "jhu.edu/p/91c7ecac9d1f06fe1216": "Systems Engineering",
}


def _directory():
    from university.catalogs.plans.collect import candidates

    items = {p["program_id"]: p for p in candidates("jhu.edu")
             if p["degree"] == "Bachelor of Science" and p["unit_ids"] == [department.UNIT]}
    check(set(items) == set(IDS), "Re-audit the full residential BS frame")
    urls = {}
    for key, p in items.items():
        check(p["name"] == IDS[key] + ", Bachelor of Science" and p["school_id"] == "jhu.edu"
              and p["identity"].startswith("https://e-catalogue.jhu.edu/engineering/full-time-residential-programs/"
                                           "degree-programs/"), "Program index")
        urls[key] = p["identity"]
    return urls


def _extract(raw):
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(raw, "html.parser")
    matched = []
    for t in soup.select("table"):
        table = [[" ".join(c.get_text(" ").split()) for c in row.select("th,td")] for row in t.select("tr")]
        if table and table[0] == HEADER:
            matched.append(table[1:])
    notes = [" ".join(t.get_text(" ").split()) for t in soup.select("h2,h3,h4,h5,caption,p,li")
             if len(t.get_text(" ")) < 350]
    return _selection(matched, notes)


def _selection(tables, notes):
    if not tables:
        check(not any("Based on Fall census" in t for t in notes), "Census table format changed")
        return {"has_table": False, "first_major_only": None, "rows": []}
    check(len(tables) == 1 and any("Based on Fall census" in t for t in notes), "Fall census definition")
    first = True if any("1st majors only" in t for t in notes) else None
    rows = []
    for row in tables[0]:
        check(len(row) == 6 and re.fullmatch("Fall [0-9]{4}", row[0]) and row[1].isdigit(), "Term or total")
        check(all(v.isdigit() or v == "-" for v in row[2:]), "Review missing-value notation")
        rows.append({"term": row[0], "total": int(row[1]), "printed": row[2:]})
    return {"has_table": True, "first_major_only": first, "rows": rows}


def collect():
    import time

    facts, sources = {}, {}
    for key, url in _directory().items():
        if facts:
            time.sleep(3)
        raw = get(url)
        facts[key] = _extract(raw)
        sources[key] = source_record(url, raw, facts[key])
    return {"school_id": "jhu.edu", "unit_id": department.UNIT, "fields": FIELDS, "facts": facts,
            "sources": sources}


def _program_rows(d):
    for pid, title in IDS.items():
        obj = d["facts"][pid]
        for row in obj["rows"]:
            counts = [None if n == "-" else int(n) for n in row["printed"]]
            delta = None if None in counts else sum(counts)-row["total"]
            yield {"school_id": d["school_id"], "unit_id": d["unit_id"], "program_id": pid, "name": title,
                   "degree": "BS", "term": row["term"], "first_major_only": obj["first_major_only"],
                   "counts": counts, "total": row["total"], "sum_minus_total": delta,
                   "complete_reconciled": delta == 0, "url": d["sources"][pid]["url"]}

def validate(d):
    check(d["school_id"] == "jhu.edu" and d["unit_id"] == department.UNIT and d["fields"] == FIELDS
          and set(d["facts"]) == set(d["sources"]) == set(IDS), "Program frame")
    starts = (None, 2018, 2017, 2016, 2017, 2017, 2017, 2014, 2016, 2016, 2014, None)
    urls = _directory()
    for (pid, program), start in zip(IDS.items(), starts, strict=True):
        src, obj = d["sources"][pid], d["facts"][pid]
        check(src["url"] == urls[pid] and src["selected_sha256"] == digest(obj), "Program URL or facts changed")
        terms = [f"Fall {y}" for y in range(start, 2026)] if start is not None else []
        if program == "Biomedical Engineering":
            terms.remove("Fall 2019")
        check(obj["has_table"] is bool(terms) and [row["term"] for row in obj["rows"]] == terms
              and obj["first_major_only"] is (True if pid == department.BS else None), "Coverage or major scope")
        for row in obj["rows"]:
            check(type(row["total"]) is int and row["total"] > 0 and len(row["printed"]) == 4
                  and all(type(v) is str and (v.isdigit() or v == "-") for v in row["printed"]), "Printed counts")
    terms = defaultdict(list)
    issues = {}
    for r in _program_rows(d):
        terms[r["term"]].append(r)
        if not r["complete_reconciled"]:
            issues[(r["name"], r["term"])] = (r["sum_minus_total"], tuple(i+1 for i, n in enumerate(r["counts"])
                                                                       if n is None))
    check(issues == {("Civil Engineering", "Fall 2018"): (None, (1,)),
                     ("Civil Engineering", "Fall 2019"): (1, ()),
                     ("Engineering Mechanics", "Fall 2020"): (None, (2,)),
                     ("Engineering Mechanics", "Fall 2021"): (None, (3,))}, "Recheck omissions and mismatches")
    latest = terms["Fall 2025"]
    check(sum(r["total"] for r in latest) == 1796 and
          [sum(r["counts"][j] for r in latest) for j in range(4)] == [415, 452, 465, 464],
          "2025 sum of program counts only")
    return [{"term": term, "programs_reporting": len(rows), "year_cells": 4*len(rows),
             "dash_count": sum(v is None for r in rows for v in r["counts"]),
             "usable_cells": 4*sum(r["complete_reconciled"] for r in rows),
             "printed_program_totals_sum": sum(r["total"] for r in rows), "unique_student_count": None}
            for term, rows in sorted(terms.items())]


def rows():
    d = read(FILE)
    validate(d)
    for program in _program_rows(d):
        values = program.pop("counts")
        for label, value in zip(FIELDS, values):
            yield {**program, "class_label": label, "count": value, "printed_dash": value is None,
                   "usable_count": value if program["complete_reconciled"] else None, "requests": None,
                   "transfer": None, "entry_year": None}


def compare_cs():
    """Pair Fall and AY labels by starting year. Neither replaces the other."""
    d = read(FILE)
    validate(d)
    original = read(department.FILE)
    department.validate(original)
    annual = original["facts"]["primary_bs"]
    fall = {int(row["term"][-4:]): row for row in _program_rows(d) if row["program_id"] == department.BS}
    for i, year in enumerate(department.YEARS):
        series = [annual[label][i] for label in department.FIELDS]
        card = fall.get(year)
        total = annual[department.PRIMARY][i]
        yield {"ay_start": year, "ay_by_year": series, "ay_total": total,
               "ay_sum_minus_total": sum(series) - total, "fall_by_year": card["counts"] if card else None,
               "fall_total": card["total"] if card else None,
               "identical": (card["total"] == total and card["counts"] == series) if card else None,
               "same_census_date_verified": None}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "hopkins_bs_fall_census", FILE,
                        "only_cs_explicit_first_major_two_programs_without_table_no_declaration_or_request_link")


if __name__ == "__main__":
    cli(FILE, validate, collect)
