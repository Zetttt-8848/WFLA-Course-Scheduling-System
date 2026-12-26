"""Carefully scoped policy fragments. The 2026 catalog does not imply current term availability."""
from itertools import product

from .source import MAJORS, REVIEW
from ...verify import require

REGISTRAR = "https://registrar.ucla.edu/faculty-staff/courses-and-programs/major-and-minor-codes/undergraduate-majors-and-premajors"
ANNOUNCE = "https://registrar.ucla.edu/announcements"
EEB = "https://www.eeb.ucla.edu/undergraduate/ecology-evolutionary-biology-major/"
LING = "https://linguistics.ucla.edu/undergraduate/majors-and-minors/"
PUBLIC_CHECKS = {
    "accessed": REVIEW, "method": "public_index_review", "source_bytes_sha256": None,
    "registrar": {"url": REGISTRAR, "heading_line": 89, "statuses": {
        "0222": [147, "Active"], "0207": [148, "2026 Summer"], "0122": [153, "2026 Fall"],
        "0708": [154, "Active"], "0510": [213, "Active"], "0789": [259, "Active"], "00J5": [260, "Active"]}},
    "additional_degrees": [
        {"url": "https://www.tft.ucla.edu/programs/theater-ba/", "lines": [158, 208], "catalog_code": "0902"},
        {"url": "https://www.wacd.ucla.edu/programs/undergraduate/wac", "lines": [27, 34], "catalog_code": "0932"}],
    "design": {"url": ANNOUNCE, "lines": [103, 105], "from": "Fall 2026",
               "new_degrees": ["Design", "Games", "Computational Art"]},
    "biology": {"old_code": "0122", "new_code": "0708", "name_effective_conflict": [
        {"url": EEB, "lines": [16, 17], "from": "Fall 2026"},
        {"url": ANNOUNCE, "lines": [86, 88], "from": "Winter 2027"}]},
    "linguistics": {"url": LING, "lines": [11, 12, 25, 79, 80, 81], "from": "Fall 2023",
                    "linguistics_gpa_min": 2.0, "before_upper_division": "Linguistics 20",
                    "minimum_letter_grade": "C", "code_conflict": ["0510", "051D"]},
}

# The department's Fall 2026–present version stands alone. Never substitute the discontinued degree page.
BIOLOGY = {
    "source": EEB, "lines": [16, 40], "edition": "Fall 2026 onward, department wording", "name_conflict": True,
    "chemistry": [["CHEM 14A", "CHEM 14B", "CHEM 14BL", "CHEM 14C", "CHEM 14D"],
                  ["CHEM 20A", "CHEM 20B", "CHEM 20L", "CHEM 30A", "CHEM 30AL", "CHEM 30B"]],
    "life_sciences": ["LS 7A", "LS 7B", "LS 7C", "LS 23L"],
    "mathematics": [["LS 30A", "LS 30B"], ["MATH 3A", "MATH 3B", "MATH 3C"],
                    ["MATH 31A", "MATH 31B", "MATH 32A"]],
    "statistics": ["STATS 13", "LS 40"],
    "physics": [["PHYSICS 5A", "PHYSICS 5B", "PHYSICS 5C"],
                ["PHYSICS 1A", "PHYSICS 1B", "PHYSICS 1C", "PHYSICS 4AL", "PHYSICS 4BL"]],
    "upper_course_counts": {"morphology_systematics": 1, "physiology": 1, "ecology_behavior_evolution": 3,
                            "electives": 2, "culminating_experience": None},
    "transfer_exception_review": {"line": 31, "admitted_eeb_transfer_only": True,
                                  "system": "semester_community_college", "equivalent": ["MATH 31A", "MATH 31B"],
                                  "waives": "MATH 32A"},
}
CS = {
    "slug": "COMPUTERSCIENCEBS", "source": MAJORS + "COMPUTERSCIENCEBS",
    "locator": {"preparation": "1", "upper": "2", "conditions": "enrollment_rules[1]"},
    "preparation_courses": 17, "core_courses": 5,
    "selection_nodes": {"preparation": ["1.1", "1.2"], "upper": ["2.1", "2.2", "2.4"]},
    "electives": {"min_courses": 7, "min_units": 28, "range": ["COM SCI 100", "COM SCI CM187"],
                  "exclude": ["COM SCI M148", "EC ENGR M148"], "com_sci_188_max_units": 8,
                  "petition_possible_any": ["COM SCI 194", "COM SCI 199"], "petition_units": 4},
    "capstone_any": ["COM SCI 130", "COM SCI 152B"], "no_capstone_elective_double_count": True,
    "at_least_one": ["COM SCI 130", "COM SCI 132"],
    "science_technology": {"min_courses": 3, "min_units": 12, "approved_list": True, "no_double_count": True},
    "breadth": {"units": 12, "approved_list": True},
    "pair_credit_exclusion": {"pair": ["COM SCI 170A", "EC ENGR 133A"],
                              "exception_at_least_one_in": ["technical_breadth", "science_technology"]},
    "multiple_listing_example": ["COM SCI M151B", "EC ENGR M116C"],
}
ECON = {
    "slug": "ECONOMICSBA", "source": MAJORS + "ECONOMICSBA",
    "locator": {"preparation": "2", "upper": "3", "entry": "entry_to_the_major[2,3]",
                "conditions": "enrollment_rules[1,3]"},
    "admission": {"regular_ucla_term_units": 12, "min_such_terms": 1, "deadline_regular_quarter": 8,
                  "all_preparation_grades_on_audit": True, "preparation_letter_grade_min": "C",
                  "preparation_gpa_min": 2.5, "prior_upper_major_gpa_min": 2.0,
                  "repeat_per_preparation_max": 1, "pre_major_econ_repeat_subjects_max": 2,
                  "before_fall_2023_preparation_repeat_subjects_max": 1, "exclude_pre_admission_repeats": True},
    "transfer": {"pre_major_required_any": ["Economics", "Business Economics"], "prior_units_trigger": 90,
                 "prior_courses_at_trigger": {"micro": 1, "macro": 1, "calculus_math_physical_science": 2},
                 "finish_preparation_by_enrolled_term": 3, "credit_approval_needed": True},
    "calculus_any": ["MATH 31A", "MATH 31AL"], "also": "MATH 31B",
    "upper_courses": 12, "letter_grade": True, "upper_major_gpa_min": 2.0, "listed_core_grade_min": "C-",
    "labs_required_if_offered_and_mandatory_corequisite": True,
    "electives": {"courses": 6, "min_units_each": 4, "grade_min": "D", "econ_range": [105, 199],
                  "management_list_max": 2, "at_most_one": ["MATH 174E", "STATS C183"],
                  "credit_exclusion": ["MGMT 130A", "ECON 106F"], "no_repeat_if_required": "ECON 109D",
                  "additional_approved_possible": True},
}


def biology_lower():
    """General lower-division combinations only. LS kept as written by the department."""
    b = BIOLOGY
    for chem, math, stat, phys in product(b["chemistry"], b["mathematics"], b["statistics"], b["physics"]):
        yield (*chem, *b["life_sciences"], *math, stat, *phys)


def _table(program, spec):
    from .tree import walk
    require(program["url"] == spec["source"] and program["slug"] == spec["slug"], "wrong plan")
    return {r["key"]: r for r in walk(program["root"])}


def codes(group):
    return [v[2] for v in sorted(group["labels"], key=lambda v: (v[1], v[0]))]


def cs_choices(program):
    """17 preparation labels plus seven upper labels. No claim that open electives have been satisfied."""
    from .tree import alternatives
    table = _table(program, CS)
    groups = CS["selection_nodes"]["preparation"] + CS["selection_nodes"]["upper"]
    require(codes(table["2.4"]) == CS["capstone_any"], "capstone drift")
    for intro, lab, probability, fifth, capstone in product(*(alternatives(table[k]) for k in groups)):
        prep = (*codes(table["1"]), *intro, *lab)
        upper = (*codes(table["2"]), *fifth, *probability, *capstone)
        require(len(prep) == 17 and len(upper) == 7 and len(set(prep+upper)) == 24, "CS group counts")
        yield {"preparation": list(prep), "upper": list(upper),
               "additional_at_least_one_of": [] if capstone[0] == "COM SCI 130" else list(CS["at_least_one"])}


def econ_choices(program):
    """Six preparation labels and six labeled upper positions. The other six electives are not expanded."""
    from .tree import alternatives
    table = _table(program, ECON)
    require(set(codes(table["2.1"])) == {*ECON["calculus_any"], ECON["also"]}, "calculus drift")
    for calculus, pair in product(ECON["calculus_any"], alternatives(table["3.1"])):
        prep = (*codes(table["2.2"]), calculus, ECON["also"])
        upper = (*codes(table["3"]), *pair)
        require(len(prep) == len(upper) == 6 and len(set(prep+upper)) == 12, "ECON group counts")
        yield {"preparation": list(prep), "upper": list(upper), "open_electives": 6}
