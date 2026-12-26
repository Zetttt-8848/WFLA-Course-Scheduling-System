"""Reviewed subsets of 2026–27 degree clauses and a label-only comparison to planned offerings."""
from collections import Counter
from itertools import product

from ...model import BASE, read_json
from ...verify import require
from .announcement import AB, BSE, MENU, SCHOOL

COS_URL = MENU[AB] + "/computer-science"  # shared A.B. + B.S.E. page
ECO_URL = MENU[AB] + "/economics"
CS = {
    "source": COS_URL, "graded_departmental_min": 8,
    "common": {"lines": {AB: [87, 123], BSE: [180, 216]},
               "foundation": "COS 240", "foundation_before_end_year": 3,
               "electives": 3, "cos_levels": [300, 400], "excluded_level": 500,
               "approved_outside_max": 2, "core_pick_each": 1},
    "core": [
        {"group": "systems", "listed": [316, 375], "alternatives": [417, 418, 461]},
        {"group": "ai_ml", "listed": [324], "alternatives": [429, 435, 484]},
        {"group": "theory", "listed": [330, 423, 433, 445, 487], "alternatives": []},
        {"group": "breadth", "listed": [326, 333, 343, 426, 432, 436, 448], "alternatives": []},
    ],
    AB: {"lines": [79, 87, 133],
         "math_any": ["MAT 202", "MAT 204", "MAT 217", "EGR 154"],
         "intro_any": ["COS 126", "ECE 115"], "intro_advised_year": 1,
         "before_year_3_all": ["COS 217", "COS 226"],
         "junior_independent_terms": 1, "junior_independent_any": ["COS 397", "COS 398", "COS 399"],
         "senior_thesis": ["COS 498A", "COS 499A"], "extra_independent_elective_possible": True},
    BSE: {"lines": [172, 180, 227],
          "intro_by_end_year_1_any": ["COS 126", "ECE 115"], "engineering_progress_review": True,
          "by_end_year_2_fall_any": ["COS 217", "COS 226"],
          "independent_terms": 1, "independent_years_allowed": [3, 4]},
}
ECO = {
    "source": ECO_URL,
    "entrance": {"lines": [79, 80, 82], "by_end_year": 2, "grade_min_each": "C",
                 "required": ["ECO 100", "ECO 101"],
                 "statistics_any_bundle": [["ECO 202"], ["ORF 245"], ["POL 345", "POL 346"]],
                 "statistics_excluded": ["PSY 251", "SPI 200", "SOC 301"],
                 "statistics_post_entry_summer_exception_only": True,
                 "math_any": ["MAT 175", "ECO 201", "EGR 156", "MAT 201"]},
    "program": {"lines": [88, 90, 93, 94, 95], "departmental_graded": 8, "average_min": "C",
                "electives": 5, "core_by_end_year": 3,
                "core_pick_each": [["ECO 300", "ECO 310"], ["ECO 301", "ECO 311"], ["ECO 302", "ECO 312"]],
                "math_prerequisites": [
                    {"for": ["ECO 300", "ECO 301", "ECO 302"], "any": ["MAT 175", "ECO 201"]},
                    {"for": ["ECO 310", "ECO 311"], "any": ["MAT 201", "ECO 201"]},
                    {"for": ["ECO 312"], "review_grouping": True, "lines": [83, 94],
                     "advised_all_of_any": [["MAT 201", "ECO 201"], ["MAT 202"]]},
                ]},
    "outside_eight": {"lines": [88, 186], "year_3_due_months": {"ECO 396": 12, "ECO 398": 4},
                      "year_4_thesis": ["ECO 498", "ECO 499"], "year_4_comprehensive_exam": True},
}


def eco_entrance():
    """One entry per distinct published combination. No grade, timing or exceptions check."""
    entry = ECO["entrance"]
    for stat, math in product(entry["statistics_any_bundle"], entry["math_any"]):
        yield (*entry["required"], *stat, math)


def eco_core():
    """Independent of current math placement. Check the prerequisites separately."""
    yield from product(*ECO["program"]["core_pick_each"])


def cs_core(*, include_alternatives=True):
    """Ordered systems, AI/ML, theory, breadth. Pure label options only."""
    options = []
    for cat in CS["core"]:
        numbers = cat["listed"] + (cat["alternatives"] if include_alternatives else [])
        options.append([f"COS {n}" for n in numbers])
    yield from product(*options)


TERMS = ("Fall 2026", "Spring 2027")


def planned():
    directory = read_json(BASE / "pathways/departments/data.json")["schools"][SCHOOL]
    rows = [r for r in directory["offerings"] if r["audience"] == "undergraduate"]
    require(set(r["term"] for r in rows) == set(TERMS), "unrecognized CS term")
    return directory["sources"]["offerings"], rows


def cs_crosswalk(*, include_alternatives=True):
    """Enumerate all term placements by identity of planned code. No real events or student records."""
    _, rows = planned()
    matches = {t: {r["code"] for r in rows if r["term"] == t} for t in TERMS}
    for choice in cs_core(include_alternatives=include_alternatives):
        fits = [[t for t in TERMS if c in matches[t]] for c in choice]
        yield {"codes": choice, "missing": [c for c, opts in zip(choice, fits) if not opts],
               "placements": list(product(*fits))}


def comparison():
    source, rows = planned()
    out = {"source": source, "scope": "planned_undergraduate_label_intersection_only",
           "term_counts": dict(Counter(r["term"] for r in rows))}
    for include in (False, True):
        variants = list(cs_crosswalk(include_alternatives=include))
        counts = Counter()
        for v in variants:
            counts.update(position.count(TERMS[0]) for position in v["placements"])
        out["with_alternatives" if include else "listed_only"] = {
            "choices": len(variants),
            "all_four_in_announced_union": sum(bool(v["placements"]) for v in variants),
            "codes_missing_from_union": sorted({c for v in variants for c in v["missing"]}),
            "fall_only": counts[4], "spring_only": counts[0],
            "choices_with_two_each": sum(any(p.count(TERMS[0]) == 2 for p in v["placements"]) for v in variants),
            "placements_by_fall_count_0_to_4": [counts[k] for k in range(5)]}
    return out
