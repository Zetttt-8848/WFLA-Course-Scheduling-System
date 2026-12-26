"""Parse public LSA curriculum blocks. Effective dates and expiry dates are independent observations."""
from __future__ import annotations

import re

from . import index
from ...model import clean
from ...verify import require

SEASONS = ("Winter", "Spring", "Summer", "Fall")
TERM = re.compile(r"\b(Winter|Spring|Summer|Fall) (20\d{2})\b")
EFFECTIVE = re.compile(r"^Effective (?:Winter|Spring|Summer|Fall) 20\d{2}$")
CODE = re.compile(r"\b([A-Z]{2,12})\s+(\d{3}[A-Z]?)(?![\d\w])")
MORE = re.compile(r"^\s*(?:,\s*(?:(?:and|or)\s+)?|(?:and|or) +|/ *)(\d{3}[A-Z]?)(?![\d\w])")
SKIP = re.compile(r"contact|@|https?:|staff|professor|director|advisor|advising|room |office|facult|"
                  r"coordinat|counselor|\(\d{3}\)|\bphone\b|e-mail|honorific", re.I)
VISIBLE = re.compile(r"^(#|Effective|Minimum Credits)|\b[A-Z]{2,12} [0-9]{3}\b|credits?|grades?|prereq|"
                     r"Corequi|slots?|course[s ]|semester|first.year|junior|sophomore|senior", re.I)
MARKERS = {
    "exclusion": r"\b(?:cannot|except|excluded?|not count|not be (?:used|counted)|may not|not applicable|"
                 r"disallowed|do not|does not|no credit)\b",
    "permission": r"permission|approval|approved", "prior": r"pre-?requis|prior to|before|in advance",
    "parallel": r"concurren|co-?requis", "alternative": r"\bor\b|one of|either",
    "all": r"\band\b|all of", "elective": r"elective", "example": r"\b(?:e\.g\.|examples?|\bfor instance)",
    "transfer": r"transfer", "residency": r"\bAnn Arbor\b|residence", "core": r"\bcore\b",
    "advisory": r"recommended|strongly encouraged|endeavor|suggested|should",
    "first_year": r"\b(?:first[- ]year|freshman)\b", "sophomore": r"\bsophomore\b", "junior": r"\bjunior\b",
    "senior": r"\bsenior\b", "capstone": r"capstone", "lab": r"laborator|\blabs?\b",
    "minimum": r"\bat least|minim(?:um|ally)|or (?:more|better|higher)",
    "limit": r"maximum|at most|no more than|up to", "crosslist": r"cross[- ]?list|[A-Z]+/[A-Z]+ \d{3}",
    "incomplete": r"\*[^ ]|†|\[\.\.\.\]",
}
SECTIONS = {"prerequisit": "prerequisites", "requirement": "requirements", "honor": "honors",
            "grade": "grades", "residenc": "residency", "constraint": "constraints",
            "distribution": "distribution", "teaching": "teaching", "other department": "other_policies",
            "special department": "other_policies"}


def rank(term):
    m = TERM.fullmatch(term)
    require(m is not None, "term must be an English season followed by a four-digit year")
    return int(m[2]), SEASONS.index(m[1])


def line_text(line):
    s = clean(line)
    if s.endswith("...") or SKIP.search(s) or not VISIBLE.search(s):
        return None
    return s[:1200]


def code_list(s):
    """Separate explicit labels from continuations. Do not expand a numeric range."""
    direct, short = [], []
    for m in CODE.finditer(s):
        subject, num = m.groups()
        if subject in {"AND", "OR", "NOT", "NO", "THE", "TO", "IN", "OF", "IS", "FOR"}:
            continue
        after = s[m.end():]
        if re.match(r"^\s*(?:[-–—]\s*(?:\d{3}|level)|level|\+)", after, re.I):
            continue
        if re.search(r"\d{3}\s*[-–—]\s*$", s[:m.start()]):
            continue
        direct.append(f"{subject} {num}")
        rest = after
        while (more := MORE.match(rest)):
            rest = rest[more.end():]
            if re.match(r"^\s*(?:[-–—]\s*(?:\d{3}|level)|level|credits|\+)", rest, re.I):
                break
            short.append(f"{subject} {more[1]}")
    return list(dict.fromkeys(direct)), sorted(set(short) - set(direct))


def rule(s):
    labels, continuations = code_list(s)
    marks = [name for name, pat in MARKERS.items() if re.search(pat, s, re.I)]
    credits = re.findall(r"\b(\d+(?:\.\d+)?(?:[-–]\d+)?)\s*(?:credits?|cr\.)\b", s, re.I)
    grades = re.findall(r"\bgrade(?:s)? of ([A-DF][+–-]?)(?=\s|,|\.|$)", s, re.I)
    gpas = re.findall(r"\b(?:GPA(?: of)?\s+)(\d\.\d+)\b", s, re.I)
    if labels or credits or grades or gpas:
        return [labels, continuations, credits, [g.replace("–", "-") for g in grades], gpas, marks]
    return None


def project(rows, section, subkeys):
    """A version starts at 'Effective'. Never inherit a parent version into its concentration."""
    output, target, active, frame = [], section, None, None
    context = "major"
    opened, await_date, skip_section = False, True, False
    for n, raw in rows:
        s = line_text(raw)
        if s is None or n < 144:
            continue
        header = re.match(r"^## (.+? \((?:Major|Sub-Major)\))$", s, re.I)
        dated = s.startswith("### ") and TERM.search(s)
        if header:
            k = index.key(header[1])
            target = k if k in subkeys or k == section else None
            active = None
            await_date = True
            continue
        if dated:
            name = index.key(re.split(r" \((?:Winter|Spring|Summer|Fall) 20", s[4:])[0])
            terms = [m[0] for m in TERM.finditer(s)]
            frame = (n, name, terms[:2])
            target = name if name in subkeys or name == section else None
            active = None
            await_date = True
            continue
        if s.startswith("Effective"):
            if not await_date:
                # A date under Honors or a grade policy does not supersede the major.
                skip_section = True
                continue
            await_date, skip_section = False, False
            if not EFFECTIVE.fullmatch(s):
                active = None
                continue
            date = s.removeprefix("Effective ")
            if target is None:
                active = None
                continue
            # Repeated major-only text inside a sub-major block is not a historical edition.
            if target == section and opened and (not frame or frame[1] != section):
                active = None
                continue
            start, end, heading = None, None, None
            if frame and frame[1] == target:
                heading, _, dates = frame
                start = dates[0]
                end = dates[1] if len(dates) > 1 else None
            if target == section:
                opened = True
            context = "major"
            active = {"key": target, "effective": date, "line": n, "heading": heading, "from": start,
                      "through": end, "minimum_credits": [], "rows": [], "sections": []}
            output.append(active)
            continue
        if not active:
            continue
        if s.startswith("##"):
            skip_section = False
            title = s.lstrip("# ").casefold()
            context = next((v for k, v in SECTIONS.items() if title.startswith(k)), "other")
            active["sections"].append([n, context])
        elif skip_section:
            continue
        elif m := re.fullmatch(r"Minimum Credits: *(\d+)", s, re.I):
            active["minimum_credits"].append([n, int(m[1])])
        elif (data := rule(s)) is not None:
            active["rows"].append([n, context, *data])
    return output


def interpret(rows):
    """Convert compact fields into auditable facts. Labels do not prove equivalence."""
    result = []
    for n, section, direct, short, credits, grades, gpas, markers in rows:
        require(set(markers) <= MARKERS.keys() and all(CODE.fullmatch(c) for c in direct + short), "LSA row")
        result.append({"line": n, "section": section, "codes": direct, "shared_prefix": short,
                       "credit_mentions": credits, "grade_mentions": grades, "gpa_mentions": gpas, "flags": markers})
    return result


def coverage_status(version, term):
    point = rank(term)
    start, end = version["effective"], version["through"]
    if version["from"] not in (None, start):
        return "conflicting_start"
    if end and rank(end) < rank(start):
        return "invalid_range"
    if point < rank(start):
        return "before_effective"
    if end and point > rank(end):
        return "after_end"
    if end:
        return "inside_printed_range"
    return "effective_term" if term == start else "end_unspecified"
