"""Hand-checked atomic facts. Each school has a separate namespace and source key map."""
from __future__ import annotations


def codes(subject, tokens):
    return [f"{subject} {n}" for n in tokens.split()]


H, D, P, V = "harvard.edu", "duke.edu", "princeton.edu", "virginia.edu"
HARVARD = {
    "sources": ["requirements", "samples"],
    "summary_columns": ["basic", "honors", "joint", "MBB"],
    "math_count_range": [2, 5], "early_calculus_range": [0, 3],
    "linear_algebra": 1, "probability": 1, "cs_core_counts": [9, 11, 8, 8],
    "programming": 2, "formal_reasoning": 3,
    "discrete_math_or_placement": 1, "computational_limitations": 1,
    "systems": 1, "computation_and_world": 1,
    "algorithms": [1, None, 1, None], "intermediate_algorithms": [None, 1, None, 1],
    "ai": [None, 1, None, 1], "advanced_cs": [4, 5, 4, 4],
    "advanced_cs_substitution": {"plans": ["joint", "MBB"], "advanced": 3, "additional": "CS 91r"},
    "harvard_cs_numbered": [5, 6, 5, 5],
    "thesis": [None, "optional_except_high_or_highest", "required", "required"],
    "sample_requirements_from": "Fall 2021", "overlaps_possible": True,
}
THEORY = codes("COS", "330 423 433 445 487")
PRINCETON = {
    "sources": ["requirements", "iw"], "class_from": 2025,
    "department_min_graded": 8, "local_only": ["foundation", "core"],
    "prerequisite_all_groups": [["COS 126", "ECE 115"], ["COS 217"], ["COS 226"]],
    "foundation": {"standard": "COS 240", "complete_by_end_year": 3,
                   "advanced_math_alternative": {"one_additional_theory": THEORY,
                    "one_math": codes("MAT", "217 218 300 305 320 325 335 345 346 355 365 375 377 378 "
                                             "419 425 427 429 449 459 478 486")}},
    "core_one_per_category": {
        "systems": codes("COS", "316 375 417 418 461"),
        "ai_ml": codes("COS", "324 429 435 484"), "theory": THEORY,
        "breadth_as_of_2024_09": codes("COS", "326 333 343 426 432 436 448")},
    "electives": {"count": 3, "COS_min_level": 300, "graduate_5xx_accepted": False,
                  "other_300_400_departments": ["MAT", "ECE", "ORF"], "other_max": 2,
                  "named_exceptions": ["MAE 345", "MOL 437/NEU 437", "NEU 330", "SML 301", "ECO 326"]},
    "A.B.": {"declaration_year": 2, "season": "spring",
             "extra_prereq_one": ["MAT 202", "MAT 204", "MAT 217", "EGR 154"],
             "total_by_class": {"2026": 33, "2027": 33, "2028": 34},
             "unspecified_cohort_total_also_printed": 31,
             "junior_2026_2027": {"fall": ["COS 981"], "spring": ["COS 981"], "registration": "registrar"},
             "junior_from_2028": {"choose_terms": 1, "fall": ["COS 397", "COS 398"],
                                  "spring": ["COS 397", "COS 399"], "extra_term_may_count": True},
             "senior_thesis": {"fall": "COS 498A", "spring": "COS 499A"}},
    "B.S.E.": {"declaration_year": 1, "season": "spring", "total": 36,
               "extra_prereq": "BSE general requirements",
               "independent_work": {"years": [3, 4], "terms_min": 1, "terms_max": 4,
                                    "extra_term_may_count": True, "registration": "self",
                                    "junior": {"fall": ["COS 397", "COS 398"], "spring": ["COS 397", "COS 399"]},
                                    "senior_single_either": ["COS 497"],
                                    "senior_thesis": {"fall": "COS 498B", "spring": "COS 499B"},
                                    "switch_to_single_deadline": "fall_drop_deadline"}},
}

DUKE = {
    "sources": ["bs", "ab", "legacy_bs", "legacy_ab", "numbering"],
    "numbering": {"subject_scope": "COMPSCI", "undeclared_undergrad": [0, 499],
                  "declared_undergrad": [0, 699], "graduate_open_to_advanced": [500, 699],
                  "graduate_only": [700, 999], "dean_exceptions_possible": True,
                  "suffixes": {"A": "away", "L": "lab_experience", "D": "discussion",
                               "CN": "constellation", "S": "seminar"}},
    "legacy": {"matriculated_from_year": 2019, "before": "Fall 2026",
               "intro_examples": ["COMPSCI 101L", "COMPSCI 116"],
               "ab_bs_core_subset": [["COMPSCI 201"], codes("COMPSCI", "230 231D 232"),
                                      codes("COMPSCI", "210D 250D"), ["COMPSCI 330"]],
               "optional_bs_concentrations": ["Software Systems", "Data Science", "AI and ML"]},
    "revised": {
        "matriculated_from": "Fall 2026", "degree_units_min": 34,
        "intro_one_or_equivalent": codes("COMPSCI", "101L 102L 116"),
        "waive_intro_101_if_completed": "COMPSCI 201",
        "math_one_bundle_or_equivalent": [codes("MATH", "111L 112L"), codes("MATH", "21 22")],
        "shared_core_one_per_group": [["COMPSCI 201"], codes("COMPSCI", "230 231D 232"),
                                      codes("COMPSCI", "210D 250D"), ["COMPSCI 330"]],
        "systems_one_of": codes("COMPSCI", "310 510 316 516 345 350L 550 351 581 356 514 512"),
        "electives_min_level": 200, "social_or_policy_elective_max": 1,
        "AB": {"major_units_min": 11, "ai_one_of": codes("COMPSCI", "270 372"),
               "electives": 2, "independent_study_max": 2},
        "BS": {"major_units_min": 15, "electives": 4, "independent_study_max": 2,
               "math_stats_options": ["STA 230/MATH 230", "STA 230S/MATH 230S", "STA 231/MATH 340",
                                      "MATH 231", "STA 240L"],
               "ai_core": "COMPSCI 270",
               "ai_core_alternative_one_per_group": [codes("MATH", "202 212 219"), codes("MATH", "216 218 221")],
               "ai_another_one_of": codes("COMPSCI", "370 570 371 671 372 526 527 575 590"),
               "special_topic_only": {"COMPSCI 590": {"term": "Spring 2027", "topic": "ML for Healthcare"}},
               "discrete_substitutions_before": "Fall 2027"},
    },
}
MICRO = ["ECON 3010", "ECON 3110"]
METRICS = ["ECON 3720", "ECON 4720"]
VIRGINIA = {
    "sources": ["major", "calculus", "concentrations"], "degree": "BA",
    "declare": {"uva_graded_econ_min": 2, "uva_econ_gpa_min": 2.3,
                "prereq_min_grade": "C+", "max_attempts": 2, "transfer_prereq_before_matriculation": True,
                "calculus_one_bundle": [["MATH 1210"], ["MATH 1310"], ["APMA 1090"], ["MATH 1191", "MATH 1192"]],
                "incoming_ap_or_transfer_higher_math": ["MATH 1220", "MATH 1320", "APMA 1110",
                                                       "MATH 2310", "MATH 2315", "APMA 2120"],
                "micro_one_of": MICRO, "stats_one_of": ["STAT 2120", "STAT 3120", "APMA 3110", "APMA 3120"],
                "semester_6_metrics_completed_or_enrolled": METRICS},
    "calculus_update": {"from": "2024-08-01", "declaration_requires_calc_II": False,
                        "calc_I_before": ["ECON 3010"], "calc_II_before_examples": ["ECON 3110", "ECON 4720"]},
    "required_one_per_group": [["ECON 2010"], ["ECON 2020"], MICRO, METRICS, ["ECON 3020"]],
    "end_semester_6": {"required_one_per_group": [["ECON 2010"], ["ECON 2020"], MICRO, METRICS],
                       "econ_gpa_min": 2.0},
    "transfer_exemption_review": {"incoming": ["ECON 3010", "ECON 3020"],
                                  "corresponding_intro": ["ECON 2010", "ECON 2020"],
                                  "electives_if_exempt": 5},
    "ordinary_electives": {"count": 4, "min_credits_each": 3, "min_4000_or_higher": 2, "max_2000": 1},
    "graduation_econ_gpa_min": 2.0,
    "concentration_policy": {"optional": True, "multiple": True, "shared_across_concentrations": False,
                             "deadline": "add_deadline_graduating_term"},
    "concentrations": {
        "Financial Economics": {
            "declaration_and_before_4360": {"algebra_one_of": ["MATH 3350", "MATH 3351", "APMA 3080"],
                                            "min_grade": {"ECON 3720": "B+"}},
            "required": ["CGBM 2110", "CGBM 2710", "ECON 3030", "ECON 4360"],
            "stackable_half_terms": {"CGBM 2110": 1.5, "CGBM 2710": 1.5},
            "excluded_from_econ_electives": ["CGBM 2110", "CGBM 2710"],
            "choose": 1, "options": codes("ECON", "4340 4350 4365 4370"),
            "extra_if_double_major_commerce": "COMM 3720"},
        "Industrial Organization": {"required": ["ECON 4190"], "choose": 2,
            "options": codes("ECON", "4010 4020 4110 4170 4180 4200 4390 4195")},
        "International Economics": {"required": ["ECON 4210", "ECON 4220"], "choose": 1,
            "options": codes("ECON", "3630 3640 3650 4230 4610 4620 4410"),
            "extra_if_double_major_politics": "PLIR 4410"},
        "Public Policy": {"required": ["ECON 4310", "ECON 4880"], "choose_min": 2,
            "options": codes("ECON", "3040 3050 3330 3430 4080 4150 4160 4180 4200 4210 4220 "
                                     "4230 4320 4330 4420 4430 4440 4445 4610 4620"),
            "capacity_review": "ECON 4880", "micro_min_grade": "B",
            "before_final_year": [MICRO, METRICS, ["ECON 4310"]],
            "penultimate_term_completed_or_enrolled": "ECON 4310"},
    },
}
RULES = {H: HARVARD, P: PRINCETON, V: VIRGINIA, D: DUKE}
