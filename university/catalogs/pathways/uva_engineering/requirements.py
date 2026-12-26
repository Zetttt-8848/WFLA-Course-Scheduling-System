"""Small structured facts, with source locators. No inference of course availability."""
from __future__ import annotations

from ...verify import require
from .source import courses, credited


def general(pages):
    starts = {"ae": 61, "me": 61, "ce": 56, "mse": 63, "cs": 66}
    core = [pages["cs"][n] for n in range(66, 83)]
    require(all([pages[k][i] for i in range(n, n+17)] == core for k, n in starts.items()),
            "engineering common course conditions differ")
    require("2029" in core[2] and "fourth year" in core[0], "cohort")
    entry = pages["entry"]
    require("end of spring semester" in entry[48] and "1113" in entry[54], "first year")
    return {
        "scope": "shared_guidance_not_an_individual_degree_plan",
        "entry": {"source": "entry", "lines": [46, 57], "recommended_by": {"year": 1, "season": "spring"},
                  "named": ["CHEM 1410", "CHEM 1411", "ENGR 1010", "ENGR 1020", "PHYS 1425", "PHYS 1429"],
                  "one_of": ["CS 1110", "CS 1111", "CS 1112", "CS 1113"],
                  "open": ["calculus_i", "calculus_ii", "math_science", "hss"]},
        "blocks": {k: [n, n+16] for k, n in starts.items()},
        "from_class_2029": {"APMA 1090": 3},
        "credits": {"APMA 1110": 4, "APMA 2120": 4, "ENGR 1010": 4, "ENGR 1020": 3,
                    "STS 2600": 3, "STS 4500": 3, "STS 4600": 3, "math_science": 3, "hss": 9},
        "bundles": [{"courses": ["CHEM 1410", "CHEM 1411"], "units": 4},
                    {"courses": ["PHYS 1425", "PHYS 1429"], "units": 4}],
        "physics_ii": {"one_of": [["PHYS 2415", "PHYS 2419"], ["ECE 2200"]], "lab_bundle_units": 4},
        "fourth_year": {"fall": "STS 4500", "spring": "STS 4600"}}


def computer_science(p):
    require("cannot both count" in p[144] and "Fall 2025" in p[153] and "not be 0 or 9" in p[130], "BSCS")
    return {
        "lines": [87, 172], "scope": "BS_only", "engineering_school_required": True,
        "intro": {"lines": [97, 103], "select": 1, "credits": credited(p, 100, 103),
                  "conditions": {"CS 1110": ["lecture_lab"], "CS 1111": ["experience_may_require_proof"],
                                 "CS 1112": ["no_experience_only", "combined_lecture_lab"],
                                 "CS 1113": ["occasionally_offered"]}},
        "foundation": {"lines": [104, 113], "credits": credited(p, 107, 113),
                       "recommended_order": ["intro", "foundation_2000", "foundation_3000"],
                       "additional_prerequisites": True},
        "upper": credited(p, 117, 117),
        "capstone": {"lines": [118, 121], "supplement": [157, 169], "manual_review": True,
                     "required_sequence": ["STS 4500", "STS 4600"],
                     "list_options": [{"CS 4980": 3}, {"CS 4971": 3},
                                      {"CS 4991": 0, "other_graded_cs_4000_course_not_reused": 3}],
                     "supplement_options": [{"research_any": ["CS 4980", "CS 4993"], "units": 3},
                                            {"report_course": "CS 4991", "units": 0, "pass_required": True,
                                             "extra_cs_elective": 1, "min_level": 3000}]},
        "cs_electives": {"lines": [122, 132], "count_line": 93, "units": 15, "courses": 5, "prefix": "CS",
                         "min_level": 3000, "approval_for_other_departments": True, "exclude_required": True,
                         "exclude_second_digit": [0, 9], "exceptions_max": {"CS 4993": 3},
                         "no_overlapping_content": True},
        "apma": {"lines": [133, 147], "required": credited(p, 136, 136), "select": 2,
                 "options": credited(p, 138, 141), "mutually_exclusive": ["APMA 3120", "APMA 3150"],
                 "excluded": ["APMA 3110"], "no_substitution": {"APMA 3150": ["STAT 3080"]},
                 "math_equivalents_permitted": True},
        "other": {"lines": [148, 156], "hss_including_common": 15,
                  "exclude_first_language_communication": True, "unrestricted_before_fall_2025": 15,
                  "unrestricted_from_fall_2025": 12, "cs_gpa_min": 2.0, "repeats_include_all_grades": True},
        "ai_concentration_size": 4}


def electrical(page):
    lines = {2300: 112, 2330: 142, 2410: 157, 2435: 166, 2600: 177, 2700: 205, 3430: 226, 4440: 236}
    rules = {}
    for code, n in lines.items():
        text = page[n]
        sections = text.split(". Prerequisite:")
        require("Prerequisite" in text, "prerequisite line")
        rules["ECE "+str(code)] = {"line": n, "before": courses({0: sections[-1]}, 0, 0),
                                  "before_or_concurrent": courses({0: sections[0]}, 0, 0) if len(sections) > 1 else [],
                                  "standing": 4 if "4th year standing" in text else None}
    require("CSO 2130" in page[72] and "CS 2130" in page[226], "mnemonic change")
    return {
        "lines": [56, 79], "entry_changes": {"2023-24": "fundamentals_replaced",
                                           "2025-26": "add_calculus_i_remove_free_elective",
                                           "2026-27": "add_microcomputer_organization"},
        "credit_groups": {"general": 54, "math": 10, "core": 23, "ece_electives_and_lab": 19.5,
                          "design": 4.5, "technical": 6, "unrestricted": 11},
        "math": {"required": ["APMA 2130", "APMA 3100"],
                 "choose_one": {"subjects": ["APMA", "MATH"], "minimum": 2000, "units": 3}},
        "core": ["ECE 2300", "ECE 2330", "ECE 2410", "ECE 2600", "ECE 2700", "ECE 3430"],
        "additional_choice": ["ECE 2435", "CSO 2130"], "mnemonic_unresolved": ["CSO 2130", "CS 2130"],
        "prerequisites": rules, "typical_activities": {
            "ECE 2300": {"lines": [110, 137], "hands_on_classes_per_week": 1, "studio": True,
                         "midterms": 2, "final": True, "group_project": True},
            "ECE 2330": {"line": 152, "exams": 2, "homework": True},
            "ECE 2600": {"lines": [192, 193], "module_weeks_typical": 1, "async_preclass_video": True,
                         "in_class_homework_design": True, "lab": True, "term_project": True},
            "ECE 2700": {"line": 219, "approx_homework_interval_weeks": 2, "midterms": 2, "final": True,
                         "end_project": True}}}


def materials(p):
    require("two of which may be below" in p[250] and "up to 6 credits" in p[271], "verify electives")
    return {
        "source": "mselegacy", "pages": [2, 6, 7],
        "mse_electives": {"lines": [36, 48, 250, 251], "count": 5, "non_core": True,
                          "max_below_3000": 2, "examples": courses(p, 37, 48)},
        "math_science": {"lines": [245, 248], "first": {"choices": ["PHYS 2620", "CHEM 1420", "BIOL 2100",
                            "BIOL 2200", "EVSC 2800", "EVSC 3200", "EVSC 3300"], "apma_above": 2000,
                            "recommended": "APMA 3080"}, "second": {"choices": ["CHEM 3410", "CHEM 3610"],
                            "apma_min": 3000, "recommended": "APMA 3140"}},
        "engineering": {"lines": [252, 255], "min_level": 2000, "exclude": ["APMA", "STS", "ENGR"],
                        "exclude_science_elective": True, "exclude_engineering_business_minor": True},
        "technical": {"lines": [256, 266], "min_level": 2000, "exclude": ["STS", "ENGR"],
                      "exclude_non_science_or_duplicate": True},
        "research": {"lines": [271, 273], "code": "MSE 4960", "max_total_units": 6, "max_mse": 3,
                     "max_technical": 6, "max_courses": 2},
        "recommend": {"lines": [274, 275], "MSE 3050": "first_possible_fall_concurrent_2090_permitted"},
        "transfer_other": {"lines": [204, 239], "also_required": ["CHEM 1410", "CHEM 1411", "PHYS 1425",
                            "PHYS 1429", "APMA 1110", "APMA 2120", "APMA 2130", "APMA 3110",
                            "STS 2600", "ENGR 1010", "ENGR 1020"],
                           "physics": [["PHYS 2415", "PHYS 2419"], ["ECE 2200"]], "family": "CS 111X",
                           "electives": {"math_science": 2, "hss": 3, "free": 3, "engineering": 2, "technical": 2}},
        "rotation": _rotation(p)}


def _rotation(page):
    """Tokens such as 'equivalent' cannot be resolved by a simple course-code match."""
    entries = [
        (276, 2090, "both", [], []), (279, 2101, "fall", [], ["MSE 2090"]),
        (282, 2200, "spring", [], []), (283, 2300, "fall", [], []), (284, 2500, "fall", [], []),
        (285, 3050, "fall", ["APMA 2120", "equivalent"], []),
        (288, 3060, "fall", ["APMA 2120", "equivalent"], []),
        (291, 3070, "spring", ["MSE 3050", "permission"], []),
        (292, 3080, "fall", ["CHEM 1410", "equivalent"], []),
        (293, 3081, "fall", [], ["MSE 3080"]),
        (294, 3101, "spring", ["MSE 2090"], []),
        (295, 3610, "fall", ["CHEM 1410"], ["MAE 2310"]),
        (297, 3670, "fall", ["PHYS 2415", "permission"], []),
        (298, 4055, "varies", ["MSE 3670"], []), (301, 4200, "fall", ["MSE 3070"], []),
        (302, 4210, "spring", ["MSE 3070", "permission"], []),
        (303, 4220, "varies", ["MSE 3050", "CHE 3316", "MAE 2100"], []),
        (304, 4270, "spring", ["standing_3_or_4", "permission"], []),
        (308, 4320, "spring", ["MSE 3060"], []),
        (311, 4560, "both", ["standing_3_or_4", "permission"], []),
        (315, 4592, "both", ["standing_3_or_4", "permission"], [])]
    result = {}
    for i, (line, code, season, before, with_course) in enumerate(entries):
        label = f"MSE {code}"
        end = entries[i+1][0] if i+1 < len(entries) else 319
        text = " ".join(page[n] for n in range(line, end))
        terms = ["fall", "spring"] if season == "both" else [season]
        require(text.startswith(label) and all(t in text.lower() for t in terms), "rotation list changed")
        result[label] = {"lines": [line, end-1], "seasons": terms, "before_any": before,
                         "concurrent": with_course,
                         "prior_allowed": code == 2101, "review_logic": code in {3610, 4220}}
    return result


def rules(pages):
    p = pages["es"]
    require("not currently accepting" in p[41] and "6-credit" in p[51], "ES status")
    for key, i in (("ae", 119), ("me", 116)):
        require("19-hour" in pages[key][i] and "time conflict override" in pages[key][i+2], "MAE exceptions")
    require("128 credit" in pages["ce"][53] and "127 credits" in pages["mse"][82], "graduation units")
    require("fourth-year" in pages["ce"][124] and "3.2" in pages["ce"][124], "CE graduate access")
    return {
        "common": general(pages),
        "es": {"lines": [41, 92], "new_students_accepted": False, "minors": 2,
               "first": "technical", "second": ["technical", "science_math"],
               "technical": [p[i] for i in range(57, 72, 2)], "science_math": [p[i] for i in range(74, 93, 2)],
               "approval": {"technical_concentration": 3, "advanced_technical_electives": 2},
               "year_4": {"project_units": 6, "one_of": ["design", "independent_research"]}},
        "mae": {"lines": {"ae": [118, 121], "me": [115, 118]}, "overload_above_units": 19,
                "overload_approval_required": True, "overlap_requires_instructors_and_form": True,
                "transfer_replacement": {"lines": {"ae2029": [54, 56], "me2029": [58, 60]},
                                         "printed_label": "ENG 1020", "plan_label": "ENGR 1020",
                                         "units": 3, "appeal_required": True},
                "math_science": {"lines": {"ae2029": [52, 53], "me2029": [56, 57]},
                                 "options": ["BIOL 2100", "BIOL 2200", "CHEM 1620", "MSE 2090", "PHYS 2620"],
                                 "apma_min": 2000, "nonrequired_no_duplicate": True}},
        "ce": {"lines": [53, 84, 87, 90, 93], "minimum_credits": 128,
               "tracks": ["infrastructure", "environment_water", "construction_management", "structural"],
               "gpa_min": 2.0, "policy_lines": [105, 124], "project": {"sequence": ["CE 4991", "CE 4990"],
                         "total": 7, "design_min": 2, "approx_professional_per_term": 1},
               "level_6000": {"year": 4, "gpa_min": 3.2, "instructor_permission": True, "direct_enroll": False}},
        "mse": {"lines": [82, 87], "minimum_credits": 127, "year_4_design": ["MSE 4610", "MSE 4620"],
                "prior_guide": materials(pages["mselegacy"])},
        "cs": computer_science(pages["cs"]),
        "coe": {"lines": [61, 89], "core_ece": courses(pages["coe"], 66, 71),
                "core_cs": courses(pages["coe"], 74, 78), "capstone": "ECE 4440",
                "additional_math": ["APMA 2130", "APMA 3100"], "unrestricted": 9},
        "ee": electrical(pages["ee"]),
        "sys": {"source": "sysug", "lines": [48, 70], "electives": {"systems": 9, "engineering": 3,
                 "unrestricted": 12, "hss": 9, "science": 3},
                "optional_focus": ["ai_computing_data", "human_centered_design", "technology_business",
                                   "sustainability_infrastructure"]},
        "bme": {"split_core": {"lines": [5, 15, 34, 37], "seasons": ["fall", "spring"],
                               "aim": "distribute_equally"},
                "calculus": {"lines": [78, 83], "if": {"year": 2, "season": "fall", "course": "APMA 2120"},
                             "fall_options": ["BME 2000", "BME 2101", "BME 2104"],
                             "spring": ["BME 2220", "BME 2315"]}}}
