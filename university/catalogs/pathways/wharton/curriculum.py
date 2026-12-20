"""Shared single-degree program, sample sequence, and selected enrollment constraints."""
from __future__ import annotations

import re

from ...plans.parse import text
from ...verify import require
from .rules import RULES, blocks, codes, reference_blocks


def menu(doc, source):
    lines = blocks(doc(source))
    begin = next(i for i, t in enumerate(lines) if t.startswith("Approved courses:")) + 1
    result = []
    for n, row in enumerate(lines[begin:], begin + 1):
        if row.startswith("¹"):
            break
        heading = row.split(":")[0]
        labels = codes(heading)
        if labels:
            result.append({"n": n, "labels": labels, "no_longer_offered": "no longer offered" in row.lower(),
                           "cu_if_marked": 0.5 if "0.5 CU" in row else None})
            if source == "gebs" and labels == ["MGMT 2150"]:
                require("³" in row and "MGMT 2090" in lines[-1] and "prior to Spring 2027" in lines[-1],
                        "course renumbering note")
                result[-1]["prior_to_spring_2027"] = "MGMT 2090"
    require(len(result) == {"gebs": 12, "tia": 26}[source], "approved menu")
    return {"source": source, "cu": 1, "undergraduate_level": True, "letter_grade": True,
            "no_double_count": True, "recommended_from_year": 2, "menu": result}


def capstones(doc):
    lines = blocks(doc("senior"))
    require(lines[12] == "Fall" and lines[20] == "Spring" and lines[26] == "Dual-Degree Students"
            and "fall 2027 and beyond" in lines[11] and "Fall 2026" in lines[16], "capstone rules")
    options = []
    for n in [*range(14, 21), *range(22, 27)]:
        body = lines[n - 1]
        labels = codes(body.split(":")[0])
        option = {"n": n, "labels": labels, "season": "fall" if n <= 20 else "spring"}
        if labels == ["WH 2991", "WH 3991"]:
            option["thesis_second_semester_only"] = True
        else:
            require(len(labels) == 1, "course option")
            cu = re.search(r"\(([01]\.[05]) CU", body)
            require(cu, "course units")
            option["cu"] = float(cu[1])
        pre = codes(body.split("prerequisite", 1)[1]) if "prerequisite" in body else []
        if pre:
            any_groups = [pre]
            if n in (15, 16):
                require(pre == ["FNCE 1000", "FNCE 1008", "FNCE 1010", "FNCE 1018"], "finance groups")
                any_groups = [pre[:2], pre[2:]]
            if n == 25:
                require(pre[6:] == ["STAT 4050", "STAT 4700", "STAT 4710"], "statistics groups")
                any_groups = [pre[:6], pre[6:]]
            option["additional_pre_all_of_any"] = any_groups
        if n == 17:
            option["not_offered"] = ["Fall 2026"]
        if n == 24:
            option["eligibility_one_of"] = ["STAT concentrator", "BUAN concentrator", "DATS minor"]
        options.append(option)
    return {"source": "senior", "common_pre": ["WH 1010", "WH 2010", "MGMT 3010"],
            "additional_pre_from_fall_2027": "all_business_fundamentals", "cu_for_requirement": 0.5,
            "grade_required": True, "options": options,
            "no_longer_fulfills_from_fall_2026": ["MGMT 3880"]}


def core(doc):
    headings = [text(e) for e in doc("fundamentals").xpath("//main//h4")]
    require(len(headings) == 10 and "11 required courses" in blocks(doc("fundamentals")), "fundamentals")
    require("no longer offered" in blocks(doc("math"))[10], "retired math option")
    require("37 course units" in blocks(doc("curriculum"))[0] and
            "prior to fall 2017" in text(doc("curriculum").xpath("//main")[0]), "curriculum scope")
    return {
        "degree": "BS in Economics", "basis": "single_degree", "pre_fall_2017_excluded": True,
        "exclude_special_and_coordinated_programs": True,
        "minimum_cu": 37, "standard_semester_cu": [4, 5],
        "declaration": {"source": "index", "min": 1, "max": 2, "first_eligible_semester": 4,
                        "after_majority_of_fundamentals": True, "required_at_penn": True,
                        "pass_fail_allowed": False, "minimum_concentration_gpa": 2.5,
                        "course_reuse_across_concentrations": False, "secondary_breadth_overlap_course_max": 1},
        "econ": {"course": "BEPP 1000", "year": 1, "season": "fall", "grade_required": True,
                 "ap_waivers_needed": ["ECON 0100", "ECON 0200"],
                 "if_only_one_waiver": {"ECON 0100": ["ECON 0200", "ECON 0110"],
                                        "ECON 0200": ["ECON 0100", "ECON 0110"]}},
        "math": {"one_of": ["MATH 1070", "MATH 1400"], "no_longer_offered": ["MATH 1100"],
                 "grade_required": True, "ib_math_aa_hl_7_waives_pre_only": "MATH 1400",
                 "ap_statistics_5_satisfies": "STAT 1010"},
        "fundamentals": {
            "published_count": 11, "all_of": ["ACCT 1010", "ACCT 1020", "FNCE 1000", "FNCE 1010",
                                              "MGMT 1010", "MKTG 1010", "OIDD 1010"],
            "one_of": [["BEPP 2500", "ECON 2100"], ["LGST 1000", "LGST 1010"]],
            "statistics_paths": [["STAT 1010", "STAT 1020"], ["STAT 4300", "STAT 4310"],
                                 ["ESE 3010", "ESE 4020"]],
            "standard_statistics_pre_one_of": ["MATH 1400", "MATH 1070"],
            "incompatible_credit": [["BEPP 2500", "ECON 2100"], ["FNCE 1010", "ECON 2200"],
                                    ["STAT 1010", "STAT 1110"]],
            "after_econ_2200": {"substitution": "upper_level_finance_elective",
                                "cannot_count_for_finance_concentration": True},
            "first_semester_prohibited": ["BEPP 2500", "ECON 2100"],
            "from_year_2": ["FNCE 1000", "FNCE 1010"], "from_first_spring": ["OIDD 1010"],
            "recommend_after_first_semester": ["MKTG 1010"], "fall_scarcity": ["MGMT 1010", "MKTG 1010"]},
        "mgmt_policy": {"course": "MGMT 1010", "rising_senior_registration_priority_advised": 1,
                        "senior_restriction_lifts_weeks_before_semester": 1,
                        "rising_junior_registration_year_advised": 3},
        "writing": {"critical_writing_seminars": 1}, "leadership": {"WH 1010": 0.5, "WH 2010": 0.5,
                                                                    "MGMT 3010": 0.5},
        "senior": capstones(doc), "gebs": menu(doc, "gebs"), "tia": menu(doc, "tia"),
        "breadth_cu": 3, "concentration_cu": 4, "language_competency": True,
        "las": {"cu": 7, "cu_min": {"H": 1, "NSME": 1, "SS": 1}}, "electives_cu": 5,
        "citations": {k: reference_blocks(blocks(doc(k))) for k in ("curriculum", "sample", *RULES,
                                                                     "mgmt_policy")}}


def sequence(doc):
    rows = blocks(doc("sample"))
    require([rows[j - 1] for j in [2, 3, 21, 38, 39, 46, 51, 53]] == [
        "First Year", "Fall", "Spring", "Second Year", "Fall", "Spring", "Third Year", "Fourth Year"],
        "sample template")
    fall, spring = codes(rows[13]), codes(rows[22])
    require(fall == ["MATH 1300"] + spring and len(spring) == 6, "semester recommendations")
    options = [codes(t) for t in rows[25:30]]
    require([len(g) for g in options] == [1, 2, 1, 1, 1] and "MGMT 3010" in rows[51], "spring options")
    return [
        {"year": 1, "season": "fall", "source_blocks": [3, 20], "coded": ["WH 1010", "BEPP 1000"],
         "math_or_statistics": fall, "other_course_count": [2, 3],
         "other_possibilities": ["language", "writing", "las", "LGST 1000", "LGST 1010"]},
        {"year": 1, "season": "spring", "source_blocks": [21, 37], "math_or_statistics": spring,
         "fundamental_count": [2, 2], "fundamental_options": options,
         "other_course_count": [1, 2], "other_possibilities": ["language", "writing", "las"]},
        {"year": 2, "season": "fall", "source_blocks": [39, 45], "coded": ["WH 2010"],
         "fundamental_count": [2, 3], "other_course_count": [1, 2], "other_possibilities": ["gebs", "tia"]},
        {"year": 2, "season": "spring", "source_blocks": [46, 50], "fundamental_count": [2, 3],
         "other_course_count": [1, 2], "other_possibilities": ["gebs", "tia"]},
        {"year": 3, "season": None, "source_blocks": [51, 52], "coded": ["MGMT 3010"],
         "other_possibilities": ["concentration", "minor", "study_abroad"]},
        {"year": 4, "season": None, "source_blocks": [53, 54], "other_possibilities": ["senior"]}]
