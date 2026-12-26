"""Fall cells in Berkeley EECS & ECE suggested programs. Calendar-year and population weights unknown."""
from __future__ import annotations

from collections import Counter, defaultdict
from itertools import product
import re

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "berkeley_paths.json"
PROGRAMS = "https://eecs.berkeley.edu/resources/undergrads/eecs-2/study-plans/"
RENUMBER = "https://math.berkeley.edu/courses/enrollment"
TRACKS = ("No College Level Math", "Math 51 Complete", "Math 51 + 52 Complete", "3 Year Plan", "3.5 Year Plan")
ALL = ("ECE", "EECS", "EECS/NE", "EECS/MSE")
POLICY = {"normal_semester_min_units": 12, "normal_annual_average_units": 30,
          "letter_graded_technical_courses_min": 2, "degree_min_units": 120,
          "rc_due_by_end_of_sophomore": True, "cs10_optional_before_61a": True, "exceptions_possible": True}
TAGS = {
    "R&C A†": "reading_composition_a", "Ethics": "ethics", "Ethics Course": "ethics",
    "Ethics with H/SS": "ethics_hss", "LD H/SS": "lower_hss", "LD/HSS": "lower_hss",
    "LD Humanities/Social Science": "lower_hss", "UD H/SS": "upper_hss",
    "UD Humanities/Social Science": "upper_hss", "Free Elective": "free",
    "Science Elective": "science", "Natural Science Elective": "natural_science",
    "Upper Div Tech Elective": "upper_technical", "Upper-Division Technical Elective": "upper_technical",
    "EECS Upper Div Elective": "upper_eecs", "Tech Electives": "technical_plural",
    "ECE Breadth Course": "ece_breadth", "ECE Breadth": "ece_breadth",
    "ECE Breath Course": "ece_breath_source_typo",
    "ELENG 66/ELENG 64": "slash_eleng66_eleng64", "Chem 1A and AL/4A": "chem_1a_and_al_slash_4a",
}
# One list per alternative, crossed by slot. None keeps an ambiguous printed option.
CHOICES = {
    "Math 54 or Physics 89": [["MATH 54"], ["PHYSICS 89"]],
    "Physics 7A or 5A": [["PHYSICS 7A"], ["PHYSICS 5A"]],
    "Physics 7B or 5B+5BL": [["PHYSICS 7B"], ["PHYSICS 5B", "PHYSICS 5BL"]],
    "Physics 7B or 5B+BL": [["PHYSICS 7B"], None],
    "Physics 7B or 5B +BL": [["PHYSICS 7B"], None],
    "CS 61A or Engin 7": [["COMPSCI 61A"], ["ENGIN 7"]],
    "EE 64 or CS 61C": [["ELENG 64"], ["COMPSCI 61C"]],
    "ENGIN 40 or PHYSICS 12": [["ENGIN 40"], ["PHYSICS 12"]],
    "ELENG 140 or EECS151 +151LA or EECS 151 +151LB":
        [["ELENG 140"], ["EECS 151", "EECS 151LA"], ["EECS 151", "EECS 151LB"]],
}


def _layout():
    for p in ALL[:2]:
        for track in TRACKS:
            years = ["1", "2", "3"]
            if track != TRACKS[3]:
                years.append("3.5" if track == TRACKS[4] else "4")
            for y in years:
                yield p, track, y
    for p in ALL[2:]:
        for y in ("1", "2", "3", "4"):
            yield p, "Joint", y


def _slot(s):
    if s in TAGS:
        return {"tag": TAGS[s], "choices": [None]}
    if s in CHOICES:
        choices = CHOICES[s]
        return {"tag": "physics_5b_plus_bl" if None in choices else "choice", "choices": choices}
    check(re.fullmatch(r"(?:CS|Math|Physics|EE|ELENG|NUCENG|MATSCI|PHYSICS|ENGIN) \d+[A-Z]?\*?", s),
          "Unknown Fall slot "+s)
    subject, number = s.rstrip("*").split()
    subject = {"CS": "COMPSCI", "EE": "ELENG"}.get(subject, subject.upper())
    name = subject+" "+number
    if name == "MATH 1A":
        return {"tag": "prior_code_math_1a", "choices": [["MATH 51"]]}
    return {"tag": "specific", "choices": [[name]]}


def _plans(raw):
    from bs4 import BeautifulSoup
    doc = BeautifulSoup(raw, "html.parser")
    s = doc.select_one("main") or doc
    text = " ".join(s.get_text(" ").split())
    for sample in ("Most students are required to complete at least 12 units per semester and an average of 30 units per year",
                   "Exceptions can be made", "At least two of your courses must be letter-graded technical courses",
                   "The sample programs listed on this page are intended to serve as examples",
                   "must complete no fewer than 120 semester units", "CS 10 is an optional course",
                   "It may be taken prior to taking CS 61A", "R&C requirement must be completed by the end of Sophomore year",
                   "Transferring into the joint major from another COE major will be discontinued after Fall 2026",
                   "EECS/NE Joint Majors", "EECS/MSE Joint Majors"):
        check(sample in text, "EECS sample conditions")
    tabs = [" ".join(x.get_text(" ").split()) for x in s.select("span.kt-title-text")]
    check(tabs == ["ECE", "EECS", "Joint Majors", *TRACKS, *TRACKS], "Program tabs")
    tables = s.select("table")
    layout = list(_layout())
    check(len(tables) == len(layout), "Year tables")
    rows = []
    for idx, (t, (p, track, year)) in enumerate(zip(tables, layout), 1):
        heading = t.find_previous(["h3", "h4", "h5", "strong"])
        check(" ".join(heading.get_text(" ").split()) == "Year "+year, "Study year")
        data = [[" ".join(c.get_text(" ").split()) for c in row.select("th,td")] for row in t.select("tr")]
        check(data[0][0] == "Fall" and (year == "3.5" or data[0][1] == "Spring"), "Fall column")
        slots = []
        for r in data[1:]:
            if year == "3.5":
                check(not any(data[0][1:]), "Single fall term")
                item = " ".join(r).strip()
            else:
                item = r[0]
            if item:
                slots.append(_slot(item))
        rows.append({"program": p, "track": track, "year": year, "table": idx, "fall_slots": slots})
    return {"sample_year": None, "policy": POLICY, "joint_transfer_change_after": "Fall 2026", "plans": rows}


def collect():
    from bs4 import BeautifulSoup
    raw = get(PROGRAMS)
    plans = _plans(raw)
    other = get(RENUMBER)
    t = " ".join(BeautifulSoup(other, "html.parser").get_text(" ").split())
    check("Effective Fall 2025, Math 1A will be offered as Math 51" in t, "Renumbering notice")
    change = {"MATH 1A": "MATH 51", "effective": "Fall 2025"}
    return {"school_id": "berkeley.edu", "facts": plans, "renumber": change,
            "sources": {"sample": source_record(PROGRAMS, raw, plans),
                        "math": source_record(RENUMBER, other, change)}}


def _offerings():
    from university.policies import berkeley_extension
    courses = defaultdict(lambda: defaultdict(dict))
    for r in berkeley_extension.meetings():
        if r["term"] != "2026-fall" or not r.get("ccn"):
            continue
        code, ccn = r["course"], r["ccn"]
        refs = courses[code][r["component"]]
        check(ccn not in refs or refs[ccn] == r["fixed_units"], "CCN units")
        refs[ccn] = r["fixed_units"]
    result = {}
    for code, group in courses.items():
        vals = {v for refs in group.values() for v in refs.values()}
        unit = next(iter(vals)) if len(vals) == 1 else None
        result[code] = {"fixed_units": unit,
                        "ccns": {tag: sorted(refs) for tag, refs in group.items()}}
    return result


def _bundles(plans, offers):
    for r in plans:
        slots = r["fall_slots"]
        for index, parts in enumerate(product(*(x["choices"] for x in slots)), 1):
            codes = [k for part in parts if part is not None for k in part]
            check(len(codes) == len(set(codes)), "Repeated course within sample term")
            pending = [x["tag"] for x, part in zip(slots, parts) if part is None]
            unknown = [k for k in codes if k not in offers or offers[k]["fixed_units"] is None]
            yield {k: v for k, v in r.items() if k != "fall_slots"} | {
                "alternative": index, "named_courses": codes, "unresolved_slots": pending,
                "missing_in_slice": [k for k in codes if k not in offers], "unknown_units": unknown,
                "known_units": sum(offers[k]["fixed_units"] for k in codes if k not in unknown),
                "actual_units": None, "observed_students": None, "eligibility": None,
                "section_feasibility": None,
            }


def validate(d):
    f, sources = d["facts"], d["sources"]
    check(d["school_id"] == "berkeley.edu" and set(sources) == {"sample", "math"} and
          f["policy"] == POLICY and f["sample_year"] is None and f["joint_transfer_change_after"] == "Fall 2026",
          "Sample-only data")
    check(d["renumber"] == {"MATH 1A": "MATH 51", "effective": "Fall 2025"}, "Prior code")
    for name, url, data in (("sample", PROGRAMS, f), ("math", RENUMBER, d["renumber"])):
        check(sources[name]["url"] == url and sources[name]["selected_sha256"] == digest(data), "Source "+name)
    plans = f["plans"]
    check([(r["program"], r["track"], r["year"]) for r in plans] == list(_layout()), "Program-year sequence")
    for i, r in enumerate(plans, 1):
        check(r["table"] == i and 1 <= len(r["fall_slots"]) <= 5, "Plan locator")
        for slot in r["fall_slots"]:
            tag, choices = slot["tag"], slot["choices"]
            if tag in TAGS.values():
                check(choices == [None], "Unresolved elective")
            elif tag == "specific":
                check(len(choices) == len(choices[0]) == 1 and re.fullmatch(r"[A-Z]+ \d+[A-Z]?", choices[0][0]),
                      "Specific course")
            elif tag == "prior_code_math_1a":
                check(choices == [["MATH 51"]], "Math code")
            else:
                check(tag in ("choice", "physics_5b_plus_bl") and choices in CHOICES.values(), "Alternatives")
    return [{"term": "Undated sample Fall",
             "program_types": len(ALL), "paths": len({(r["program"], r["track"]) for r in plans}),
             "study_year_rows": len(plans), "fall_slots": sum(len(r["fall_slots"]) for r in plans),
             "observed_student_schedules": None, "path_weights": None}]


def plans():
    """One record per example Fall term, regardless of year or course coverage."""
    d = read(FILE)
    validate(d)
    return d["facts"]["plans"]


def offerings():
    """P66 calendar references by course, never a Cartesian product of its component CCNs."""
    subset = {c for r in plans() for slot in r["fall_slots"] for opt in slot["choices"] if opt for c in opt}
    return {k: v for k, v in _offerings().items() if k in subset}


def bundles():
    """Include all alternatives, courses absent from the limited slice and uninstantiated electives."""
    return list(_bundles(plans(), _offerings()))


def audit_links():
    v = bundles()
    linked = {r["table"] for r in v if len(r["named_courses"])-len(r["unknown_units"]) >= 2}
    named = {code for r in v for code in r["named_courses"]}
    missing = {code for r in v for code in r["missing_in_slice"]}
    return {"term": "Fall 2026", "sample_term_tables": len({r["table"] for r in v}),
            "variants": len(v), "unique_codes": len(named), "linked_codes": len(named-missing),
            "unseen_codes": sorted(missing), "tables_with_some_two_fixed_course_variant": len(linked),
            "variants_with_unresolved_slots": sum(bool(r["unresolved_slots"]) for r in v),
            "known_unit_histogram": dict(sorted(Counter(r["known_units"] for r in v).items())),
            "is_actual_demand": False}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "berkeley_fall_program_samples", FILE,
                        "advising_examples_only_no_year_or_weights_or_registration_inference")


if __name__ == "__main__":
    cli(FILE, validate, collect)
