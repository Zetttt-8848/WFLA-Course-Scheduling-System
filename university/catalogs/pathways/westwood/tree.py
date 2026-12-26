"""Normalize only public degree/organization facts, flags, option-tree structure and course codes."""
from __future__ import annotations

from html import unescape
from itertools import combinations
from math import comb
import re

from ...verify import require
from . import source

# Generic organizational titles exclude honorifics and sponsorships.
SCHOOLS = ("College of Letters and Science", "School of Engineering and Applied Science",
           "School of the Arts and Architecture", "School of Music", "School of Theater, Film, and Television",
           "School of Public Health", "School of Education and Information Studies", "School of Nursing",
           "School of Public Affairs")
# Reviewed paths/options and common structural headings only. Other titles are not reproduced.
LABELS = {
    "Preparation for the Major", "The Major", "Honors Program", "Computing Specialization", "Field Biology",
    "Biomolecular Engineering Option", "Environmental Engineering Option", "Semiconductor Manufacturing Engineering Option",
    "Chemical Engineering Core Option", "Biomedical Engineering Option", "Physical Chemistry Concentration",
    "Chemistry Concentration", "Organic Materials Concentration", "Optional Multidisciplinary Senior Thesis",
    "Senior Project", "Electronic Materials Option", "Materials Engineering Option",
    "Mathematics/History of Science Plan", "Medical and Life Sciences Plan", "Central American Studies Concentration",
    "Option 1", "Option 2", "Option 3", "Option 4", "Pathway I", "Pathway II", "Plan I—Research Immersion Laboratory",
    "Plan II—Advanced Independent Research", "Probability", "Computer Science Electives", "Technical Breadth",
    "Science and Technology", "Mathematics", "Economics", "Upper-Division Electives", "Management", "Electives",
    "Physics", "Chemistry", "Required Courses", "Core Courses", "Required Coursework",
}
TOKEN = r"one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty"
NUMBERS = {s: i for i, s in enumerate(TOKEN.split("|"), 1)}
NUMBER = rf"({TOKEN}|\d{{1,3}})"
CHOICE = re.compile(rf"Select {NUMBER} (?:of the following )?courses?(?: from)?:", re.I)
ALL = re.compile(rf"Complete the following(?: {NUMBER})? courses?[:.]", re.I)
SERIES = re.compile(r"Select one (?:of the following )?series(?: from)?:", re.I)
UNITS = re.compile(rf"(?:Complete|Select) {NUMBER} units( minimum)? from:", re.I)
TARGET = re.compile(rf"Complete {NUMBER} (?:upper-division )?courses as follows:", re.I)
AMOUNTS = re.compile(rf"\b{NUMBER}[- ](?:[\w-]+ ){{0,2}}(units?|courses?|quarters?|terms?)\b", re.I)
MARKS = {
    "required": r"must|\brequir|complete |mandatory", "advice": r"should|recommend|encourage",
    "gpa": r"\bGPA|grade.point", "letter_grade": "letter grade", "repetition": "repeat|repetition",
    "restriction": "restrict|cannot|prohibited|must not|may not|not allowed|except|exclud",
    "concurrent": r"co-?requisite|concurrent", "prior": "prerequis|prior to|before",
    "approval": "approv|permission|petition", "choice": r"\bor\b|either|select|choose",
    "transfer": "transfer", "crosslist": "multiple.list|cross.list", "upper": "upper.division",
    "minimum": r"at least|minimum", "maximum": r"up to|no more than|maximum",
    "timing": r"quarter|term|season|before|later than", "deadline": "deadline|by the end|later than",
    "alternative": r"substitut|equivalent|in lieu|alternative|instead", "elective": "elective",
}
CODE = re.compile(r"[A-Z& -]{2,13} [A-Z0-9]+")
FORMAT = ("source_position", "order", "code", "version", "url_path")


def clean(text):
    return " ".join(unescape(re.sub("<[^>]*>", " ", text or "")).split())


def _number(n):
    return int(n) if n.isdigit() else NUMBERS[n.lower()]


def flags(text):
    if not text:
        return {}
    values = {}
    marks = [k for k, pattern in MARKS.items() if re.search(pattern, text, re.I)]
    years = sorted(set(int(x) for x in re.findall(r"\b20[0123]\d\b", text)))
    totals = [[_number(m[1]), m[2].lower().rstrip("s")] for m in AMOUNTS.finditer(text)]
    gpas = sorted(set(re.findall(r"\b[0-4]\.\d{1,3}\b", text))) if "gpa" in marks else []
    for key, value in (("markers", marks), ("years", years), ("quantities", totals), ("grade_values", gpas)):
        if value:
            values[key] = value
    # Distinguish absence of text from an unrecognized instruction.
    return values or {"other": True}


def select(text, direct, children, is_set):
    """Conservative grammar for literal, unqualified statements only. Never infer from display order."""
    if SERIES.fullmatch(text) and not is_set and not direct and children:
        return ["series", 1]
    if m := TARGET.fullmatch(text):
        return ["reported_courses", _number(m[1])]
    if m := UNITS.fullmatch(text):
        return ["min_units" if m[2] else "reported_units", _number(m[1])]
    if is_set or children or not direct or len(direct) != len({r[2] for r in direct}):
        return None
    if m := CHOICE.fullmatch(text):
        n = _number(m[1])
        if 0 < n <= len(direct):
            return ["pick", n]
    if m := ALL.fullmatch(text):
        n = _number(m[1]) if m[1] else 1
        if n == len(direct):
            return ["all", n]
    return None


def course(r, position):
    require(r["academic_item_type"]["value"] == "subject", "unknown course link")
    code, version, path = (r["academic_item_" + key] for key in ("code", "version_name", "url"))
    slug = re.sub("[^A-Z0-9]", "", code)
    require(CODE.fullmatch(code) and re.fullmatch(r"202[2-6]\.\d\dR?", version), "course identity")
    require(path == f"/course/{version[:4]}/{slug}", "course link or edition mismatch")
    require(r["academic_item_credit_points"] == "", "new credit evidence requires review")
    return [position, int(r["order"]), code, version, path]


def node(row, key):
    text = clean(row["description"])
    direct = [course(x, i) for i, x in enumerate(row["relationship"], 1)]
    children = [node(c, f"{key}.{i}") for i, c in enumerate(row["container"], 1)]
    title = clean(row["title"])
    sets = [flags(clean(d["description"])) for d in row["dynamic_relationship"]]
    require(row["set_based"] in ("true", "false") and row["credit_points"] in ("0", ""), "new block semantics")
    is_set = row["set_based"] == "true"
    return {"key": key, "order": int(row["order"]), "label": title if title in LABELS else None,
            "group": row["vertical_grouping"]["value"], "set_based": is_set, "dynamic_sets": sets,
            "labels": direct, "children": children, "text_flags": flags(text),
            "instruction": select(text, direct, children, is_set or bool(sets))}


def policy(row, n):
    return {"position": n, "type": row["type"]["value"], "order": int(row["order"]),
            "flags": flags(clean(row["description"]))}


def project(raw):
    detail = raw["content"]
    require(raw["url"] == raw["final"] and raw["url"].startswith(source.MAJORS) and
            re.fullmatch("[0-9a-f]{64}", raw["sha256"]), "source mismatch")
    require(detail["academic_item_type"] == "Major" and detail["degree_level"] == "Undergraduate"
            and detail["status"]["label"] == "Approved" and detail["status"]["value"] == "Active"
            and detail["published_in_handbook"]["label"] == "Yes" and detail["implementation_year"] == source.YEAR,
            "not a published undergraduate major")
    title = detail["title"]
    slug = re.sub("[^A-Z0-9]", "", title.upper())
    code, _, name = detail["search_title"].partition(" - ")
    require(raw["url"] == source.MAJORS + slug and re.fullmatch("[0-9A-Z]{4}", code) and name == title,
            "slug, title or code mismatch")
    school, = [s for s in SCHOOLS if detail["parent_academic_org"]["value"].endswith(s)]
    structure = (detail["curriculumStructure"] or {}).get("container", [])
    tree = [node(x, str(i)) for i, x in enumerate(structure, 1)]
    return {"slug": slug, "title": title, "code": code, "degree": detail["degree_objective"],
            "org": [school, detail["academic_org"]["value"], detail["sub_academic_org"]["value"]],
            "edition": detail["version_name"], "url": raw["url"], "accessed": raw["accessed"],
            "source_sha256": raw["sha256"], "root": tree,
            **{field: [policy(r, i) for i, r in enumerate(detail[field], 1)]
               for field in ("entry_to_the_major", "enrollment_rules")}}


def walk(nodes):
    for group in nodes:
        yield group
        yield from walk(group["children"])


def choice_count(group):
    kind, count = group["instruction"] or (None, None)
    if kind in {"all", "pick"}:
        return comb(len(group["labels"]), count)
    if kind == "series" and all(child["labels"] and not any(
            child[k] for k in ("children", "text_flags", "dynamic_sets", "set_based"))
            for child in group["children"]):
        return len(group["children"])
    return None


def alternatives(group, *, limit=10000):
    """One group at a time, keeping literal series together. No degrees or individual approvals."""
    n = choice_count(group)
    require(n is not None, "group cannot be expanded")
    require(n <= limit, "expansion exceeds explicit bound")
    kind, count = group["instruction"]
    if kind == "series":
        for child in group["children"]:
            yield tuple(c[2] for c in sorted(child["labels"], key=lambda r: (r[1], r[0])))
    else:
        yield from combinations((r[2] for r in sorted(group["labels"], key=lambda r: (r[1], r[0]))), count)
