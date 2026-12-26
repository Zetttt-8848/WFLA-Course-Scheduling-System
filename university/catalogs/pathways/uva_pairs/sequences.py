"""Course-list joins. Treat years as distinct scenarios and all prior credits as assumptions."""
from __future__ import annotations

from collections import Counter

from ...verify import require
from ..uva_chemical import records as chemical
from .packing import PAIRED, roles


TERMS = ["2026_fall", "2027_spring"]


def concordance(rules, roster):
    course_rules = chemical.rules()["course_rules"]
    catalog = rules["catalog"]
    return {
        "catalog_differences_vs_department": [
            {"course": c, "catalog_line": catalog[c]["line"], "department_lines": req["lines"],
             "fields": [k for k in ("before", "co") if req[k] != catalog[c][k]]}
            for c, req in course_rules["web_undated"].items()
            if any(req[k] != catalog[c][k] for k in ("before", "co"))
        ],
        "by_term": {
            t: {code: dict(Counter(r["component"] for r in roster if r["course"] == code and r["term"] == t))
                for code in catalog}
            for t in TERMS
        }
    }


def paths(rules):
    core = rules["first_year"]
    require("APMA 1090" in {x["course"] for x in core["standard_fall_math_choose_one"]}, "math entry")
    for when in ("fall", "spring"):
        for cs in ("CS 1110", "CS 1112", "CS 1113"):
            require(cs in core["intro_programming"], "intro options")
            fall = ["APMA 1090", "CHEM 1410", "ENGR 1010"]
            spring = ["APMA 1110", "ENGR 1020", "PHYS 1425", "PHYS 1429", cs]
            (fall if when == "fall" else spring).append("CHEM 1411")
            yield {"id": "core_"+when+"_"+cs[-4:], "basis": "engineering_advising_with_assumed_spring",
                   "year": 1, "program_id": None, "lab_window": when, "cs": cs,
                   "assume": ["no_initial_credit", "first_year_engineering", "calc2_core_equivalence"]+
                             (["no_prior_programming"] if cs == "CS 1112" else []),
                   "omitted": ["HSS", "math_science_elective"], "terms": dict(zip(TERMS, [fall, spring], strict=True))}

    plan, = (x for x in chemical.load_paths() if x["route"] == "general")
    require(plan["document_date"] == "2023-11-17", "historical edition")
    core_set = set(chemical.rules()["web_progression"]["core"])
    named = core_set | {"STS 2600", "STS 4500", "STS 4600", "APMA 2130", "APMA 3110"}
    for year in (2, 3, 4):
        blocks = [t for t in plan["terms"] if t["year"] == year]
        require([x["season"] for x in blocks] == ["fall", "spring"], "same year, exact season")
        for variant in (["core", "expanded"] if year != 4 else ["core"]):
            chosen = named | ({"CHEM 2410", "ECE 2200", "CHEM 2420", "CHEM 2411", "CHEM 3410"}
                              if variant == "expanded" else set())
            terms, omitted, selected = {}, [], []
            for block, term in zip(blocks, TERMS, strict=True):
                courses = []
                for i in block["items"]:
                    options = [s for s in i["choices"] if set(s) <= chosen]
                    if not options:
                        omitted.append({"term": term, "slot": i["slot"], "category": i["category"],
                                        "labels": i["codes"]})
                        continue
                    require(len(options) == 1, "choose exactly one complete alternative")
                    courses.extend(options[0])
                    selected.append({"term": term, "slot": i["slot"], "codes": options[0]})
                terms[term] = courses
            yield {"id": f"chemical_y{year}_{variant}", "program_id": plan["program_id"],
                   "basis": "historical_season_crosswalk", "year": year, "template": plan["id"],
                   "url": plan["url"], "edition": plan["document_date"], "terms": terms, "slots": selected,
                   "omitted": omitted, "assume": ["engineering_ug", "eligible_prior_work", "normal_progression"]+
                   (["in_residence"] if year == 4 else [])}


def timing(path, rules):
    """Classify requirements without manufacturing a student's record or assuming a grade."""
    checks = []
    fall = set(path["terms"][TERMS[0]])
    for term, courses in path["terms"].items():
        previous = set() if term == TERMS[0] else fall
        for code in courses:
            rule = rules["catalog"].get(code)
            if rule is None:
                checks.append({"term": term, "course": code, "status": "outside_rule_sample"})
                continue
            for kind in ("before", "co"):
                for group in rule[kind]:
                    current = sorted(set(group) & set(courses))
                    prior = sorted(set(group) & previous)
                    if kind == "co" and current:
                        status = "same"
                    elif prior:
                        status = ("previous" if kind == "before" or "prior_or_same" in rule["conditions"]
                                  else "previous_check_coreq_policy")
                    elif kind == "before" and current:
                        status = "same_does_not_satisfy_before"
                    elif (code, kind) == ("PHYS 1425", "co") and "APMA 1110" in courses:
                        status = "math_equivalence_assumed"
                    else:
                        status = "outside_pair_verify_prior_or_waiver"
                    checks.append({"term": term, "course": code, "kind": kind, "one_of": group, "status": status})
            if rule["conditions"]:
                checks.append({"term": term, "course": code, "status": "other_conditions",
                               "conditions": rule["conditions"]})
    return checks


def scenario(path, term, minutes, association):
    courses = path["terms"][term]
    return {"term": term, "courses": courses, "break_minutes": minutes,
            "workshop": association if set(courses) & PAIRED else "not_applicable"}


def role_coverage(rules, roster):
    rows = []
    for term in TERMS:
        for code in rules["first_year"]["intro_programming"]:
            layers = []
            for _, part in roles([code]):
                classes = [r for r in roster if r["term"] == term and r["course"] == code and r["component"] == part]
                contact = sorted({tuple(sorted(m["minutes"] for m in r["meetings"]
                                               if not m["single_date"] for _ in m["days"])) for r in classes})
                layers.append({"component": part, "classes": len(classes), "weekly_pattern_minutes": list(map(list, contact))})
            rows.append({"course": code, "term": term, "components": layers})
    for cid in rules["first_year"]["CHEM 1410"]["verified_component_witnesses"]:
        row, = (r for r in roster if r["term"] == TERMS[0] and r["class_id"] == cid)
        require(row["course"] == "CHEM 1410", "SIS witness join")
    return rows
