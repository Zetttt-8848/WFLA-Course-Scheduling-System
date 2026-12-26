"""Reconstruct only explicitly labeled term groups. Never infer years by row number."""
from decimal import Decimal
import re

from ...verify import require
from .parse import MARKERS, COURSE, TRACKS


def bounds(value):
    if value in {None, "review"}:
        return None
    terms = [Decimal(x) for x in re.split(r"\||-", value)]
    return min(terms), max(terms)


def reconcile(items, expected):
    total = bounds(expected)
    parts = [bounds(row["hours"]) for row in items]
    if not total or not parts or None in parts:
        return "unknown"
    low, high = map(sum, zip(*parts))
    if low == high == total[0] == total[1]:
        return "exact"
    if high < total[0] or low > total[1]:
        return "disjoint"
    return "ranges_overlap"


def unpack(field):
    line, _, codes, kind, hours, marks = field
    require(set(marks) <= MARKERS.keys(), "row flags")
    require(all(COURSE.fullmatch(c) for c in codes), "course format")
    require(kind in {"open", "one", "or_marker", "and_marker", "continuation", "review"}, "relation")
    require(bool(codes) == (kind != "open") and (kind != "one" or len(codes) == 1), "label relation")
    return {"line": line, "codes": codes, "kind": kind, "hours": hours, "markers": marks}


def parse(fields):
    """Keep requirement rows and sample tables distinct. Partial terms remain auditable."""
    positions = [f[0] for f in fields]
    require(positions == sorted(set(positions)) and all(type(v) is int and v > 0 for v in positions), "source order")
    rules, plans = [], []
    plan, term, year = None, None, None
    marked = False
    # Search snippets before the first recognized heading may quote a sample.
    requirements = False

    def end_term():
        nonlocal term
        if term:
            term["balance"] = reconcile(term["items"], term["hours"])
            if term["items"] and term["hours"] is not None and (term["year"] is not None or plan["sample_heading"]):
                term["position"] = 1 + len(plan["terms"])
                plan["terms"].append(term)
            else:
                plan["fragments"].append(term)
            term = None

    def start_plan(line, marked):
        new = {"line": line, "sample_heading": marked, "hours": None,
               "fragments": [], "terms": [], "unplaced": []}
        plans.append(new)
        return new

    for field in fields:
        n, tag, *args = field
        if tag == "sample":
            end_term()
            marked = True
            plan, year, requirements = start_plan(n, True), None, False
        elif tag in {"stop", "requirements"}:
            end_term()
            marked = False
            plan, year, requirements = None, None, tag == "requirements"
        elif tag == "year":
            end_term()
            track = args[1] if len(args) == 2 else None
            require(track is None or track in TRACKS, "incorrect track")
            if not plan or (args[0] == 1 and year and plan["terms"]) or (
                    plan.get("track") and plan["track"] != track):
                plan = start_plan(n, marked)
            plan["track"] = track
            require(args[0] in range(1, 9), "year")
            year, requirements = args[0], False
        elif tag in {"semester", "extra"}:
            end_term()
            requirements = False
            if not plan:
                plan = start_plan(n, False)
            require(args[0] in (1, 2, 3, 4, 5, 6, "fall", "spring", "summer", None), "semester")
            term = {"line": n, "year": year, "semester": args[0], "items": [], "hours": None}
        elif tag == "total":
            if term:
                term.update(hours=args[0], total_line=n)
                end_term()
        elif tag == "end":
            end_term()
            year = None
        elif tag == "degree":
            end_term()
            if plan:
                plan.update(hours=args[0], hours_line=n)
                plan = None
            year, requirements = None, False
        elif tag in {"row", "catalog"}:
            row = unpack(field)
            if term:
                term["items"].append(row)
            elif plan:
                plan["unplaced"].append(row)
            elif (requirements or tag == "catalog") and row["codes"]:
                rules.append(row)
        elif tag != "subtotal":
            raise ValueError("unexpected table field")
    end_term()
    for p in plans:
        terms = p["terms"]
        sequence = [(t["year"], t["semester"]) for t in terms]
        p["regular_eight"] = sequence == [(y, s) for y in range(1, 5) for s in (1, 2)]
        p["balance"] = reconcile(terms, p["hours"])
        p["years_with_codes"] = sorted({t["year"] for t in terms if t["year"] is not None
                                        and any(r["codes"] for r in t["items"])})
        p["sample"] = bool(p["sample_heading"] and terms)
    return {"rules": rules, "plans": plans}
