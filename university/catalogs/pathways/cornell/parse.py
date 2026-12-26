"""Extract structural curriculum facts from Cornell program pages. No titles of courses or personal text."""
from __future__ import annotations

from decimal import Decimal
import re

from ..penn.parse import bundles, classify, LABEL, AMOUNT
from ...model import clean
from ...verify import require

SCHOOL = "cornell.edu"
REVIEW = "2026-12-26"
VERSION = "cornell-ug-programs-2026-v1"
ROOT = "https://catalog.cornell.edu/programs/"
ALT = "https://courses.cornell.edu/programs/"
INDEX_EDITION = "2026-2027"
CODES = re.compile(r"CIP: (\d{2}\.\d{4}) \| HEGIS: (\d{4}(?:\.\d+)?) \| NYSED: (\d+)")
ABBR = re.compile(r"(?:^|\b)([A-Z]{2,8}) (\d{4}(?:, \d{4})+)$")
COUNT = r"\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve"
NUMBER = {s: i for i, s in enumerate(COUNT.split("|")) if i}
YEARS = {"First": 1, "Second": 2, "Third": 3, "Fourth": 4, "Fifth": 5, "Sixth": 6,
         "Freshman": 1, "Sophomore": 2, "Junior": 3, "Senior": 4}
SIGNALS = {
    "honors": r"\bhonou?rs?\b", "admission": r"admission|affiliat|declar",
    "core": r"\bcore\b|foundati", "prerequisite": r"pre.?requis", "required": r"required\b|must",
    "elective": r"elective", "engineering_core": r"duffield engineering core",
    "optional": r"optional|may (?:be|take)", "concentration": r"concentration|specialization",
    "one_or_more": r"at least|minimum", "limited": r"no more than|maximum",
    "wildcard": r"[A-Z]{2,9} (?:X|\d){1,3}X(?:X|\d){0,2}\b|pattern", "permission": r"approval|permission",
    "writing": r"writing", "campus_option": r"Rome and/or NYC", "nonacademic": r"non-academic",
    "restriction": r"\bcannot\b|may not|exclud|except", "advisory": r"suggested|recommended|typically",
    "physical_education": r"physical education", "footnote": r"\^\{|\*", "AP": r"\bAP\b|advanced placement",
}


def tags(s):
    return [k for k, expr in SIGNALS.items() if re.search(expr, s, 0 if k == "wildcard" else re.I)]


def course_count(s):
    m = re.match(rf"(?:select|choose|take|complete)\s+({COUNT})\b(?![-.])", s, re.I)
    if not m or re.match(r"\s*(?:credit|hour|cr\.)", s[m.end():], re.I):
        return None
    return int(m[1]) if m[1].isdigit() else NUMBER[m[1].lower()]


def value(s):
    s = s.strip().replace("–", "-")
    if not s:
        return None
    if re.fullmatch(r"(?:(?:>|<|≥|≤)=? *)?\d+(?:\.\d+)?(?:-\d+(?:\.\d+)?)?", s):
        return s.replace(" ", "")
    return None


def span(s):
    if s is None or not re.fullmatch(r"\d+(?:\.\d+)?(?:-\d+(?:\.\d+)?)?", s):
        return None
    values = list(map(Decimal, s.split("-")))
    return values[0], values[-1]


def balance(items, total):
    goal = span(total)
    bounds = [span(r["cu"]) for r in items]
    if not bounds or not goal or None in bounds:
        return "unknown"
    return "exact" if tuple(sum(b[i] for b in bounds) for i in range(2)) == goal else "different"


def policy(line):
    """Only direct, locally scoped quantities. Keep 'credits' distinct from course counts."""
    out = []
    for m in re.finditer(rf"\b(at least|a minimum of|minimum of|no more than|up to|a total of|must complete) "
                         rf"({COUNT}) (course[s]?|credit[s]?|semester[s]?)\b", line, re.I):
        how, n, unit = m.groups()
        n = int(n) if n.isdigit() else NUMBER[n.lower()]
        out.append([how.lower().replace(" ", "_"), n, unit.lower().rstrip("s")])
    return out


def project(lines):
    result, grid, active, started = [], False, False, False
    for i, text in lines:
        s = clean(text).replace("\u200b", "")
        if (not s or "@" in s or "http" in s or s.endswith("...") or s.startswith("---")
                or re.search(r"contact|staff|professor|director|advisor|faculty|coordinat", s, re.I)):
            continue
        cip = CODES.fullmatch(s)
        if cip:
            result.append([i, "classification", *cip.groups()])
            continue
        if s == "## Program Requirements":
            active, started = True, True
            result.append([i, "program"])
            continue
        if s == "Plan of Study Grid":
            grid = True
            result.append([i, "grid"])
            continue
        if re.match(r"^## (?:.*Graduation Requirements|Requirements for All Students|Learning Outcomes"
                    r"|Office of the University Registrar|Enrollment|Program Description)$", s):
            if active:
                result.append([i, "stop"])
            active = grid = False
            continue
        if grid:
            year = re.fullmatch(r"(\w+) Year", s)
            if year and year[1] in YEARS:
                result.append([i, "year", YEARS[year[1]]])
            elif re.fullmatch(r"(?:Fall|Spring|Summer|Winter)(?: Semester| Term)?(?: \| Hours)?", s):
                result.append([i, "season", s.split()[0].lower()])
            elif s.startswith("| Total Hours |"):
                result.append([i, "total", value(s.split("|")[-1])])
                grid = False
            elif s.startswith("| Hours |"):
                result.append([i, "hours", value(s.split("|")[-1])])
            elif "|" in s or re.match(r"^(?:or |& |and )?[A-Z]{2,8} \d{4}", s):
                cols = s.split("|")
                kind, codes, _, _ = classify(cols[0].strip())
                result.append([i, "position", kind, codes, value(cols[-1]), tags(s)])
            continue
        if not active:
            continue
        if s.startswith("##"):
            result.append([i, "section", len(s) - len(s.lstrip("#")), tags(s)])
            continue
        if "|" not in s and not re.match(r"^(?:or |& |and )?[A-Z]{2,8} \d{4}", s):
            facts = policy(s)
            if facts and len(s) < 270 and re.match("[A-Z0-9]", s) and re.search(
                    r"minimum|total|require|must|at least", s, re.I):
                result.append([i, "quantity", facts, tags(s)])
            continue
        cols = [v.strip() for v in s.split("|")]
        first = cols[0]
        if len(cols) == 4 and first.isdigit() and LABEL.search(cols[2]):
            first = cols[2]
        amount = value(cols[-1]) if len(cols) >= 2 else None
        count = course_count(first)
        kind, codes, _, _ = classify(first)
        shorthand = ABBR.fullmatch(first)
        if shorthand:
            codes = [shorthand[1] + " " + x for x in shorthand[2].split(", ")]
            kind = "shared_prefix"
        if codes:
            if not re.match(r"^(?:or |& |and )?[A-Z]{2,8} \d{4}\b", first):
                kind = "embedded"
            result.append([i, "codes", kind, codes, amount, tags(s)])
        elif first and first not in {"Code", "Hours", "Course", "Semesters"}:
            result.append([i, "choice" if count else "category", count, amount, tags(first)])
    return result


def parse_hit(raw, profile):
    lines = raw.splitlines()
    title, sep, suffix = lines[0].partition(" | Cornell University (")
    require(sep and suffix.endswith(")") and suffix.startswith((ROOT, ALT)), "Cornell header")
    url = suffix[:-1]
    return {"url": url, "via": url.replace(ALT, ROOT, 1).removesuffix("index.html"), "profile": profile,
            "title": title, "fields": project(enumerate(lines[2:], 1))}


def parse(fields):
    tables, rules, counts, classes, sections = [], [], [], [], []
    grid, term, year, line, block = None, None, None, 0, None
    for n, op, *args in fields:
        require(type(n) is int and n > line, "line order")
        line = n
        if op == "classification":
            classes.append({"line": n, "cip": args[0], "hegis": args[1], "nysed": args[2]})
        if op in {"section", "program", "stop"}:
            block = n
            sections.append({"line": n, "depth": args[0] if args else None,
                             "markers": args[1] if args else [op]})
        if op == "quantity":
            counts.append({"line": n, "section": block, "values": args[0], "markers": args[1]})
        if op in {"codes", "category", "choice"}:
            kind, codes, count = (args[0], args[1], None) if op == "codes" else (op, [], args[0])
            require(all(LABEL.fullmatch(c) for c in codes), "course labels")
            rules.append({"line": n, "section": block, "kind": kind, "codes": codes,
                          "count": count, "cu": args[-2], "markers": args[-1]})
        if op == "grid":
            grid = {"line": n, "terms": [], "cu": None}
            tables.append(grid)
            year = term = None
        if not grid:
            continue
        if op == "year":
            year = args[0]
        elif op == "season":
            require(year and term is None, "ambiguous sequence")
            term = {"year": year, "season": args[0], "line": n, "items": [], "notes": []}
        elif op == "position":
            require(term is not None, "position without label")
            kind, codes, cu, flags = args
            require(all(LABEL.fullmatch(c) for c in codes), "grid codes")
            dest = "notes" if "campus_option" in flags and not cu else "items"
            term[dest].append({"line": n, "kind": kind, "codes": codes, "cu": cu, "markers": flags})
        elif op == "hours":
            require(term and term["items"], "empty sequence")
            groups = bundles(term["items"])
            term.update({"cu": args[0], "bundles": groups, "balance": balance(groups, args[0]), "end": n})
            grid["terms"].append(term)
            term = None
        elif op == "total":
            require(term is None and grid["terms"], "incomplete sample")
            grid.update({"cu": args[0], "end": n, "balance": balance(grid["terms"], args[0]),
                         "years_with_codes": sorted({t["year"] for t in grid["terms"]
                                                      if any(row["codes"] for row in t["items"])})})
            grid = None
    # An indexed fragment without a printed overall total is never treated as a complete sample.
    return {"rules": rules, "quantities": counts, "classifications": classes, "sections": sections,
            "plans": [x for x in tables if x["cu"] is not None]}
