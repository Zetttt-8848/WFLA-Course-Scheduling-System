"""Structural projection of public catalog table hits. No personal information or course titles."""
from __future__ import annotations

from decimal import Decimal
import re

from ...model import clean
from ...verify import require

SCHOOL, VERSION, ACCESSED = "upenn.edu", "penn-ug-2026-v1", "2026-12-26"
ROOT = "https://catalog.upenn.edu/undergraduate/programs/"
COHORT = "Fall 2026 onward"
YEARS = ("First", "Second", "Third", "Fourth", "Fifth", "Sixth")
STANDING = ("Freshman", "Sophomore", "Junior", "Senior")
LABEL = re.compile(r"\b([A-Z]{2,8}) +(\d{4})(?!\w)")
RANGE = re.compile(r"\b[A-Z]{2,8} \d{4}\s*[-–]\s*(?:[A-Z]{2,8} )?\d{4}\b")
BARE = re.compile(r"^(?:or |& |and )?[A-Z]{2,8} \d{4}")
AMOUNT = re.compile(r"(?:\d+(?:\.\d+)?|\.\d+)")
DAYS = {"Fall", "Spring", "Summer"}
FLAGS = {
    "alternative": r"\bor\b|select|choose", "elective": r"\belectives?\b",
    "sciences": r"science|\bSS\b", "humanities": r"humanit", "math": r"\bmath",
    "writing": r"\bwrit", "statistics": r"statistic", "capstone": r"capstone",
    "technical": r"technical", "leadership": r"leadership", "business": r"business",
    "concentration": r"concentration", "language": r"\blanguage", "general": r"general",
    "project": r"project|thesis", "other": r"\bother\b", "research": r"research",
    "permission": r"\bapproval|permission", "footnote": r"\^\{|\*",
    "menu": r"\b(?:choose|select) (?:one|1) of the following",
    "conditional": r"\b(?:if needed|exempt|waiver|or approved)\b",
    "crosslist": r"\b[A-Z]{2,8}/[A-Z]{2,8} \d{4}\b",
}

POLICIES = {
    "capstone_fall_2027": r"Beginning with capstones offered in Fall 2027, all students must complete all business fundamentals as a prerequisite",
    "dmd_last_2026": r"Fall 2026 admissions cycle is the last group of new students for the DMD program",
    "vic_start_2027": r"Fall 2027 admissions cycle will feature a new program, BSE in Visual and Interactive Computing",
    "restricted_statistics_2021": r"effective Fall 2021 STAT 4050 and STAT 4220 can only be used as free electives",
    "engineering_2020": r"requirements for the (?:BAS|BSE) degree for students entering in Fall 2020 and beyond",
}


def policies(lines):
    return [[i, k] for i, line in lines for k, pattern in POLICIES.items()
            if re.search(pattern, clean(line), re.I)]


def amount(s):
    if not s:
        return None
    raw = clean(s).replace("–", "-")
    if AMOUNT.fullmatch(raw):
        return str(Decimal(raw))
    return raw if re.fullmatch(r"\d+(?:\.\d+)?-\d+(?:\.\d+)?", raw) else "review"


def classify(text, *, attendance=None):
    """Preserve split parts of term and ambiguous code continuations."""
    part = re.match(r"^(?:Fall|Spring) (?:Part of Term )?([12])\b", text, re.I)
    pos = int(part[1]) if part else None
    if re.fullmatch(r"(?:Fall|Spring) Courses", text, re.I):
        return "load", [], [], None
    if part or (attendance and re.match(r"^(Fall|Summer|Spring)\b", text, re.I)):
        return "part_load", [], [], pos
    labels = []
    without_ranges = RANGE.sub(" ", text)
    for m in LABEL.finditer(without_ranges):
        tail = without_ranges[m.end():]
        if re.match(r"\s*[-–]\s*(?:\d{4}|level)", tail, re.I):
            continue
        labels.append(f"{m[1]} {m[2]}")
    flags = [k for k, pattern in FLAGS.items() if re.search(pattern, text, re.I)]
    if RANGE.search(text):
        flags.append("range")
    if re.match(r"^or\b", text, re.I):
        mode = "or_continuation"
    elif re.match(r"^(?:&|and\b)", text, re.I):
        mode = "and_continuation"
    elif LABEL.fullmatch(text):
        mode = "one"
    elif labels:
        mode = "review"
    else:
        mode = "open"
    return mode, labels, flags, pos


def fields(lines):
    output, attendance = [], None
    for i, l in lines:
        text = clean(l)
        if not (re.search(r"^(?:#{2,}|(?:first|second|third|fourth|fifth|sixth) year|fall|spring|summer"
                          r"|plan of study grid|total course units)", text, re.I)
                or "|" in text or text in STANDING or BARE.match(text)):
            continue
        if (text.endswith("...") or re.search(
                r"@|https?:|Professor|contact|telephone|advisor|advising office|coordinator|director|department head|email",
                text, re.I)):
            continue
        title = re.sub("^#+ *", "", text)
        if "pause on accepting applications" in title.lower():
            output.append([i, "admissions_paused"])
        elif title.startswith("Plan of Study for Less Than Full-Time"):
            attendance = "less_than_full_time"
        elif title.startswith("Plan of Study for Full-Time"):
            attendance = "full_time"
        elif title == "Plan of Study Grid":
            output.append([i, "start", attendance])
        elif title.endswith(" Year") and title[:-5] in YEARS:
            output.append([i, "year", YEARS.index(title[:-5]) + 1])
        elif title in STANDING:
            output.append([i, "year", STANDING.index(title) + 1])
        elif title in DAYS or (title.partition(" |")[0] in DAYS and title.endswith("| Course Units")):
            output.append([i, "term", title.split()[0].lower()])
        elif "|" in title or BARE.match(title):
            cols = [x.strip() for x in title.split("|")]
            if cols[0].startswith("---"):
                continue
            cu = amount(cols[-1]) if len(cols) > 1 else None
            if not cols[0] and len(cols) == 3 and cols[1] in {"Course Units", "Total Course Units"}:
                output.append([i, "total" if cols[1] == "Course Units" else "end", cu])
            elif cols[0] == "Total Course Units":
                output.append([i, "subtotal", cu])
            elif cols[0]:
                kind, codes, flags, part = classify(cols[0], attendance=attendance)
                if kind == "part_load" and cu is None:
                    embedded = re.search(r"(\d+(?:\.\d+)?) C\.U\.", cols[0])
                    if embedded:
                        kind = "part_detail"
                        cu = amount(embedded[1])
                if len(cols) > 1 and re.search(FLAGS["conditional"], cols[1], re.I):
                    flags.append("conditional")
                if len(cols) == 2 and cu == "review":
                    cu = None
                if (kind == "open" and cu is None and not flags) or cols[0] == "Code":
                    continue
                output.append([i, "row", kind, codes, cu, list(dict.fromkeys(flags)), part])
    return output


def index_hit(text, *, profile, via):
    lines = text.splitlines()
    title, separator, endpoint = lines[0].partition(" < University of Pennsylvania (")
    require(separator and endpoint.startswith(ROOT) and endpoint.endswith(")"), "catalog title")
    source = endpoint[:-1]
    require("?" not in source and "#" not in source and source.endswith(("/", "/index.html")), "catalog scope")
    entry = r"\bentering (?:in )?(?:the )?Fall (?:of )?2026 and later\b"
    body = lines[2:]
    cohort = (COHORT if any(re.search(entry, l, re.I) for l in body) else "2026-27"
              if any(re.search(r"2026[-–]27 catalog", l, re.I) for l in body) else None)
    return {"title": title, "source": source, "via": via, "profile": profile,
            "cohort": cohort, "fields": fields(enumerate(body, 1)), "policies": policies(enumerate(body, 1))}


def check_sum(rows, total):
    if not rows or not total or not AMOUNT.fullmatch(total):
        return "unknown"
    if any(not r["cu"] or not AMOUNT.fullmatch(r["cu"]) for r in rows):
        return "unknown"
    return "exact" if sum(Decimal(r["cu"]) for r in rows) == Decimal(total) else "different"


def bundles(rows):
    """Preserve menu structure without turning every visible code into a scheduled requirement."""
    groups = []
    continuation = {"or_continuation": "options", "and_continuation": "together"}
    for row in rows:
        kind = row["kind"]
        if kind == "part_detail":
            continue
        if kind in continuation and groups and not groups[-1]["cu"]:
            parent = groups[-1]
            mode = continuation[kind]
            parent["mode"] = mode if parent["mode"] in {"one", mode} else "review"
            parent["cu"] = row["cu"]
            parent["lines"].append(row["line"])
            parent["codes"].extend(row["codes"])
        elif (kind == "one" and not row["cu"] and groups and groups[-1]["mode"] == "menu"):
            groups[-1]["codes"].extend(row["codes"])
            groups[-1]["lines"].append(row["line"])
        else:
            mode = ("menu" if "menu" in row["markers"] else
                    "review" if kind in continuation else kind)
            groups.append({"mode": mode, "lines": [row["line"]], "codes": list(row["codes"]), "cu": row["cu"]})
    return groups


def parse_hit(source):
    """Only read names under academic table cells. Degree-level counts are not inferred from subtotals."""
    rows, plans, subtotals, status = [], [], [], []
    plan, term, year = None, None, None
    table_started = False
    line = 0
    for n, tag, *args in source["fields"]:
        require(type(n) is int and n > line, "index line order")
        line = n
        if tag == "admissions_paused":
            status.append(tag)
        elif tag == "start":
            if term:
                plan["fragments"].append(term)
            table_started = True
            plan = {"line": n, "attendance": args[0], "terms": [], "fragments": [], "cu": None}
            plans.append(plan)
            year, term = None, None
        elif tag == "subtotal":
            subtotals.append([n, args[0]])
        elif tag == "row":
            kind, labels, cu, flags, part = args
            require(all(LABEL.fullmatch(c) for c in labels) and set(flags) <= FLAGS.keys() | {"range"}, "row labels")
            item = {"line": n, "kind": kind, "codes": labels, "cu": cu, "markers": flags, "part": part}
            if term:
                term["items"].append(item)
            elif not table_started and labels:
                rows.append(item)
        elif not plan:
            continue
        elif tag == "year":
            require(type(args[0]) is int and 1 <= args[0] <= len(YEARS), "year")
            year = args[0]
        elif tag == "term":
            if term:
                plan["fragments"].append(term)
            term = {"line": n, "year": year, "season": args[0], "items": [], "cu": None}
        elif tag == "total" and term:
            term["bundles"] = bundles(term["items"])
            term.update({"cu": args[0], "total_line": n, "balance": check_sum(term["bundles"], args[0])})
            target = "terms" if term["items"] and term["cu"] else "fragments"
            plan[target].append(term)
            term = None
        elif tag == "end":
            plan.update({"cu": args[0], "total_line": n})
            if term:
                plan["fragments"].append(term)
            plan, term = None, None
    if term:
        plan["fragments"].append(term)
    for p in plans:
        terms = p["terms"]
        items = [r for t in terms for r in t["items"]]
        p["balance"] = check_sum(terms, p["cu"])
        p["kind"] = ("fragment" if not terms else "coded" if any(r["codes"] for r in items) else
                     "load_only" if all(r["kind"] in {"load", "part_load", "part_detail"} for r in items)
                     else "categories")
        p["years_with_codes"] = sorted({t["year"] for t in terms if t["year"] is not None
                                        and any(r["codes"] for r in t["items"])})
        p["verified_cu"] = bool(terms and p["balance"] == "exact" and not p["fragments"]
                               and all(t["balance"] == "exact" for t in terms))
        p["ordered_eight"] = [(t["year"], t["season"]) for t in terms] == [
            (y, s) for y in range(1, 5) for s in ("fall", "spring")]
        p["repeated_term_label"] = any(t["year"] and sum(
            (s["year"], s["season"]) == (t["year"], t["season"]) for s in terms) > 1 for t in terms)
    return {"rules": rows, "subtotals": subtotals, "status": sorted(set(status)), "plans": plans}
