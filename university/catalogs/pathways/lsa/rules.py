"""Explicit LSA program fragments for catalog reconciliation and bounded comparisons."""
from itertools import combinations, product

from .index import ROOT
from ...verify import require

BIOLOGY = "https://lsa.umich.edu/biology/undergraduates/majors---minors.html"
PLANT = {
    "url": "https://lsa.umich.edu/content/dam/biology-assets/biology-documents/PLANTBIO-MAJOR.pdf#page=4",
    "as_of": "2025-10-01", "status_url": BIOLOGY, "discontinued_month": "2026-04",
    "scope": "archived_requirements_only",
    "major_credits_min": 30, "major_gpa_min": "2.0", "independent_research_max_credits": 3,
    "required_groups": [["BIO 230"], ["EEB 420", "EEB 436"], ["MCDB 321", "MCDB 430"]],
    "plant_electives": 2, "minimum_lab": 1, "required_and_elective_overlap": False,
    "research_lab_alternative": {"codes_as_printed": "EEB/MCDB 300 or 400", "plant_research_lab": True,
                                 "min_credits_in_one_term": 3},
}
BIO_ONE = {"url": BIOLOGY, "locator": "BBS Program Guide", "effective": "Fall 2026",
           "key": "biotechnologyandbioenvironmentalsciences", "new_to_lsa_index_comparison": True}
BGS = {
    "url": "https://lsa.umich.edu/advising/degrees-majors/bachelor-of-general-studies.html",
    "locator": "degree requirements and 60 upper-level credits FAQ", "kind": "degree_without_major",
    "degree_credits": 120, "min_graded": 90, "upper_min": 60, "upper_lsa_min": 40,
    "upper_nonlsa_max": 20, "counted_upper_max_per_subject": 20, "crosslist_assignments_per_course": 1,
    "upper_graded_required_from_elected_term": "Fall 2025", "gpa_min": "2.0", "upper_gpa_min": "2.0",
    "second_lsa_ba_or_bs_major": False,
}
CS = {
    "url": ROOT + "/computer-science-major.html", "scope": "LSA BS only",
    "windows": [
        {"effective": "Winter 2026", "through": "Fall 2026", "lines": [173, 195],
         "capstone_options": ["EECS 443", "approved_major_design_experience"],
         "math_examples": ["MATH 115", "MATH 116", "MATH 214", "MATH 215", "MATH 216"]},
        {"effective": "Winter 2027", "through": None, "lines": [150, 169],
         "capstone_options": ["EECS 443", "other_approved_capstone"],
         "math_examples": ["MATH 115", "MATH 116", "MATH 214", "MATH 215", "MATH 216", "EECS 245"]},
    ],
    "prerequisite_grade_floor": "C", "requirements_grade_floor": "C",
    "discrete_choice": ["EECS 203", "MATH 465", "MATH 565"], "retain_asterisk_on": ["MATH 465", "MATH 565"],
    "also_before_declaration": ["EECS 280"], "math_before_declaration_min": 1, "math_total": 2,
    "required_core": ["EECS 281", "EECS 370", "EECS 376"], "approved_probability_or_statistics": 1,
    "upper_level_min_credits": 26, "technical_elective_credits": 15,
    "capstone_counts_as_upper_technical_elective": False, "math_menu_exhaustive": False,
}
ECON = {
    "url": ROOT + "/economics-major.html", "scope": "LSA", "effective": "Winter 2026", "through": "Fall 2026",
    "locator": "Economics (Major) Winter 2026 - Fall 2026, Prerequisites through Residency",
    "declaration": {
        "before": ["ECON 101", "ECON 102"], "also_one_of": [
            "MATH 115", "ECON 210", "MATH 116", "MATH 121", "MATH 156", "MATH 185", "MATH 186",
            "MATH 205", "MATH 215", "MATH 276", "MATH 285", "MATH 295", "MATH 296"],
        "grade_floor": "C", "major_gpa_min": "2.0", "not_sufficient_alone": ["MATH 120"],
    },
    "credits_in_ap_note": {"ECON 101": 4, "ECON 102": 4, "ECON 101X": 2, "ECON 102X": 2},
    "ap_not_equivalent": {"ECON 101X": "ECON 101", "ECON 102X": "ECON 102"},
    "ap_micro_or_macro_scores": [4, 5], "total_major_min": 30,
    "theory_required": ["ECON 401", "ECON 402"], "theory_suggested_before": ["ECON 401", "ECON 402"],
    "suggested_core_completion_before": {"year": 3, "term": 2}, "core_grade_floor": "C-",
    "statistics": {"basic": ["DATASCI 101", "STATS 206", "STATS 250", "STATS 280"],
                   "intermediate": ["STATS 426", "ECON 451"], "advanced": ["ECON 453"]},
    "econometrics": {"basic": ["ECON 251"], "intermediate": ["ECON 452"], "advanced": ["ECON 454"]},
    "additional_prerequisites_observed": {"ECON 451": ["MATH 116"], "ECON 453": ["MATH 215", "MATH 217"]},
    "elective_credits": 15, "elective_levels": [300, 400],
    "elective_400_with_theory_prereq_min_credits": 9,
    "do_not_count_as_electives": [
        "ECON 401", "ECON 402", "STATS 206", "STATS 250", "STATS 280", "ECON 251",
        "ECON 451", "ECON 452", "ECON 453", "ECON 454"],
    "independent_study": {"codes": ["ECON 497", "ECON 498", "ECON 499"], "max_credits": 3,
                          "department_approval_for": ["ECON 499"]},
    "ann_arbor_required": ["ECON 401", "ECON 402"],
    "ann_arbor_400_with_theory_prereq_min_credits": 4,
    "outside_ann_arbor_advance_approval": True,
}


def cs_examples(effective, *, stage="declaration"):
    """Count combinations of labels actually printed in the specified edition. See advising footnotes."""
    windows = {r["effective"]: r for r in CS["windows"]}
    require(effective in windows, "select the actual effective term")
    require(stage in ("declaration", "all_prerequisites"), "unknown stage")
    n = CS["math_before_declaration_min"] if stage == "declaration" else CS["math_total"]
    for option, subset in product(CS["discrete_choice"], combinations(windows[effective]["math_examples"], n)):
        yield (option, *CS["also_before_declaration"], *subset)


def econ_method_pairs():
    """One statistics code and one econometrics code only. Unchecked for additional prerequisites."""
    for a, first in ECON["statistics"].items():
        for b, second in ECON["econometrics"].items():
            for x, y in product(first, second):
                yield {"statistics": x, "econometrics": y, "tiers": [a, b],
                       "observed_math_prerequisites": ECON["additional_prerequisites_observed"].get(x, []),
                       "status": "menu_only_not_registration_eligibility"}
