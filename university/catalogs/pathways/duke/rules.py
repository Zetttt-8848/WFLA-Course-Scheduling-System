"""Curated subsets of selected departmental requirements. Data remain school- and cohort-specific."""
from __future__ import annotations

import re

from ...plans.parse import text
from ...verify import require
from .profiles import region


def math(root):
    prereq, core, science = root.xpath(".//table")
    both = [text(td) for td in prereq.xpath(".//td")]
    require(all("MATH 105L" in s and "MATH 221" in s and "MATH 212" in s for s in both), "math prerequisites")
    bs, ab = [text(td) for td in core.xpath(".//td")]
    require("SIX additional" in bs and "FIVE additional" in ab and "No science courses" in text(science),
            "math count")
    menu = re.findall(r"MATH (\d{3}):", bs.split("one of the following courses:")[1])
    return {"calculus_1": [["111L"], ["105L", "106L"], ["21"], ["121"]],
            "calculus_2": ["112L", "122L", "22", "122"], "pre_matriculation": ["21", "22"],
            "transfer": ["121", "122"], "multivariable": ["212", "219", "222"],
            "linear": [["221"], ["218", "240"], ["218", "242"], ["218", "245"]],
            "algebra": ["401", "501"], "analysis": ["431", "531"],
            "additional_courses": {"BS": 6, "AB": 5}, "min_number": 226, "maximum_at_200": 3,
            "bs_include_one": menu, "bs_science_pair_examples": {
                "statistics": [["STA 210L", "STA 221L"], ["STA 325L", "STA 360L", "STA 402L"]],
                "economics": [["ECON 205D", "ECON 301D"], ["ECON 210D"]],
                "computer_science": [["COMPSCI 330"], ["COMPSCI 334", "COMPSCI 335"]],
                "ece": [["ECE 110L"], ["ECE 280L"]]}, "ab_science_required": False}


def economics(body):
    bs, ab, finance = (body(s) for s in ("x14", "x14-2", "x14-1"))
    common = ["ECON 101D", "ECON 104D", "ECON 204D", "ECON 201D", "ECON 210D"]
    for raw in (bs, ab):
        require("Econ 204 must be completed before senior year" in raw and all(s in raw for s in common),
                "economics deadline")
    applied = ab.split("Choose ONE of the following:")[1].split("*The Applied Economics")[0]
    menu = list(dict.fromkeys(a + " " + b for a, b in re.findall(
        r"(Financial Economics|Economics) (\d{3}S?)", applied)))
    require("ECON 301D" in bs and "ECON 372/FECON 372" in finance and "maximum of two FINTECH" in finance,
            "economics concentration")
    return {"refs": ["x14", "x14-2", "x14-1"], "common_listed_core": common,
            "recommended_complete_before": "junior", "required_complete_before": "senior",
            "seniors_barred": "ECON 204", "upper_level": {"subjects": ["ECON", "FECON"],
            "levels": [300, 400], "minimum_each_level": 1, "approval_500_to_549": True},
            "bs": {"extra_core": "ECON 301D", "upper_count": 5},
            "ab": {"upper_count": 4, "choose_applied": 1, "applied_examples": menu,
                   "special_topics_490_approved_only": True},
            "finance": {"core_aliases": ["ECON 372", "FECON 372"], "electives": 3, "fintech_max": 2,
                        "fmkt_before_fall_2023_max": 1, "overlap_limits_by_cohort_review": True}}


def engineering(root, body):
    rows = [[text(n) for n in tr.xpath("./td|./th")] for tr in root("t12").xpath(".//table")[-1].xpath(".//tr")]
    require(len(rows) == 10 and rows[0][1] == "Prerequisite(s)" and not rows[3][1], "CEE prerequisites")
    require("completion of 34 courses" in body("t14") and "before junior year" in body("t14"), "ME")
    require("Fall 2025 matriculants" in body("t13"), "ECE applicability")
    return {"cee_bme": {"ref": "t12", "prior": {
        "EGR 244L": [["EGR 201L"], ["MATH 212"]], "CEE 463L": [["CEE 301L"]],
        "CEE 251L": [["EGR 201L"]], "CEE 469": [["CEE 461L"], ["CEE 463L"], ["CEE 462L"]],
        "BME 260L": [["MATH 212"], ["BIOLOGY 201L", "approved_equivalent"]],
        "BME 354L": [["BME 253L", "ECE 230L"], ["BME 271", "ECE 280L"]],
        "BME 271": [["BME 253", "ECE 230L"], ["MATH 216"]]},
        "prior_or_concurrent": {"CEE 301L": [["EGR 244L"], ["MATH 353"]]},
        "blank_prerequisite": ["CEE 462L"], "check_aliases": ["BME 253", "BME 253L"]},
        "me": {"ref": "t14", "total_courses": 34, "general": 19, "departmental": 15,
               "before_junior": "EGR 244L", "fall_only": ["ME 421L", "ME 431L"],
               "spring_only": ["EGR 244L", "EGR 224L", "ME 424L"]},
        "ece": {"ref": "t13", "handbook_fall_2026": "matriculated_from_fall_2025",
                "handbook_fall_2025": "matriculated_through_summer_2025",
                "extension_elective": {"choose": 1, "no_ap_or_ipc": True,
                    "no_other_department_independent_study": True,
                    "regular_300_plus": ["ECE", "BME", "MEMS", "CEE"],
                    "independent_300_plus": "ECE",
                    "listed_courses": ["BIOLOGY 201L", "BIOLOGY 202L", "BIOLOGY 203L", "BIOLOGY 275A",
                                       "CHEM 201DL", "CHEM 202DL", "CHEM 210DL", "PHYS 264L"],
                    "extra_option_300_plus_from_fall_2025_any": ["NW", "QC"],
                    "extra_option_300_plus_through_summer_2025": {"any": ["NS", "QS"], "without": "SS",
                        "departments": ["Biology", "Chemistry", "Computer Science", "Evolutionary Anthropology",
                                        "Mathematics", "Physics", "Psychology & Neuroscience", "Statistical Science"]}}}}


def build(root):
    def body(ref):
        return region(ref, root(ref))

    require("2 courses" in body("x3") and "Biology Electives (5 courses)" in body("x3"), "biology counts")
    require("Fall 2026 and Forward" in body("x34") and "matriculating F'25" in body("x34-1"), "psych cohorts")
    return {"mathematics": {"ref": "t8", **math(root("t8"))}, "economics": economics(body),
            **engineering(root, body), "psychology": {"ref": "x34", "from": "fall_2026",
            "ab": {"total": 11, "duke_minimum": 9}, "bs": {"total": 16, "duke_minimum": 14},
            "independent_study_limit": 2},
            "biology": {"ref": "x3", "core_total": 10, "letter_grade_in_major": True,
                        "gateway": ["BIOLOGY 201L", "BIOLOGY 202L"], "either_order": True,
                        "area_courses": 3, "one_per_area": True, "areas_no_double_use": True,
                        "electives": 5, "electives_at_200_or_above": 4},
            "idm": {"refs": ["t0", "t2", "t3", "t4"], "minimum_total": 14, "per_department": 7}}
