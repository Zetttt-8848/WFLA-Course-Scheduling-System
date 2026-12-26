"""Partial school rules, never an authorization to enroll."""
from __future__ import annotations

from pathlib import Path
import re

from ...model import read_rows
from ...verify import require


def code(v):
    match = re.fullmatch(r"([A-Z]+(?:/[A-Z]+)?)(\d{3}(?:/\d{3}|-\d{3}|\.\d{3})?)", v)
    require(match, f"course reference {v}")
    return f"{match[1]} {match[2]}"


def cee():
    """Return both indexed CEE tables, retaining repeated rows and grades with uncertain scope."""
    for r in read_rows(Path(__file__).with_name("cee.jsonl")):
        condition = []
        for ors in r["prereq"]:
            condition.append([[code(v) if not v.startswith("@") else v for v in choice.split("+")]
                              for choice in ors])
        yield {**r, "default_prerequisite_grade": "C-", "all_groups": condition,
               "successors": [code(v) for v in r["before"]]}


def by_sheet():
    return {
        0: {"engineering_distribution": {"count": 2, "pool": [
            "MSE 220", "MSE 350", "EECS 215", "EECS 216", "EECS 280", "EECS 281"]},
            "technical": {"min": 9, "minimum_level": 300, "math_science_min": 3,
                          "directed_study_max": 3, "seminar_max": 2},
            "seasons": {"AEROSP 341": "winter", "AEROSP 343": "fall", "AEROSP 481": "fall",
                        "AEROSP 483": "winter"}},
        1: {"design_one_path": [["BIOMEDE 450"], ["BIOMEDE 451", "BIOMEDE 452"]]},
        2: {"design_one_path": [["CHE 487"], ["CHE 488", "CHE 489"]],
            "two_course_path": [["fall", 2], ["winter", 3]]},
        3: {"prerequisite_page": 197, "cee_402": "last_winter", "min_from_line_25": 5,
            "sixth_toward_technical": True, "technical_count": 3, "design_min": 1,
            "program_equivalence_needs_advisor": True},
        5: {"prerequisite_page": 199, "cee_402": "last_winter", "technical_count": 3, "cee_min": 2,
            "design_min": 1, "design": ["CEE 428", "CEE 480", "CEE 526", "CEE 563", "CEE 564"],
            "program_equivalence_needs_advisor": True},
        8: {"every_other_year": ["SPACE 495", "SPACE 595", "SPACE 471", "SPACE 431"],
            "cycle_start": None, "if_space_431": {"technical": 10},
            "if_aero_305": {"unrestricted": 11}},
        9: {"eecs_400_option_from": "FA26"},
        10: {"no_double_count": True, "math_214_alternatives": [
            "MATH 217", "MATH 417", "MATH 419", "ROB 101"]},
        11: {"major_excluding_prerequisites": 46, "no_capstone_advanced_reuse": True,
             "compfor_111_through": "WN25"},
        12: {"eecs_400_option_from": "FA26"},
        13: {"eecs_180_alone_sufficient": False, "other_choices": [
            "ENGR 101", "ENGR 151", "ENGR 161", "EECS 280"], "math_elective_minimum_level": 300},
        14: {"design_ioe_undergraduate_only": True, "admission_term_review": True,
             "outside_ioe": {"credit_range": [11, 12], "different_groups": 3,
                             "pool": [["MECHENG 211", "CEE 211", "MECHENG 240"], ["MECHENG 235", "CHE 230"],
                                      ["MATSCE 220", "MECHENG 382"], ["BIOMEDE 458", "EECS 270", "EECS 314"],
                                      ["CEE 265", "NERS 211"], ["EECS 280"]], "check_prefix": "MATSCE"},
             "technical": {"credit_hours": 19, "breadth_hours": 12, "min_groups": 3, "subject": "IOE",
                           "groups": [[410, 413, 419, 440, 441, 447, 449], [416, 460, 461, 465, 466],
                                      [430, 432, 434, 436, 437, 438, 463], [421, 422, 425, 430, 452, 453]],
                           "joint_max_6": [461, 465, 466], "remainder": 7,
                           "remainder_400_exclude": [490, 499, 424, 481],
                           "approved_non_ioe_remainder": True}},
        18: {"effective": "FA25", "eecs_180_alone_sufficient": False,
             "other_choices": ["ENGR 101", "ENGR 151", "ENGR 161", "EECS 280"]},
        20: {"no_double_count": True, "eecs_245_alternatives": [
            "MATH 214", "MATH 217", "MATH 417", "MATH 419", "ROB 101"],
             "tchnclcm_497_earliest": "same_term_as_mde", "preferred": "same_term_as_mde",
             "upper_cs": 12, "expanded_upper_cs": 3, "flexible_directed_study_max": 4,
             "engr_101_alternatives": ["ENGR 151", "EECS 180 AP", "EECS 183", "ROB 102"],
             "eecs_201_recommended_term": 2, "ethics_prefix_review": "COMPPFOR"},
        21: {"major_excluding_prerequisites": 42, "advanced_minimum_level": 300, "flex_minimum_level": 200},
        22: {"intermediate": {"choose": 3, "pool": ["ROB 310", "ROB 311", "ROB 320", "ROB 330", "ROB 340"]},
             "technical_min": 18, "upper_robotics_min": 6,
             "depth_min_courses": 1, "depth_pool": [
                 "AEROSP 201", "AEROSP 205", "AEROSP 288", "EECS 216", "EECS 281", "EECS 351",
                 "EECS 370", "EECS 373", "IOE 333", "IOE 434", "MATSCIE 220", "NAVARCH 270"]}
    }
