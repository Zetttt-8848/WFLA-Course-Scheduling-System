"""Structured, partial advising conditions. A menu does not establish eligibility or availability."""
from __future__ import annotations

from . import source
from ...verify import require

CULTURAL = ["EDHS 4310", "EDIS 3017", "EDIS 3060", "EDLF 3240", "EDLF 3460", "EDLF 3610", "EDLF 4610"]
SCIENCE = ["ASTR", "BIOL", "CHEM", "EVSC", "PHYS"]
SECONDARY = {
    "english": [139, "advanced_writing", "american_lit", "british_lit", "media_studies", "world_lit", "english_elective"],
    "mathematics": [146, "calculus_1_2_3", "probability_stats", "algebra", "linear_algebra", "geometry", "discrete_math"],
    "social_studies": [154, "US_history_1_2", "world_history_1_2", "US_government", "economics_prefer_micro",
                       "physical_and_cultural_geography"],
    "biology": [161, "biology_1_2_labs", "ecology", "botany", "zoology", "anatomy_physiology",
                "biochem_molecular_bio", "integrated_science"],
    "chemistry": [169, "chemistry_1_2_labs", "organic", "inorganic", "physical", "analytical", "biochem",
                  "integrated_science"],
    "earth_science": [178, "structural_geology_lab", "paleontology", "petrology", "oceanography", "meteorology",
                      "astronomy_space_science", "integrated_science"],
    "physics": [186, "physics_1_2_labs", "modern_physics", "integrated_science"],
}
YOUTH = {
    "applied_child_youth_development": [213, 228, 229],
    "education_culture_society": [231, 246, 247, 248],
    "policy_data_analysis": [250, 265, 266, 267],
    "program_design": [271, 288], "youth_mental_health": [290, 306, 307, 308],
}


def _codes(page, rows):
    return list(dict.fromkeys(code for i in rows for code in source.COURSE.findall(page[i])))


def data(pages):
    general = pages["admission"]
    require(CULTURAL == _codes(general, range(179, 186)) == _codes(general, range(231, 238)), "cultural courses")
    require("cannot study abroad" in general[238] and "third and fourth" in general[238], "abroad conditions")
    require("same course" in general[197] and "two different departments" in general[199], "distribution")
    require("135 hours" in pages["youth"][190] and "preapproved" in pages["youth"][190], "practice hours")
    require("two-course" in pages["youth"][177] and "final year" in pages["youth"][177], "capstone")
    require("co-requisite" in pages["secondary"][137], "course domains")
    areas = {}
    for field, (n, *labels) in SECONDARY.items():
        require(pages["secondary"][n].split("|")[0].strip().lower().replace(" ", "_") == field,
                "review content area")
        areas[field] = {"line": n, "topics": labels}
    return {
        "admission": {
            "url": source.URLS["admission"], "audience": "current_UVA_undergrads", "approval_lists_complete": False,
            "shared_crosswalk": {"lines": [154, 186], "for": ["speech", "kinesiology", "youth", "esl", "secondary", "special"],
                                 "math_natural_science_prefixes": SCIENCE+["MATH"],
                                 "data": {"prefix": "STAT", "option": "EDLF 2080"},
                                 "cultural_examples": CULTURAL},
            "early_elementary": {"lines": [188, 238], "for": ["early", "elementary"],
                                 "second_writing": "EDIS 2800", "distinct": ["mathematics", "data"],
                                 "mathematics": {"units": 3, "subjects": ["MATH", "STAT"],
                                                 "recommended": _codes(general, [195, 196])},
                                 "data": {"units": 3, "prefix": "STAT", "option": "EDLF 2080"},
                                 "natural_science": {"units": 6, "distinct_departments": 2, "options": SCIENCE},
                                 "humanities": {"units": 6, "courses": 2, "area": ["AIP", "humanities"]},
                                 "US_history": {"units": 3, "approval": True, "options": ["HIUS", "PLAP"]},
                                 "world_history": {"units": 3, "other_approved": True,
                                                   "subjects": ["HIAF", "HIEA", "HIEU", "HILA", "HIME", "HISA"]},
                                 "child_development": {"units": 3, "early": ["EDIS 3040"],
                                                       "elementary": _codes(general, [225, 226])},
                                 "nonwestern_cultural": {"units": 3, "examples": CULTURAL,
                                                         "study_abroad_while_enrolled": True}},
            "study_abroad_exclusion": {"for": list(source.TEACHING), "line": 238,
                                       "years": [3, 4], "seasons": ["fall", "spring"]}},
        "secondary": {"lines": [137, 190], "content_corequisites": areas, "before_admission_required": False,
                      "target_by_end_year": 3, "unlisted_prerequisites_possible": True},
        "esl": {"line": 130, "english_linguistics_course": True, "before_admission_required": False},
        "speech": {"lines": [144, 169], "general_education_units": 36,
                   "distribution": {"first_writing": 3, "second_writing": 3, "cultural": 3, "data": 3,
                                    "math_science": 9, "humanities": 6, "social": 9},
                   "math_science_includes": [["physical_science", "chemistry"], ["biology"]],
                   "social_includes": [["psychology", "sociology"]],
                   "major_units": {"core": 21, "special_min": 12, "developmental_min": 12}},
        "youth": {"entry_examples": {"lines": [131, 136], "codes": _codes(pages["youth"], range(132, 137)),
                                     "advised_minimum": 1, "completion_possible_starting_year": 3,
                                     "core_options": [["EDHS 1120"], ["EDLF 3170", "EDLF 3150"], ["EDLF 3000"]],
                                     "elective_example": "EDLF 2050"},
                  "major": {"lines": [161, 167], "major_requirement_number": 24, "elective_min_units": 12,
                            "elective_courses": 4},
                  "capstone": {"line": 177, "final_year": True, "courses": 2, "seasons": ["fall", "spring"]},
                  "practice": {"line": 190, "approximate_hours": 135, "preapproval": True,
                               "strongly_recommended": _codes(pages["youth"], [205, 206, 207])},
                  "optional_concentration_examples": [
                      {"field": key, "title_line": pos[0], "lines": pos[1:],
                       "codes": _codes(pages["youth"], pos[1:])} for key, pos in YOUTH.items()]},
        "kinesiology": {"lines": [166, 171], "advisory_areas": ["medical_science_and_clinical", "sports_medicine",
                                                                 "exercise_science_nutrition", "adapted_PE_school_health"],
                        "degree_specific_course_list_obtained": False}}
