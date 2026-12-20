"""Structured policy fragments from the public Emory College catalogue."""
from __future__ import annotations

import re

from ...verify import require


def institution(degree, load):
    require(len(degree) == 14 and "Fall 2022" in degree[6] and "Fall 2023" in degree[7],
            "declaration edition")
    require("12 to 19 hours" in load[0] and "3.5" in load[3] and "22 credit hours" in load[3]
            and "Maymester" in load[6], "load policy")
    return {
        "degree": {
            "blocks": [1, 14], "academic_hours_min": 124, "pe_hours": 2, "personal_health_hours": 1,
            "ger_by_entry": [{"through": "Fall 2022", "version": "Gold", "edition": 2009},
                             {"from": "Fall 2023", "version": "Blue", "edition": 2023}],
            "major_minor_min_gpa": 2.0, "allowed_major_minor_counts": [[1, 0], [2, 0], [1, 1]],
            "bba_ecas_concentrations_max": 1,
            "first_year_entry_declaration_after_semester": 1,
            "declaration_deadline_regular_semesters": {"first_year": 4, "oxford_graduate_in_ecas": 1,
                                                       "transfer": 2},
            "add_or_change_approval_at_earned_hours": 90, "add_or_change_approval": ["oue", "department"],
            "requirements_vintage_default": "declaration", "petition_for_different_requirements": True},
        "load": {
            "blocks": [1, 7], "ordinary_semester_hours": [12, 19], "average_for_8_semesters": [15, 17],
            "full_time_min": 12, "approved_final_semester_exception": {"underload": True, "max": 22},
            "underload_accommodations": True, "overload": {"gpa_min": 3.5, "hours_max": 22,
                                                            "no_outstanding_incomplete": True},
            "excluded_from_19_but_included_in_22": ["applied_music", "pe"],
            "summer": {"maymester_max_courses": 1, "session_1_hours_max": 8, "session_2_hours_max": 8,
                       "if_maymester_then_session_1_pe_only": True}}}


def economics(rows):
    """The optional Public Policy specialization cites ECON 494, a later grading note cites 394."""
    require(rows[7] == "Areas of Specialization" and rows[57] == "Additional Information"
            and "Econ 494" in rows[55] and "Economics 394" in rows[63], "economics note numbering")
    starts = [i - 1 for i, t in enumerate(rows, 1) if t == "Four courses to include:"]
    require(len(starts) == 9, "specialization count")
    areas = []
    for i, stop in zip(starts, starts[1:] + [58]):
        groups = []
        for n in range(i + 2, stop):
            t = rows[n - 1]
            nums = re.findall(r"\b\d{3}\b", t)
            g = {"n": n, "choose": 2 if t.startswith(("TWO", "Either TWO")) else 1}
            if "at or above the 300-level" in t:
                g["level_min"] = 300
            else:
                if n == 56:
                    require(nums.pop() == "494", "semester alternative")
                    g["or_credits"] = {"course": "ECON 494", "hours": 6}
                g["courses"] = ["ECON " + num for num in nums]
                require(g["choose"] <= len(nums), "empty electives")
            groups.append(g)
        require(sum(g["choose"] for g in groups) == 4, "specialization slots")
        areas.append({"heading": i, "area": rows[i - 1], "groups": groups})
    return {"blocks": [1, 66], "required": ["MATH 111", "ECON 101", "ECON 112", "ECON 201", "ECON 212",
                                               "ECON 220", "ECON 320"],
            "elective_levels": [[200, 300, 400], [300, 400], [400], [400]],
            "prerequisites": {"ECON 112": ["ECON 101"], "higher_numbered": ["ECON 101", "ECON 112"]},
            "substitute_for_101": "FIN 201", "ap_exemptions_max": 2, "letter_grade_default": True,
            "special_grading": {"ECON 394": "S/U", "ECON 449": "S/U"},
            "non_emory_overseas_approval": True, "non_emory_overseas_hours_max": 8,
            "washington_semester_number_disagreement": [56, 64], "optional_areas": areas}


def cs(rows):
    require(len(rows) == 33 and "AI Concentration" in rows[15], "CS version")
    core = [r.upper() for r in rows[1:11]]
    require(core == [r.upper() for r in rows[16:26]] and all(
        re.fullmatch(r"(?:MATH|CS) [0-9]{3}", r) for r in core), "CS shared courses")
    return {"blocks": [1, 33], "shared": core,
            "variants": [
                {"name": "BS", "choose_one_per_group": [["CS 370", "CS 371W"],
                                                         ["CS 325", "CS 329", "CS 334", "CS 377"]],
                 "additional_cs_300": 3, "additional_cs_400": 3,
                 "math_in_place_of_one_300": ["MATH " + x for x in re.findall(r"Math (\d{3})", rows[13])]},
                {"name": "BS with AI Concentration", "required": ["CS 371W", "CS 325", "CS 329", "CS 334"],
                 "choose_two": ["CS 442", "CS 443", "CS 444", "CS 470"],
                 "additional_cs_300": 1, "additional_cs_400": 1,
                 "math_in_place_of_one_300": ["MATH " + x for x in re.findall(r"Math (\d{3})", rows[30])]}]}


def details(label, rows):
    if label == "Engineering Sciences (BS)":
        require(rows[1] == "Core (34 credits):" and "core plus one track" in rows[12]
                and len(rows) == 16, "engineering track basis")
        return {"blocks": [2, 16], "core_hours": 34,
                "core": ["CHEM 150", "CHEM 150L", *rows[3:12]], "choose_tracks": 1,
                "tracks": [
                    {"name": "Engineering Physics", "hours": [27, 28], "block": 14,
                     "required": ["PHYS " + t for t in "234 253 361 365 421 444W 461".split()],
                     "electives": 1, "elective_menu_incomplete": True},
                    {"name": "Materials Science", "hours": [27, 28], "block": 15,
                     "required": ["CHEM 202", "CHEM 202L", "CHEM 203", "CHEM 203L"],
                     "paths": [{"hours": 11, "required": ["CHEM 205", "CHEM 205L", "CHEM 333"],
                                "lab_notation_to_review": ["CHEM 335L", "CHEM 371L/330L"]},
                               {"hours": 12, "required": ["PHYS 253", "PHYS 421", "PHYS 444W"]}],
                     "electives": 2, "research_495_or_499_max": 1,
                     "menu": re.findall(r"(?:CHEM|PHYS) \d{3}", rows[14].split("electives from ")[1])},
                    {"name": "Geoscience", "hours": [30, 30], "block": 16,
                     "one_of_each": [["ENVS 120", "ENVS 130"], ["ENVS 131", "ENVS OX 131Q"]],
                     "required": ["ENVS 331", "PHYS 253", "PHYS 421"], "electives": 5,
                     "lab_min": 1, "lab_if_paired": ["ENVS 347", "ENVS 347L"],
                     "one_of_max": ["ENVS 399", "ENVS 494", "ENVS 498", "ENVS 499", "PHYS 495", "PHYS 499"]}]}
    if label == "Economics (BA)":
        return economics(rows)
    if label == "Computer Science (BS)":
        return cs(rows)
    if label in {"Biology (BA)", "Biology (BS)"}:
        i = 1 if label.endswith("(BA)") else 4
        result = re.search(r"requires at least (\d+) credit hours", rows[i - 1])
        require(result and "eleven biology classes totaling 30 hours" in rows[i - 1], "Biology minimum")
        return {"note": i, "body_minimum_hours": int(result[1]), "biology_courses_min": 11,
                "biology_hours_min": 30, "different_published_quantities": True}
    if label in {"Chemistry (BA)", "Chemistry (BS)"}:
        i = 11 if label.endswith("(BA)") else 12
        require("AP or IB" in rows[i - 1] and "202Z + 202ZL" in rows[i]
                and "203Z + 203ZL" in rows[i] and "CHEM 202 + 202L" in rows[i + 1], "chemistry entry")
        return {"blocks": [i, i + 2], "entry_credit": {"course": "CHEM 150", "via_one_of": ["AP", "IB"]},
                "conditional_routes": [
                    [{"year": 1, "season": "fall", "courses": ["CHEM 202Z", "CHEM 202ZL"]},
                     {"year": 1, "season": "spring", "after_passing_previous": True,
                      "courses": ["CHEM 203Z", "CHEM 203ZL"]},
                     {"year": None, "season": None, "courses": ["CHEM 204", "CHEM 204L"]}],
                    [{"year": 1, "season": "spring", "courses": ["CHEM 202", "CHEM 202L"]}]]}
    return None
