"""Madison degree-seeking undergraduate credits by student school/college and standing."""

from __future__ import annotations

from collections import Counter
import json
import re
import sys
from time import sleep
from urllib.parse import urlencode

from ..common import check, digest, get, source_record
from . import wisconsin_credits as base
from .audit import cli, progress, read

FILE = "wisconsin_colleges.json"
CODES = "https://registrar.wisc.edu/program-codes/"
UNITS = {"ALS": "Agricultural and Life Sciences", "BUS": "Business", "EDU": "Education",
         "EGR": "Engineering", "HEC": "Human Ecology", "L&S": "Letters & Science",
         "NUR": "Nursing", "PHM": "Pharmacy"}
PROGRAM_COUNTS = {"ALS": 4, "BUS": 2, "EDU": 26, "EGR": 16, "HEC": 5, "L&S": 11, "MSN": 2,
                  "NUR": 4, "PHM": 2}
TERMS = base.TERM
LEVELS = base.LEVELS
URLS = {f"{k}.{ext}": base.BASE + "." + ext + "?:showVizHome=no&" +
        urlencode({"School/College": name, "Student Level": "Undergraduate"})
        for k, name in UNITS.items() for ext in ("csv", "pdf")}
URLS["codes"] = CODES


def parse_codes(raw):
    """Only the public UGRD code dictionary. These are programs, not individual majors."""
    from bs4 import BeautifulSoup
    doc = BeautifulSoup(raw, "html.parser")
    check("Effective: Summer 2026" in " ".join(doc.get_text(" ").split()), "SIS program edition")
    rows = [[" ".join(c.get_text(" ").split()) for c in r.select("th,td")]
            for r in doc.find("table").select("tr")]
    check(rows[0] == ["Program", "Description", "School/College", "Career"], "Program headings")
    result = {k: [] for k in PROGRAM_COUNTS}
    for code, _, unit, career in rows[1:]:
        check(career == "UGRD" and unit in result and code, "SIS scope")
        result[unit].append(code)
    return {k: sorted(items) for k, items in result.items()}


def _visible(rows):
    selected = set(sorted(rows["All"], key=int)[:18])
    return {k: {c: n for c, n in v.items() if c in selected} for k, v in rows.items() if v}


def parse_pdf(raw, unit):
    """Read the first 18 complete displayed rows, or all ten rows on Pharmacy."""
    import pymupdf
    check(raw.startswith(b"%PDF-"), "Expected PDF")
    names = (["Junior", "Senior"] if unit == "PHM" else LEVELS) + ["All"]
    # The visible scrollbar takes up to 12 points on the right. Numeric text stays
    # well within these bins with and without it. Pharmacy displays only three columns.
    width = 127.5 if unit == "PHM" else 76.5
    count = 10 if unit == "PHM" else 18
    heading = "Undergraduate " + " ".join(names[:-1]) + " Grand Total"
    label = "Agricultural and Life .." if unit == "ALS" else UNITS[unit]
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        check(len(doc) == 1, "Dashboard extent")
        page = doc[0]
        text = " ".join(page.get_text().split())
        check(heading in text and "Distribution of Credits" in text and
              text.endswith(f"Select Term {TERMS} Select Topic Academic Level Student School/Colle.. {label}"),
              ("Unexpected view or school", unit))
        labels, values = {}, {}
        for x, y, _, _, token, *_ in page.get_text("words"):
            if not 150 <= y <= 394 or not 130 <= x < 585:
                continue
            i = round((y-152)/13.5)
            check(0 <= i < count and abs(y - 152 - 13.5*i) <= 1.5, "Unexpected credit position")
            if x < 188:
                check(token.isdigit() and i not in labels, "Credit label")
                labels[i] = token
            else:
                j = int((x-188) // width)
                check(j < len(names) and (i, j) not in values and re.fullmatch(r"[1-9]\d{0,2}(?:,\d{3})*", token),
                      (unit, "Cell", token, x, y))
                values[i, j] = int(token.replace(",", ""))
    check(len(labels) == len(set(labels.values())) == count, "Rows")
    return {k: {labels[i]: values[i, j] for i in range(count) if (i, j) in values}
            for j, k in enumerate(names)}


def _targets(table):
    return {k: sum(v.values()) if v else None for k, v in table.items()}


def _matrix(facts):
    campus = read(base.FILE)
    base.validate(campus)
    check(set(facts) == set(UNITS), "Student unit list")
    result = {}
    pooled = {k: Counter() for k in LEVELS + ["All"]}
    for code, rows in facts.items():
        check(set(rows) == set(pooled), "Academic level labels")
        for k, r in rows.items():
            check(all(type(v) is int and v > 0 and c in campus["facts"]["undergraduate"][k]
                      for c, v in r.items()), "Incomplete or invalid cell")
            pooled[k].update(r)
        check(rows["All"] and rows["All"] == base._tally(rows, LEVELS), "Unit total by credit")
        result[code] = {"standing": _targets(rows), "published_non_total_cells": sum(len(rows[k]) for k in LEVELS),
                        "visible_pdf_cells": sum(len(r) for r in _visible(rows).values()),
                        "enrolled_load": base._summary(rows["All"])}
    check({k: dict(v) for k, v in pooled.items()} == campus["facts"]["undergraduate"],
          "Cross-unit sum by level and credit disagrees with the campus reference")
    return result


def _download(key, url):
    # A busy public export occasionally returns an empty 200 response.
    # Try once after a pause, never retry permission errors or drop the selection.
    sleep(1)
    try:
        return get(url)
    except ValueError as error:
        if str(error) != "Invalid response size":
            raise
        sleep(8)
        try:
            return get(url)
        except ValueError as retry:
            raise ValueError(f"No valid public export for {key}") from retry


def _collect_grids():
    refs, facts = {}, {}
    for key, url in URLS.items():
        if key == "codes":
            continue
        raw = _download(key, url)
        unit, kind = key.split(".")
        if kind == "csv":
            selected = facts[unit] = base.parse(raw, ug=True)
        else:
            selected = parse_pdf(raw, unit)
            check(selected == _visible(facts[unit]), ("PDF versus CSV", unit))
        refs[key] = source_record(url, raw, selected)
    return facts, refs


def collect():
    # Validate the independent codebook first. Never attempt to bypass access controls.
    raw = get(CODES)
    programs = parse_codes(raw)
    facts, refs = _collect_grids()
    refs["codes"] = source_record(CODES, raw, programs)
    return {"school_id": "wisc.edu", "term": TERMS, "landing": base.LANDING, "student_units": UNITS,
            "programs_ugrd_summer_2026": programs, "sources": refs, "facts": facts,
            "campus_undergraduate_sha256": digest(read(base.FILE)["facts"]["undergraduate"]),
            "controls": _matrix(facts)}


def replay_grids():
    """Verify only the 16 public table exports, with the separate SIS dictionary offline."""
    d = read(FILE)
    validate(d)
    facts, refs = _collect_grids()
    check(facts == d["facts"] and _matrix(facts) == d["controls"], "Grid values changed")
    check(len(refs) == 16, "All school exports required")
    changed = []
    for k, s in refs.items():
        prior = d["sources"][k]
        check(s["url"] == prior["url"] and s["selected_sha256"] == prior["selected_sha256"], k)
        if s["observed_sha256"] != prior["observed_sha256"]:
            changed.append(k)
    return {"mode": "replay-grids", "live_school_exports": len(refs), "live_program_dictionary": False,
            "changed_raw_same_selected": changed}


def validate(d):
    check((d["school_id"], d["term"], d["landing"], d["student_units"]) ==
          ("wisc.edu", TERMS, base.LANDING, UNITS), "Scope")
    check(d["campus_undergraduate_sha256"] == digest(read(base.FILE)["facts"]["undergraduate"]),
          "Campus control changed")
    codes = d["programs_ugrd_summer_2026"]
    flat = [c for group in codes.values() for c in group]
    check({k: len(v) for k, v in codes.items()} == PROGRAM_COUNTS and len(set(flat)) == len(flat)
          and codes["MSN"] == ["AMAJ", "UCRT"], "UGRD scope")
    facts = d["facts"]
    s = _matrix(facts)
    check(s == d["controls"] and set(d["sources"]) == set(URLS), "Controls")
    for k, url in URLS.items():
        obj = codes if k == "codes" else facts[k.split(".")[0]]
        selected = _visible(obj) if k.endswith(".pdf") else obj
        source = d["sources"][k]
        check((source["url"], source["selected_sha256"]) == (url, digest(selected)), k)
    return [{"term": TERMS, "units": len(s), "ug_students": sum(t["standing"]["All"] for t in s.values()),
             "ug_joint_cells": sum(t["published_non_total_cells"] for t in s.values()),
             "pdf_fields_checked": sum(t["visible_pdf_cells"] for t in s.values()),
             "program_codes_without_enrollment": len(flat), "course_offering_unit": None,
             "major_by_credit": None, "course_pairs": None}]


def rows():
    """Only observed (student school/college label, academic level, enrolled credit label, count)."""
    d = read(FILE)
    validate(d)
    return tuple((UNITS[k], level, int(c), v[c]) for k, unit in d["facts"].items() for level in LEVELS
                 for v in [unit[level]] for c in sorted(v, key=int))


def compare(histogram):
    """Check nonoverlapping aggregate cells without allocating unknown schools, standings or load."""
    from fractions import Fraction
    ref = {(s, k, c): n for s, k, c, n in rows()}
    pooled, obs = Counter(), {}
    for school, level, credits, count in histogram:
        check(school is None or school in UNITS.values(), "Student unit or None required")
        check(level is None or level in LEVELS, "Standing or None required")
        check(credits is None or type(credits) is int and credits >= 0, "Integer credit label or None")
        check(type(count) is int and count >= 0 and (school, level, credits) not in obs, "Duplicate or bad count")
        obs[school, level, credits] = count
        pooled[level, credits] += count
    result = base.compare((k, c, n) for (k, c), n in pooled.items())
    m, n = sum(ref.values()), sum(obs.values())
    delta = sum(abs(n * ref.get(key, 0) - m * obs.get(key, 0)) for key in set(ref) | set(obs))
    return {"comparison_size": n, "missing_unit": sum(v for (s, _, _), v in obs.items() if s is None),
            "any_missing": sum(v for k, v in obs.items() if None in k),
            "student_unit_level_credit_total_variation": str(Fraction(delta, 2*m*n)),
            "standing_credit_margin": result, "reference_only": True, "course_feasibility": None}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "wisconsin_student_college_standing_and_credits", FILE,
                        "student_unit_is_not_course_unit_no_major_requests_or_registration_links")


if __name__ == "__main__":
    if sys.argv[1:] == ["replay-grids"]:
        print(json.dumps(replay_grids()))
    else:
        cli(FILE, validate, collect)
