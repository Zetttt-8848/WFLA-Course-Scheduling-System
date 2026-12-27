"""Option and subtotal checks for current CMU four-year grids."""
from __future__ import annotations

from itertools import product
from math import prod

from ...verify import require


def term_options(t):
    """One option per explicit choice, plus the source positions of all unresolved slots."""
    groups = [x["codes"] for x in t["items"] if x["codes"]]
    gaps = [x["rows"] for x in t["items"] if not x["codes"]]
    for codes in product(*groups):
        yield {"codes": list(codes), "unresolved_rows": gaps}


def audit(plan):
    seq = [(t["year"], t["season"]) for t in plan["terms"]]
    require(seq == [(y, s) for y in range(1, 5) for s in ("fall", "spring")], "year or term drift")
    result = {"id": plan["id"], "terms": []}
    for t in plan["terms"]:
        slots = t["items"]
        rows = [r for x in slots for r in x["rows"]]
        require(slots and rows == sorted(set(rows)), "repeated grid position")
        for slot in slots:
            codes = slot["codes"]
            require(len(codes) == len(set(codes)), "duplicate option")
            require(slot["kind"] == ("one_of" if len(codes) > 1 else "single" if codes else "category"),
                    "slot kind")
        units = [x["units"] for x in slots]
        require(all((v is not None) == ("minimum" in plan) for v in units), "unexpected slot units")
        subtotal = sum(units) if "minimum" in plan else None
        if t["subtotal"] is not None:
            require(subtotal == t["subtotal"], "published footer mismatch")
        options = list(term_options(t))
        require(len(options) == prod(len(x["codes"]) or 1 for x in slots), "choice count")
        result["terms"].append({"table": t["table"], "column": t.get("column"), "year": t["year"],
                                "season": t["season"], "slots": len(slots), "stated": t["stated"],
                                "listed_sum": subtotal, "footer": t["subtotal"],
                                "choices_for_explicit_slots": len(options),
                                "positions_open": len(options[0]["unresolved_rows"])})
    if "minimum" in plan:
        result["degree_comparison"] = {"minimum": plan["minimum"], "categories": sum(plan["buckets"].values()),
                                       "headings": sum(q["stated"] for q in result["terms"]),
                                       "listed_sum": sum(q["listed_sum"] for q in result["terms"])}
    return result


def statistics_order(plan):
    """Check only the temporal prerequisites evidenced in the catalog. Grades remain unknown."""
    when = {c: index for index, t in enumerate(plan["terms"], 1) for x in t["items"]
            if x["kind"] == "single" for c in x["codes"]}
    topics = [i for i, t in enumerate(plan["terms"], 1) for s in t["items"] if s.get("area") == "special_topics"]
    return {"id": plan["id"], "slot_numbers": when, "special_topics_positions": topics,
            "linear_algebra_before_401": when["21-240"] < when["36-401"],
            "401_no_later_than_topics": all(when["36-401"] <= i for i in topics),
            "200_by_first_year": when["36-200"] <= 2, "grades_verified": False}
