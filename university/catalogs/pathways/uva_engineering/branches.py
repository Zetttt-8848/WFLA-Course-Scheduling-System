"""Finite scheduling alternatives. No assignment of actual courses, classes, students or capacities."""
from __future__ import annotations

from copy import deepcopy
from itertools import combinations, product

from ...verify import require


def bscs_math(requirements):
    """Two options beyond APMA 3100. Equivalences require external approval."""
    apma = requirements["cs"]["apma"]
    excluded = set(apma["mutually_exclusive"])
    for pair in combinations(sorted(apma["options"]), apma["select"]):
        if not excluded.issubset(pair):
            yield {**apma["required"], **{c: apma["options"][c] for c in pair}}


def course_options(plan):
    """Tie both capstone semesters to the same sequence. Preserve bundled laboratories."""
    require(plan["basis"] in {"ordinal_only", "year_season"}, "use separate split-core or transfer logic")
    variables = {}
    for t in plan["terms"]:
        for s in t["items"]:
            if len(s["choices"]) > 1:
                key = s.get("linked_choice", (t["ordinal"], s["slot"]))
                count = len(s["choices"])
                require(variables.setdefault(key, count) == count, "inconsistent linked choices")
    for branch in product(*(range(n) for n in variables.values())):
        selected = dict(zip(variables, branch, strict=True))
        output = deepcopy(plan)
        for t in output["terms"]:
            for s in t["items"]:
                key = s.get("linked_choice", (t["ordinal"], s["slot"]))
                idx = selected.get(key, 0)
                s["selected"] = s["choices"][idx] if s["choices"] else []
                s["selected_units"] = None if idx and s.get("alternative_units_unstated") else s["units"]
        yield output


def split_core_options(plan, rules, *, delay_probability=False):
    """Modeled BME splits assuming left=fall, right=spring, and difference of at most one course.

    Use the calculus note conservatively. Spring must include both designated courses. Moving
    probability is an exception scenario, not the default. No prerequisite inference.
    """
    require(plan["key"] == "bme", "not a BME diagram")
    note = rules["bme"]["calculus"]
    groups = {(t["year"], t["physical_column"]): t["items"] for t in plan["terms"]}
    left = groups[2, "left"]
    require(any(note["if"]["course"] in s["codes"] for s in left), "requires fall calculus")
    years = (2, 3)
    options = []
    for y in years:
        shared = groups[y, "both"]
        variants = []
        for count in range(len(shared)+1):
            if abs(2*count-len(shared)) > 1:
                continue
            for items in combinations(shared, count):
                if y == 2 and any(s["codes"][0] not in note["fall_options"] for s in items):
                    continue
                variants.append(([s for s in items], [s for s in shared if s not in items]))
        options.append(variants)
    for allocation in product(*options):
        columns = {k: list(v) for k, v in groups.items() if k[1] != "both"}
        for y, (a, b) in zip(years, allocation, strict=True):
            columns[y, "left"].extend(a)
            columns[y, "right"].extend(b)
        if delay_probability:
            item = next(s for s in columns[2, "right"] if "if_necessary" in s)
            columns[2, "right"].remove(item)
            columns[3, "left"].append(item)
        loads = []
        for (y, pos), cells in sorted(columns.items()):
            loads.append({"year": y, "assumed_season": "fall" if pos == "left" else "spring",
                          "derived_units": sum(s["units"][0] for s in cells),
                          "source_rows": [s["lines"][0] for s in cells]})
        yield {"status": "modeled_split_not_published", "delay_probability": delay_probability, "loads": loads}


def mse_transfer_options(plan):
    """The original transfer timetable repeats the same elective as a conditional placeholder."""
    require(plan["key"] == "mse" and plan["route"] == "transfer", "requires transfer plan")
    shared = sorted({s["shared_slot"] for t in plan["terms"] for s in t["items"] if "shared_slot" in s})
    require(len(shared) == 2, "transfer options")
    for phases in product(("initial", "if_deferred"), repeat=2):
        chosen = dict(zip(shared, phases, strict=True))
        terms = deepcopy(plan["terms"])
        for t in terms:
            t["items"] = [s for s in t["items"] if "shared_slot" not in s or chosen[s["shared_slot"]] == s["phase"]]
            t["source_header_units"] = t.pop("printed_units")
            t["derived_units"] = None
        yield {"chosen": chosen, "terms": terms}


def mse_screen(terms, requirements, *, known_prior=()):
    """Partial check of exact MSE core codes on the 2023 guide, not present availability.

    Missing prerequisites remain unresolved. Unknown status is kept for permission,
    equivalency and unobserved prior study. Explicit placement errors are separate.
    """
    rotation = requirements["mse"]["prior_guide"]["rotation"]
    prior = set(known_prior)
    events = []
    for t in sorted(terms, key=lambda a: a["ordinal"]):
        current = {s["codes"][0] for s in t["items"] if s["kind"] == "course"}
        current.update(c for s in t["items"] if s["kind"] == "bundle" for c in s["codes"])
        for label in sorted(current):
            rule = rotation.get(label)
            if not rule:
                continue
            failures, unresolved = [], []
            if "varies" in rule["seasons"]:
                unresolved.append("variable_season")
            elif t["season"] not in rule["seasons"]:
                failures.append("season_outside_guide")
            if rule["review_logic"]:
                unresolved.append("interpretation")
            if rule["before_any"] and prior.isdisjoint(rule["before_any"]):
                if current.intersection(rule["before_any"]) and len(rule["before_any"]) == 1:
                    failures.append("prior_in_same_term")
                else:
                    unresolved.append("prerequisite_or_approval")
            pool = current | prior if rule["prior_allowed"] else current
            if not set(rule["concurrent"]).issubset(pool):
                unresolved.append("concurrent_or_external")
            events.append({"semester": t["ordinal"], "code": label,
                           "failures": failures, "unresolved": unresolved})
        prior.update(current)
    return events
