"""Reproducible targeting of public course pages. A match remains a candidate until its label is checked."""
from __future__ import annotations

from collections import defaultdict
import re

from ...model import digest, read_rows
from ...verify import require
from ..samueli import records as sam
from ..tassels.records import load_paths
from ..westwood import records as west, source

REGISTRY = "https://registrar.ucla.edu/faculty-staff/courses-and-programs/department-and-subject-area-codes"
UNITS = "https://web.registrar.ucla.edu/cims/courses/glossaryhelp.asp?i=0"
SUBJECT_LINES = {"ANTHRO": 97, "A&O SCI": 111, "CHEM": 122, "CCAS": 123, "CLASSIC": 126, "COMM": 128,
                 "COM SCI": 133, "EPS SCI": 143, "ECON": 146, "ENGL": 150, "ENGCOMP": 152, "FRNCH": 163,
                 "GENDER": 164, "GLBL ST": 170, "I A STD": 185, "INTL DV": 186, "LIFESCI": 201,
                 "LING": 202, "MGMT": 204, "MATH": 213, "NEUROSC": 234, "PHILOS": 244, "PHYSICS": 245,
                 "PHYSCI": 247, "COMPTNG": 252, "PSYCH": 254, "SOCIOL": 275, "SPAN": 278, "STATS": 280}
POLICY = {"units": {"url": UNITS, "lines": [127, 129], "regulation": "760", "nominal_hours_per_unit": 3},
          "subjects": {"url": REGISTRY, "scope": "selected_subject_area_codes_only", "lines": SUBJECT_LINES},
          "source_bytes_sha256": None, "method": "public_index_review", "accessed": source.REVIEW}
FOCUS = {"COMPUTERSCIENCEBS", "COMPUTERSCIENCEANDENGINEERINGBS", "ECONOMICSBA", "BUSINESSECONOMICSBA"}
# Department prefixes in historical Tassels examples are not necessarily official transcript abbreviations.
# These are transparent research mappings, never proof of equivalence for enrollment.
ALIASES = {
    "AOS": "A&O SCI", "Anthro": "ANTHRO", "CCAS": "CCAS", "COMPTNG": "COMPTNG", "CS": "COM SCI",
    "Chem": "CHEM", "Chemistry": "CHEM", "Classics": "CLASSIC", "Communication": "COMM",
    "Communication Studies": "COMM", "Communications": "COMM", "ECON": "ECON", "Econ": "ECON", "Economics": "ECON",
    "ENG Composition": "ENGCOMP", "English": "ENGL", "English Comp": "ENGCOMP", "English Composition": "ENGCOMP",
    "EPS": "EPS SCI", "Earth & Planetary Sciences": "EPS SCI", "French": "FRNCH", "Gender": "GENDER",
    "Gender Studies": "GENDER", "Global St": "GLBL ST", "I A STD": "I A STD", "IDS": "INTL DV",
    "LIFE SCI": "LIFESCI", "LS": "LIFESCI", "LIfe Science": "LIFESCI", "Life Science": "LIFESCI",
    "Life Sciences": "LIFESCI", "Ling": "LING", "Linguistics": "LING", "Management": "MGMT", "Math": "MATH",
    "Neuroscience": "NEUROSC", "Philosophy": "PHILOS", "Physics": "PHYSICS", "Physiological Science": "PHYSCI",
    "Programs in Computing": "COMPTNG", "Psychology": "PSYCH", "Sociology": "SOCIOL", "Spanish": "SPAN",
    "Statistics": "STATS",
}


def slug(code):
    return re.sub("[^A-Z0-9]", "", code)


def alias(label):
    match = re.fullmatch(r"(.+) ([A-Z]*\d+[A-Z]*)", label)
    if match and match[1] in ALIASES:
        return ALIASES[match[1]] + " " + match[2]
    return None


def samueli():
    return list(read_rows(sam.RELEASE / "pages-01.jsonl"))


def candidates():
    fields = defaultdict(set)
    for p in west.catalog():
        for row in west.courses(p):
            fields[row["code"]].add(p["slug"])
    goals = defaultdict(set)
    for code, degree_slugs in fields.items():
        if degree_slugs & FOCUS:
            goals[code].add("degree")
        if len(degree_slugs) >= 10:
            goals[code].add("shared")
    for page in samueli():
        for term in page.get("blocks", []):
            for _, _, labels, flags, _ in term["cells"]:
                if len(labels) == 1 and not flags and "/" not in labels[0]:
                    goals[labels[0]].add("engineering")
    for path in load_paths():
        for term in path["terms"]:
            for item in term["items"]:
                labels = item.get("labels", [])
                if len(labels) == 1 and (code := alias(labels[0])):
                    goals[code].add("tassels")
    return {code: sorted(values) for code, values in sorted(goals.items())}


def selection(index, source_parts, date):
    """Use only selected entries of explicitly enumerated 2026 course sitemap subsections."""
    goals = candidates()
    by_slug = {slug(code): code for code in goals}
    require(len(by_slug) == len(goals), "ambiguous label normalization")
    sources, rows = [], {}
    for n, raw in source_parts:
        count = 0
        for i, address, modified in source.map_rows(raw, source.PREFIX):
            count += 1
            if address not in by_slug:
                continue
            code = by_slug[address]
            hit = rows.setdefault(code, {"code": code, "slug": address, "reasons": goals[code], "map_rows": []})
            hit["map_rows"].append([n, i, modified])
        sources.append({"number": n, "url": source.map_part(index, n), "sha256": digest(raw),
                        "course_2026_url_rows": count})
    return {"index": source.MAP, "index_sha256": digest(index), "sources": sources, "accessed": date,
            "selected": [rows[c] for c in sorted(rows)], "unmatched": sorted(set(goals) - rows.keys())}
