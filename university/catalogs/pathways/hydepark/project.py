"""Numeric and course-label projection of reviewed sections. No raw text or individual records."""
from __future__ import annotations

import re

from ...model import read_json, read_rows
from ...verify import require
from .menu import ACCESSED, RELEASE

SOURCE = RELEASE / "sources.json"
FIELDS = "fields.jsonl"
CODE = re.compile(r"\b([A-Z]{2,6}) *(\d{5})\b")
NUMERALS = {n: i for i, n in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen".split())}
COUNT = re.compile(r"\b(" + "|".join([*NUMERALS, r"\d{1,2}"]) + r")\b(?: [a-z-]+){0,2} (?:courses?|electives?)\b", re.I)
UNITS = re.compile(r"\b(\d{3,4}) (?:units?|credits?)\b|(?:total units\D+|\|\s*)(\d{3,4})\b", re.I)
TERMS = {
    "autumn": r"autumn|fall\b", "winter": "winter", "spring": "spring", "summer": "summer",
    "quarter": "quarter", "september": "september", "year1": r"first[- ]year|freshman",
    "year2": r"second[- ]year|sophomore", "year3": r"third[- ]year|junior",
    "year4": r"fourth[- ]year|senior", "deadline": "prior to|before|by the end",
    "core": r"\bcore\b|general education", "major": r"\bmajor", "minor": r"\bminor",
    "requirement": r"requir|must|have to", "prereq": r"prerequis|after completing",
    "grade": "grade|pass/fail|P/F|GPA", "approval": "approval|approved|permission|petition",
    "track": "track|pathway|specialization|concentration|variant",
    "advice": "advise|recommend|encourag|typically|should|ideal",
    "choice": r"either|choose|select|\bor\b", "elective": r"elective",
    "thesis": "thesis|BA paper|capstone", "honors": "honors", "overlap": "double[- ]count|more than one",
    "language": "language", "placement": r"placement|\bAP\b",
    "undergraduate": r"undergraduate|\bB\.?[AS]\b",
    "courses": "course", "interdisciplinary": "interdisciplinary",
}
IGNORE = re.compile(r"contact|@|professor|director \w+ [A-Z]|[A-Z][a-z]+ [A-Z]\. [A-Z][a-z]+|prof\.|[:.]org|student profile", re.I)
# Named-list sources only. Scattered mentions in a scope or sample do not suffice.
NOT_LIST = {"bs_thesis", "honors_only", "introductory_scope", "program_scope", "first_quarter",
            "thesis_only", "specified_core", "program_launch", "reading_requirement", "allied_variant"}


def facts(text):
    codes, ranges = [], []
    for m in CODE.finditer(text):
        code = f"{m[1]} {m[2]}"
        other = re.match(r"^\s*[-–]\s*(\d{5})\b", text[m.end():])
        if other:
            ranges.append([code, other[1]])
        else:
            codes.append(code)
    flags = [key for key, test in TERMS.items() if re.search(test, text, re.I)]
    amounts = [int(n) if n.isnumeric() else NUMERALS[n.lower()] for n in COUNT.findall(text)]
    units = [int(a or b) for a, b in UNITS.findall(text)]
    return [list(dict.fromkeys(codes)), ranges, flags, amounts, units]


def indexed(text):
    """Project L-prefixed local index lines with text/labels only. HTML or scripts are never executed."""
    for x in text.splitlines():
        m = re.match(r"^L(\d+):\s*(.*)", x)
        if m:
            s = re.sub(r"【\d+†([^†】]+).*?】", r"\1", " ".join(m[2].split()))
            if s and not IGNORE.search(s):
                yield int(m[1]), None, s


def project(source, body):
    lo, hi = source["lines"]
    rows = []
    for n, _, text in body:
        if lo <= n <= hi:
            result = facts(text)
            if any(result):
                rows.append([n, *result])
    require(rows and [r[0] for r in rows] == sorted({r[0] for r in rows}), "missing or duplicate index line")
    return {**source, "accessed": ACCESSED, "source_bytes_sha256": None, "fields": rows}


def rebuild(local):
    for n, src in enumerate(read_json(SOURCE), 1):
        page = (local / f"{n:02}.txt").read_text(encoding="utf8")
        require(src["url"] in page.splitlines()[0], "wrong page")
        yield project(src, indexed(page))


def panels(folder=RELEASE):
    src = read_json(SOURCE)
    for ref, row in zip(src, read_rows(folder / FIELDS), strict=True):
        require(ref.items() <= row.items() and all(ref["lines"][0] <= r[0] <= ref["lines"][1]
                                                  for r in row["fields"]), "locator mismatch")
        codes = sorted({c for f in row["fields"] for c in f[1]})
        yield {**row, "codes": codes, "named": row["scope"] not in NOT_LIST and len(codes) >= 2}
