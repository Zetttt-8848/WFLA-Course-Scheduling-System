"""Partial policy evidence. These rules never certify a degree, seat, or exception."""
from .sources import ACCESSED, EDITION, SCHOOL, page_url
from ...verify import require

HANDBOOK = ("https://handbook.college.harvard.edu/sites/g/files/omnuum5551/files/"
            "2026-11/2026-2027%20Harvard%20College%20Student%20Handbook.pdf")
FAS = "https://registrar.fas.harvard.edu/cross-registration-mit"
MIT = ("https://registrar.mit.edu/registration-academics/registration-information/"
       "cross-registration/harvard/instructions-harvard")

# Section locators because the handbook pagination is distinct from Fields.
COLLEGE = {
    "source": HANDBOOK, "term": EDITION, "accessed": ACCESSED,
    "concentrations": {
        "locator": ["Joint Concentrations", "Double Concentrations"],
        "default_edition": "year_plan_of_study_approved",
        "later_requirements": "department_permission",
        "declaration_ordinary": [2, "fall"],
        "declaration_out_of_sequence": {"enrollment_term": 3, "weeks_before_end_of_classes": 2},
        "joint": {"requires_both": True, "primary_fields": 1, "thesis": "interdisciplinary",
                  "thesis_tutorial_fields": 1},
        "double": {"separate_review": True, "max_shared_credits": 8,
                   "no_substantial_overlap": True, "max_honors_fields": 1, "SB": False,
                   "honors_designation": [2, "spring", "before_fall_registration_deadline"]},
        "joint_plus_double": False,
    },
    "overlap": {
        "locator": "Simultaneous Enrollment", "default": "prohibited",
        "includes": ["lectures", "discussion_sections", "labs"],
        "possible_exceptions": ["EPC_course_waiver_with_conditions",
                                "senior_needs_both_no_later_opportunity_and_board_approval"],
    },
    "mit_outgoing": {
        "locator": "Cross-Registration", "host": "mit.edu",
        "first_year_interest_statement": True, "previous_record": "satisfactory_or_dean_exception",
        "local_minimum_per_term": {"school": "FAS", "courses": 1, "credits_per_course": 4},
        "earlier_deadline": True, "january_term": False, "remote_credit": False,
        "degree_min_credits": 128, "limited_cross_registration_total": False,
        "divisional_distribution": False, "letter_graded_credit_requirement": False,
        "passing_grade_in_gpa": False, "failing_grade_in_gpa": True,
        "coursework_due": "FAS_exams_end_unless_board_extension",
    },
}
APPLICATION = {
    "source": FAS, "term": None, "accessed": ACCESSED, "home": SCHOOL, "host": "mit.edu",
    "locator": ["How to Enroll in an MIT Course", "Credits"],
    "mit_instructor_approval": True, "concentration_credit_department_petition": True,
    "due_monday_ordinal": 5, "retroactive_undeclared_residence_term": 4,
}
HOST = {
    "source": MIT, "accessed": ACCESSED, "term": "Spring 2027", "opens": "2027-01-19",
    "locator": "Instructions for Harvard students", "terms": ["fall", "spring"],
    "excluded": ["Harvard Extension", "Harvard Summer Schools", "MIT UROP"],
    "earlier_deadline": True,
}

# Field-level statements only, keyed to the printed page of the rule.
JOINT = {
    29: "no", 68: "either_role_shared_thesis", 85: "no", 123: "either_role",
    140: "primary_except_creative_senior_project", 169: "no", 172: "no",
    215: "began_2018_19", 237: "ordinarily_no", 269: "no_joint_or_double",
}
MIT_RULES = {
    32: "AFVS_outside_course_notify_department",
    40: "AB_prior_petition_comparable_technical_level",
    83: "economics_one_department_approved_MIT_or_alternative_external_option",
    88: "SB_prior_petition_comparable_engineering_level",
    94: "AB_prior_petition_comparable_level",
    97: "SB_prior_petition_comparable_engineering_level",
    105: "SESS_track_prior_petition",
    115: "AB_prior_petition_comparable_technical_level",
    189: "mechanical_or_materials_advanced_prior_petition",
    273: "statistics_substitutions",
    274: "statistics_elective_list",
}

# Page 274 also uses CS 181. Keep that different label visible.
SUBSTITUTES = [
    (273, "COMPSCI 50", ["6.1000", "6.1010", "6.1020"]),
    (273, "COMPSCI 1810", ["6.390", "6.790"]),
    (273, "STAT 123", ["15.4371"]),
    (274, "CS 181", ["6.390"]),
    (274, "COMPSCI 1810", ["6.790"]),
    (274, "STAT 123", ["15.4371"]),
]

# A small set of explicitly directional rules, independent of the lists.
CONDITIONS = {
    36: [{"type": "no_order", "codes": ["ASTRON 16", "ASTRON 17"]}],
    61: [{"type": "grade_min", "code": "COMPLIT 97", "min": "B-"},
         {"type": "before", "all": ["COMPLIT 98A", "COMPLIT 98B"], "grade": "SAT",
          "next": ["COMPLIT 99A", "COMPLIT 99B"], "exception": "approved_junior_substitution",
          "petition_due": [2, "second_term_end"]}],
    65: [{"type": "core_count", "n": 9, "multiple_tags_per_course": True},
         {"type": "math_grade_mode", "mode": "letter"}],
    82: [{"type": "intro_skip", "codes": ["ECON 10A", "ECON 10B"],
          "placement_review": True, "replacement_economics_electives_per_skipped_term": 1},
         {"type": "math_skip", "code": "MATH 1A", "placement_review": True, "replacement": 0}],
    105: [{"type": "no_course_count_reduction", "track": "SESS"}],
    159: [{"type": "before", "all": ["HAA 96A"], "next": ["HAA 96B"],
           "scope": "Architecture Studies joint"}],
    228: [{"type": "grade_min", "code": "PSY 1900", "min": "C-", "scope": "General"},
          {"type": "at_most", "n": 1, "codes": ["NEURO 80", "MCB 81"], "scope": "General foundation"}],
    231: [{"type": "grade_min", "code": "PSY 1900", "min": "C-", "scope": "Cognitive Science"}],
    233: [{"type": "grade_min", "code": "PSY 1900", "min": "C-", "scope": "CNEP"}],
    252: [{"type": "before", "all": ["SLAVIC 99A"], "grade": "satisfactory", "next": ["SLAVIC 99B"]}],
    273: [{"type": "substitute", "target": f"STAT {a}", "option": f"STAT {b}"}
          for a, b in ((110, 210), (111, 211), (139, 244))],
}


def mit_options():
    """Crosswalk by literal MIT subject ID. No inferred trailing zeros or seat status."""
    from ...requirements import mit as catalog
    from ....observations import mit as timetable

    requested = sorted({s for _, _, group in SUBSTITUTES for s in group})
    courses = {c["id"]: c for c in catalog.read_subjects() if c["id"] in requested}
    offerings = {c["course"]: c for c in timetable.courses() if c["course"] in requested}
    for code in requested:
        cites = [{"target": target, "url": page_url(p)} for p, target, group in SUBSTITUTES if code in group]
        course, offering = courses.get(code), offerings.get(code)
        if offering:
            require(course and course["unit_parts"] == offering["units"], "MIT unit mismatch")
        yield {"mit": code, "statistics": cites, "catalog_ug": course,
               "fall_2026_ug": offering, "host_timetable_url": timetable.PDF,
               "host_catalog_url": catalog.SUBJECTS + code.partition(".")[0] + "/",
               "access": "requires_approval", "seats": None, "harvard_credits": None}


def policy_holds(*, joint=False, double=False, degree="AB", shared_credits=0, honors_fields=1):
    """Only identify explicit College-level blockers. Empty result is not an approval."""
    require(type(joint) is bool and type(double) is bool and degree in {"AB", "SB"}, "invalid field modes")
    require(all(type(v) is int and v >= 0 for v in (shared_credits, honors_fields)), "invalid count")
    rule = COLLEGE["concentrations"]["double"]
    holds = []
    if joint and double:
        holds.append("joint_plus_double")
    if double:
        if degree == "SB":
            holds.append("SB_double")
        if shared_credits > rule["max_shared_credits"]:
            holds.append("shared_credit_limit")
        if honors_fields > rule["max_honors_fields"]:
            holds.append("honors_limit")
    return holds
