"""Reviewed fields only. The URL keys are also row-level source joins."""

URL = {
    "overview": "https://course-info.cs.uchicago.edu/guavaE/undergrad/index.html",
    "calendar": "https://course-info.cs.uchicago.edu/",
    "sequence": "https://cs.uchicago.edu/academics/undergraduate/new-introductory-computer-science-sequence/",
    "degrees": "https://cs.uchicago.edu/academics/undergraduate/program-overview/",
    "catalog": "https://registrar.uchicago.edu/registration/course-catalogs/",
    "registration": "https://registrar.uchicago.edu/faculty-staff/catalog-schedule-production/schedule-of-classes/",
    "revision": "https://cs.uchicago.edu/academics/undergraduate/new-cs-major-requirements-in-ay-2024-25/",
    "areas": "https://course-info.cs.uchicago.edu/static/combined-designations.html",
    "waitlist": "https://cs.uchicago.edu/academics/cmsc-waitlist-info/",
    "faq": "https://cs.uchicago.edu/academics/undergraduate/cs-major-faq/",
    "honors": "https://cs.uchicago.edu/academics/undergraduate/revised-policy-for-honors-in-the-cs-major/",
    "data": "https://course-info.cs.uchicago.edu/data/course-data-26-27.js",
}
INTRO = ["CMSC 14100", "CMSC 14200", "CMSC 14300", "CMSC 14400"]
STARTS = {
    "CMSC 14100": ["placed:MATH 15100", "completed:MATH 13100", "consent"],
    **{b: ["completed:" + a, "placed:" + b] for a, b in zip(INTRO, INTRO[1:])},
}
POLICY = {
    "source_keys": ["revision", "faq", "areas", "honors", "data", "sequence", "waitlist", "degrees"],
    "scope": "CS subject count, excluding general education, partial only",
    "revision": {
        "effective": "AY 2024-25", "continuing_at_revision_may_keep_prior_catalog": True,
        "intro_sequence": INTRO,
        "BA": {"total": 14, "theory_ABC": [1, 1, 0], "electives": 8, "min_areas": 5,
               "max_areas_per_elective": 1, "specialization_designation": False},
        "BS": {"total": 15, "theory_ABC": [1, 1, 1], "core_systems": 1, "machine_learning_min": 1,
               "specialization_courses": 3, "free_electives": 3, "related_field_removed": True},
    },
    "faq": {"first_theory_suggested_latest": {"year": 3, "quarter": 1, "mandatory": False},
            "optional_if_placed_and_enrolled": {"any_of": ["CMSC 27200", "CMSC 27230"],
                                                "BA_theory_ABC": [0, 1, 1], "BS_theory_ABC": [0, 1, 2]}},
    "intro_2026_27": {"source": "data:prerequisites", "each_any_of": STARTS},
    "honors": {"matriculation_from": "AY 2026-27", "route": "approved_thesis", "major_gpa_min": 3.50,
               "exclude_from_major_gpa": INTRO[:3], "legacy_course_route_last_quarter": "Spring 2027"},
    "waitlist": {"MPCS_in_scope": False, "CMSC_1xx_2xx": "undergraduate", "CMSC_3xx": "graduate",
                 "ug_open_local_time": "09:00", "ug_open_day": "first_day_ug_add_drop",
                 "soft_priority_factors": ["seniority", "graduation_need"],
                 "cross_level_sections": "request_own_level_only"},
    "areas": {"edition": None, "specialization_groups": [
        "Computer Security and Privacy", "Computer Systems", "Data Science", "Human Computer Interaction",
        "Machine Learning", "Programming Languages", "Theory"],
        "additional_breadth_groups": ["Miscellaneous", "Software Engineering", "Quantum Computing",
                                      "Visual Computing", "Robotics"],
        "specialization_first_any_of": {"Computer Security and Privacy": ["CMSC 23200"],
                                        "Data Science": ["CMSC 21800"],
                                        "Human Computer Interaction": ["CMSC 20300", "CMSC 20310"]},
        "major_minor_at_most_one": ["CMSC 25500", "TTIC 31230"],
        "legacy_overlap_cautions": ["Computer Systems", "Programming Languages", "Theory"]},
    "approval": {"registration_live": None, "delivery": None, "student_access": None,
                 "institutional_partnership": None, "enrollment": None},
}
