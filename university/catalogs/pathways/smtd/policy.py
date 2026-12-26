"""Reviewed field projections for the Ann Arbor arts curricula, with source locators."""
from __future__ import annotations

from .source import INDEX

DEPT = "https://smtd.umich.edu/department/"
SMTD = "umich.edu/u/0663b3fa885cf198b66f"
STAMPS = "umich.edu/u/10e0290be65485e8dc86"
INTERARTS = "Interarts Performance"
# Directory units are broader than degrees. A second degree does not create another ID.
DIRECT = {
    "t144": "Music", "t153": "Dance", "t171": "Jazz & Contemporary Improvisation",
    "t180": "Musical Theatre", "t198": "Performing Arts Technology",
    "t207": "Performing Arts Technology", "t216": "Theatre & Drama", "t225": "Theatre & Drama",
    "t234": "Theatre & Drama", "t243": "Theatre & Drama", "t252": "Composition",
    "t270": "Music Education", "t291": "Music Education", "t365": "Musicology",
    "t374": "Music Theory", "t383": "Organ", "t392": "Piano", "t401": "Strings",
    "t410": "Voice & Opera", "t420": "Winds & Percussion", "t421": "Winds & Percussion",
}
DUAL = {"t314": "t171", "t316": "t392", "t317": "t392", "t318": "t401", "t319": "t410", "t320": "t420"}
INSTRUMENTAL = {"t291", "t314", "t317", "t318", "t320"}
CHORAL = {"t270", "t316", "t319"}
ADDITIONAL = {"t162": "separate_jazz_degree", "t261": "harp",
              "t439": "multiple_instruments", "t448": "multiple_instruments"}
ABSENT = {"t189": "no_document_on_indexed_target", "t315": "no_link_in_index"}


def policies():
    return {
        "index": INDEX, "edition": "2026-27", "entry": "fall_2026",
        "cohort": {"lines": [112, 144, 145, 321, 422],
                   "use_whole_curriculum": True, "may_mix_admission_and_new_requirements": False},
        "honors": {"lines": [113, 120], "usual_nomination_year": 2, "gpa_on_nomination": 3.5,
                   "department_nomination_required": True, "term_review": True},
        "within_smtd": {"lines": [121, 126], "department_and_student_affairs_approval": True,
                        "audition_may_apply": True, "simultaneous_graduation": True},
        "cross_school_dual": {"lines": [127, 142], "if_not_admitted_as_dual_apply_from": [2, "fall"],
                              "simultaneous_graduation": True, "lsa_pair_only_credit_min": 150},
        "teacher_education": {
            "lines": [[281, 288], [302, 309], [313, 321]],
            "choral": sorted(CHORAL), "instrumental": sorted(INSTRUMENTAL),
            "performance_dual_both_admissions_required": True,
            "student_teaching": {"before": ["MUSED", "EDUC", "Theory", "Musicology", "Conducting", "Ensemble", "Piano"],
                                 "before_scope": "all_required_in_each_area", "overall_gpa_min": 2.5,
                                 "teaching_major_gpa_min": 2.5, "grade_min": {"all_EDUC": "B-", "300_MUSED": "B-"}},
            "performance_final_project_in": [425, 426],
            "certification_separate_admission": True, "certification_application_due_month": 1,
            "school_of_education_audits": True,
        },
        "department_crosswalk": [
            {"keys": ["t198", "t207"], "url": DEPT+"performing-arts-technology/", "lines": [218, 230]},
            {"keys": ["t216", "t225", "t234", "t243"], "url": DEPT+"theatre-drama/", "lines": [127, 138]},
            {"keys": ["t171"], "url": DEPT+"jazz-contemporary-improvisation/", "lines": [218, 226],
             "different_degree": "t162"},
            {"keys": ["t401"], "url": DEPT+"strings/", "lines": [235, 244]},
        ],
    }


def interarts():
    return {
        "degree": "BFA Interarts Performance", "edition": None, "scope": "two_listings_one_degree",
        "url": "https://stamps.umich.edu/undergraduate-programs/interarts",
        "second_url": "https://smtd.umich.edu/degree/bachelor-of-fine-arts-in-interarts/",
        "lines": [186, 253], "second_lines": [122],
        "total_min": 130, "suggested_4y_term_average": [16, 17], "review_year": 2,
        "stamps_prose": {"studio": 66, "academic": 64},
        "stamps_table": {"studio_required": 18, "studio_elective": 45, "academic_required": 31, "academic_elective": 36},
        "split_conflict": True, "smtd_pct": {"at_two_schools": 70, "liberal_arts": 30},
        "intro_studio": {"lines": [206], "credits": 24, "by_school": [12, 12], "named_credits": 9,
                         "all": ["ARTDES 125", "THTREMUS 101"], "one": ["THTREMUS 240", "THTREMUS 250", "THTREMUS 256"],
                         "advanced_substitution_by_approval": True},
        "advanced_studio": {"lines": [207, 210], "after": "intro_studio", "credits": 33, "artdes": 18,
                            "artdes_400_min_courses": 1, "theatre_drama": 15},
        "capstone": {"lines": [207], "credits": 9, "term_sequence_in_final_year": ["fall", "winter"]},
        "academic": {"lines": [223, 239], "lecture_series": {"units_per_term": 1, "terms": 7, "of": 8},
                     "every_fall": "INTPERF 160", "forum_total": 12, "survey": "INTPERF 150", "survey_credits": 3,
                     "avoid_conflict_forum_and_survey": True, "artdes_one": ["ARTDES 150", "ARTDES 151"],
                     "artdes_credits": 3, "thtremus_courses": 2, "thtremus_units_each": 3},
        "liberal_arts": {"lines": [242, 253], "areas": 7, "with_electives": 36, "overlap_up_to_areas": 3,
                         "area_units": {"FYWR": [3, 4], "SS": 3, "NS": 3, "reasoning": 3,
                                        "environment": 3, "RE": 6, "HU": 3},
                         "reasoning_any": ["MSA", "QR/1", "QR/2", "logic"],
                         "environment_subject_or_crosslist": "ENVIRON",
                         "environment_other": {"ARCH": [357], "BIOLOGY": [101, 102, 109, 171],
                                               "EARTH": [109, 114, 148, 154, 156, 277, 331],
                                               "ENGLISH": [320, 328], "URP": [423]}},
    }


def exceptions(key):
    """Manual selectors use one-based plain-text lines, including blank lines."""
    return {
        "t153": {"lines": [28, 29], "dance_history_transfer_max_courses": 1, "advance_review": True},
        "t180": {"lines": [19, 24, 25, 51], "evaluation": {"year": 2, "after": "MT 236",
                   "for": "upper_performance"}, "mainstage_audition": {"first_term": "ineligible",
                   "final_senior_term": "optional", "otherwise": "required"},
                 "grade_min": "C-", "applies_to": {"Musical Theatre": [133, 134, 145, 146, 150, 235, 236, 335, 435, 441, 442],
                 "Theatre": [282, 382, 383], "Voice": "all", "Dance": "all"}},
        "t225": {"lines": [107], "portfolio_review_winter_years": [2, 3, 4], "all_design_production_min": "C-"},
        "t234": {"lines": [43, 58, 60, 64], "evaluation": {"year": 2, "usual_term": "winter"},
                 "all_performance_min": "C-", "bold_means_term_required": True,
                 "casting": {"codes": ["Theatre 387", "Theatre 388"], "production_units": 2, "min_total": 4,
                             "following_term_if_max_load": True}},
        "t243": {"lines": [66, 67], "evaluation": {"year": 3, "term": "winter"}, "all_directing_min": "C-"},
        "t448": {"lines": [71], "omitted_from_grid_for": ["Piano", "Voice"]},
    }.get(key, {})
