"""Credit consistency checks and conservative curriculum options without enrollment assumptions."""
from __future__ import annotations

from itertools import product

from ...verify import require
from .policy import INSTRUMENTAL, CHORAL, DUAL

PAIR = {"Music Education 341", "Music Education 342"}


def total(rows):
    return [sum(x[j] for x in rows) for j in (0, 1)]


def relation(a, b):
    if a == b:
        return "equal"
    return "overlap" if max(a[0], b[0]) <= min(a[1], b[1]) else "disjoint"


def cases(plan):
    """Apply two explicit dependencies across the whole grid, preserving every source row."""
    cells = [x for t in plan["terms"] for x in t["items"]]
    pair = {x["line"]: x["codes"][0] for x in cells if x.get("exclusive")}
    violin = [x["line"] for x in cells if x.get("if_required")]
    require(len(violin) <= 1, "inspect distinct instrument conditions")
    require(len(pair) == (2 if plan["id"] in INSTRUMENTAL else 0), "exclusion condition")
    for selected, include in product(sorted(pair) or [None], [True, False] if violin else [None]):
        omitted = (set(pair)-{selected}) | (set(violin) if include is False else set())
        yield {"music_ed": pair.get(selected), "violin_460_required": include, "omit": sorted(omitted)}


def per_term(term, case):
    """Enumerate explicit branches; unknown subjects and unresolved slash relations stay open."""
    cells = [x for x in term["items"] if x["line"] not in case["omit"]]
    branches = [range(len(x.get("branches", [None]))) for x in cells]
    for choice in product(*branches):
        codes, unresolved, conditions = [], [], []
        for slot, i in zip(cells, choice):
            if slot["kind"] == "named":
                codes.extend(slot["codes"])
            elif slot["kind"] == "options" and i != slot.get("slash_in_branch") and slot["branches"][i]:
                codes.extend(slot["branches"][i])
            else:
                unresolved.append(slot["line"])
            if "percussion_branch" in slot:
                conditions.append("percussion" if i == slot["percussion_branch"] else "standard_jazz_branch")
            if i == slot.get("placement_branch"):
                conditions.append("placement")
        yield {"codes": codes, "unresolved_lines": unresolved, "conditions": sorted(set(conditions)),
               "units_envelope": total([x["units"] for x in cells]), "indices": list(choice)}


def term_checks(plan, case):
    rows = []
    for t in plan["terms"]:
        slots = [x for x in t["items"] if x["line"] not in case["omit"]]
        envelope = total([x["units"] for x in slots])
        rows.append({"line": t["line"], "item_sum": envelope, "stated": t["stated_units"],
                     "relation": relation(envelope, t["stated_units"])})
    return rows


def verify_teacher(plan, cells):
    pair = {x["codes"][0]: x["units"] for x in cells if x["codes"] and x["codes"][0] in PAIR}
    require(set(pair) == PAIR, "teacher methods pair")
    rules = [r["choices"] for r in plan["rules"] if r.get("exclusive")]
    require(rules == ([pair] if plan["id"] in INSTRUMENTAL else []), "instrumental choice")
    final = plan["terms"][-1]
    last_codes = [code for x in final["items"] for code in x["codes"]]
    require(last_codes.count("Music Education 495") == last_codes.count("Music Education 496") == 1,
            "student teaching and seminar")
    reference = {x["codes"][0]: x.get("units") for x in plan["references"]
                 if len(x["codes"]) == 1 and x["codes"][0] in PAIR}
    return {"teaching_term": [final["year"], final["season"]], "preconditions_need_external_verification": True,
            "methods_anomalies": {k: [reference[k], v] for k, v in pair.items() if k in reference and reference[k] != v}}


def audit(plan):
    key = plan["id"]
    terms = plan["terms"]
    cells = [x for t in terms for x in t["items"]]
    seq = [(1+i//2, ("fall", "winter")[i % 2]) for i in range(len(terms))]
    require(seq == [(t["year"], t["season"]) for t in terms], "calendar")
    require(len(terms) in ((9, 10) if key in DUAL else (8,)), "term count")
    lines = [n for t in terms for n in [t["line"], *(x["line"] for x in t["items"])]]
    require(sorted(set(lines)) == lines and all(t["items"] for t in terms), "empty or repeated slot")
    require(all(0 <= x["units"][0] <= x["units"][1] for x in cells), "credit intervals")
    require(all(x["codes"] == sum(x["branches"], []) for x in cells if x["kind"] == "options"),
            "branch code lost")
    fixed = [x["line"] for x in cells if x.get("term_required")]
    require(len(fixed) == (21 if key == "t234" else 0), "bold requirements")
    teacher = verify_teacher(plan, cells) if key in INSTRUMENTAL | CHORAL else None
    original = term_checks(plan, {"omit": []})
    scenarios = []
    for case in cases(plan):
        tests = term_checks(plan, case)
        units = total([row["item_sum"] for row in tests])
        scenarios.append({**case, "sum": units, "below_degree_min_even_at_max": units[1] < plan["minimum"],
                          "disjoint": [row["line"] for row in tests if row["relation"] == "disjoint"]})
    return {"id": key, "minimum": plan["minimum"], "terms": original,
            "published_term_total": total([t["stated_units"] for t in terms]), "scenarios": scenarios,
            "teacher": teacher, "fixed_lines": fixed}
