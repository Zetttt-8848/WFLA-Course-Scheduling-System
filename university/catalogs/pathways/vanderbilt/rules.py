"""Audited subsets only. A completed prerequisite group is not an enrollment permission."""
from __future__ import annotations

import re

from ...verify import require
from .programs import BCB, ECON, PPS


def mathematics(raw):
    numbers = re.findall(r"Option \d \([^)]+\): ([\d, ]+)", raw)
    require(len(numbers) == 3 and raw.count("at least 15 credit hours taken at Vanderbilt") == 4, "Math tracks")
    lists = [[int(v) for v in re.findall(r"\d{4}", s)] for s in numbers]
    require([len(v) for v in lists] == [8, 10, 7], "advanced lists")
    return {"subject": "MATH", "minimum_at_vanderbilt": 15, "calculus_routes": [[1300, 1301, 2300],
            [1300, 1301, 2500, 2501]], "linear_except_applied": [[2500, 2501], [2600], [2410, 2100]],
            "differential_except_applied": [[2610], [2420, 2100]], "applied_combinations": [
                {"first": [[2410], [2600], [2500, 2501]], "second": [[2420], [2610]]},
                {"first": [[2400]], "second": [[2600], [2500, 2501]]}],
            "applied_outside_department_approved": 6, "applied_auto": ["physics_major", "engineering_major"],
            "advanced_minimum_hours": {"standard": 15, "applied": 12, "science": 18, "honors": 21},
            "science": {"choose_in_one_list": 3, "lists": dict(zip(("pure", "applied", "probability_stats"), lists))},
            "honors": {"choose": 4, "minimum_per_group": 1, "groups": {"algebra": [3300, 4300, 4301],
                       "analysis": [3100, 3110, 4100, 4101], "topology_geometry": [3200, 3230, 4200, 4201, 6210]},
                       "excluded_from_remaining_advanced": [4999]}}


def economics(raw, joint):
    require("Total Hours 33 21" in raw and "Total Hours 45" in raw and "3150 and 3160" in raw
            and "HIST 3000W" in joint and "HIST 4960" in joint, "economics column checks")
    core = [["ECON 1010"], ["ECON 1020"], ["ECON 1500", "ECON 1510"], ["ECON 3012"], ["ECON 3022"]]
    return {"group_hours": 3, "economics": {"total": 33, "all_of_any": core + [["ECON 3032", "ECON 3035"]],
            "electives": [{"hours": 6}, {"hours": 9, "above": 3035}], "independent_study_max": 3,
            "no_credit": ["ECON 3010", "ECON 3020"],
            "statistics_substitution": [["MATH 2820L"], ["MATH 2810", "MATH 2820"]]},
            "joint": {"total": 45, "economic_history": 9, "history": 18,
                      "history_includes": ["HIST 3000W", "HIST 4960"], "economics": 18,
                      "all_of_any": core, "elective": {"hours": 3, "above": 3022, "except": [3150, 3160]},
                      "prerequisites": {"ECON 3150": [["ECON 3012"]], "ECON 3160": [["ECON 3012"]]}},
            "calculus": {"one_semester_before": ["ECON 1500", "ECON 1510"],
                         "second_before": ["ECON 3012", "ECON 3022", "ECON 3032", "ECON 3035"],
                         "second_also_above": 3035, "second_options": ["MATH 1201", "MATH 1301"]}}


def policy(raw):
    require("after Fall 2026" in raw and "Beginning in Fall 2026" in raw, "PPS cohort")
    return {"track": "revised", "fall_2026_boundary_review": True, "prerequisite_hours_outside": 12,
            "prior": [["MATH 1200", "MATH 1201", "MATH 1300", "MATH 1301"], ["PSCI 1100", "AP_government"],
                      ["ECON 1010"], ["ECON 1020"]],
            "hours": {"methods": 6, "foundation": 6, "electives": 6, "concentration": 12},
            "methods_bullets": [["ECON 1500", "PSCI 1104", "PSCI 2300", "PPS 3200", "SOC 2100",
                                 "PSY-PC 2110", "SOC 2102"], ["ECON 3032", "ECON 3035", "PSCI 2301", "PPS 3250"]],
            "foundation": ["PPS 2101", "PPS 2102"], "former": {"PPS 2101": "PSCI 2256", "PPS 2102": "PSCI 2255"},
            "prerequisites": {"PPS 2101": [["PSCI 1100"]]}, "choose_electives": 2,
            "electives": ["PPS 2250", "PPS 3160", "PPS 3100", "PSCI 2241", "PSCI 2253", "PSCI 3253",
                          "PSCI 3244", "ECON 3200"], "concentration_departments_min": 2,
            "concentration_approval": True}


def bcb(raw):
    require("Choose five" in raw and raw.count("BCB 4999:") >= 2 and "instructor permission" in raw, "lab review")
    return {"ba_prior": {"foundation": 12, "one_track": 14, "general": 6},
            "bs_from": {"foundation": 13, "laboratory": 6, "major_electives": 15, "general": 6},
            "bs_reference_seasons": {"fall": ["BSCI 1510", "BSCI 1510L", "CHEM 2221", "CHEM 2221L"],
                "spring": ["BSCI 1511", "BSCI 1511L", "BSCI 1512L", "CHEM 2222", "CHEM 2222L",
                           "CHEM 3320", "BCB 2200", "BCB 2200L"],
                "both": ["BSCI 2520", "CHEM 3710"]},
            "bs_foundation": ["BSCI 2520", "CHEM 3320", "CHEM 3710", "BCB 2200", "BCB 2200L"],
            "bs_prerequisites": {"CHEM 3710": [["CHEM 2222", "CHEM 2212"]],
                "BCB 2200": [["MATH 1201", "MATH 1301"]], "BCB 3201": [["BSCI 1510"], ["CHEM 1602"]],
                "BCB 4966": [["BCB 4965", "instructor_permission"]],
                "BSCI 2250": [["BSCI 1511"]], "BSCI 2201": [["BSCI 1510"]], "BSCI 2210": [["BSCI 1511"]],
                "BSCI 4274": [["BSCI 2520"]], "BSCI 4275": [["BSCI 2520"]], "BSCI 4285": [["BSCI 2520"]],
                "CHEM 4720": [["BSCI 2520", "CHEM 3710"]], "BCB 4320": [["CHEM 3710"]]},
            "bs_prior_or_concurrent": {"CHEM 3710": [["BSCI 2520"]], "BCB 2200": [["BSCI 2520"]],
                                       "BCB 4965": [["CHEM 3710"], ["BSCI 2520"]]},
            "bs_precedence_review": ["BSCI 2520", "CHEM 3320"],
            "laboratory": {"choose": 2, "list": ["BCB 3201", "BCB 4965", "BCB 4966", "BCB 4999", "BCB 4999"],
                           "review_repeat": "BCB 4999", "research_II_prerequisite": "BCB 3201"},
            "general_3201_after_lab_met": True,
            "electives": {"choose": 5, "list": ["BSCI 2250", "BSCI 2201", "BSCI 2210", "BSCI 4274",
                          "BSCI 4275", "BSCI 4285", "CHEM 4720", "BCB 4320"]}}


def security(raw):
    require("Senior Capstone (3 credit hours)" in raw and "Java Sequence" in raw and "Python Sequence" in raw,
            "security tracks")
    core = ["PSCI 1102", "PSCI 2234", "PSCI 3229", "PSCI 3275"]
    return {"hours": {"core": 12, "one_track": 12, "electives": 12, "senior_capstone": 3},
            "core": core, "elective_psci_min": 3,
            "tracks": {"analytics": [["PSCI 1104"], ["PSCI 2300", "DS 1000"], ["PSCI 2301"], ["PSCI 3105"]],
                       "technology_computing_java": [["CS 1101"], ["CS 2201"], ["CS 2212"], ["CS 3250"]],
                       "technology_computing_python": [["CS 1105"], ["CS 2205"], ["CS 2212"], ["CS 3250"]],
                       "technology_engineering": [["CS 2201", "CS 2205"], ["CS 2212"], ["ENGM 3010"], ["ENGM 3650"]]},
            "senior_capstone": "PSCI 4280",
            "prerequisites": {"PSCI 3229": [["PSCI 1102"]], "PSCI 4280": [[s] for s in core],
                              "PSCI 2301": [["PSCI 1104"]], "PSCI 3105": [["PSCI 1104"], ["PSCI 3229"]],
                              "CS 2201": [["CS 1101"]], "CS 2205": [["CS 1105"]],
                              "CS 3250": [["CS 2201", "CS 2205"], ["CS 2212"]],
                              "ENGM 3010": [["ENGM 2210"]]},
            "one_prior_cs": "CS 2212", "prerequisite_grouping_review": ["PSCI 3275"]}


def build(focus):
    return {ECON: economics(focus(ECON), focus("Economics and History")), BCB: bcb(focus(BCB)),
            "Mathematics": mathematics(focus("Mathematics")), PPS: policy(focus(PPS)),
            "National Security": security(focus("National Security"))}


def unresolved_bcb(course, prior, same_term, rules):
    """Evaluate only the explicitly transcribed BS rows. None = outside supported scope."""
    before, current = set(prior), set(same_term)
    out = {}
    for key, available in (("bs_prerequisites", before), ("bs_prior_or_concurrent", before | current)):
        if course in rules[key]:
            out[key] = [group for group in rules[key][course] if not available.intersection(group)]
    return out or None
