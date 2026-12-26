"""Partial subject-specific rules. Conflicting pages are kept distinct."""
from __future__ import annotations

import re

from ...plans.parse import text
from ...verify import require
from . import charts
from .profiles import labels


def physics(ref, get):
    root = get(ref)
    raw = text(root)
    require("minimum grade of C" in raw and "at least 2.000" in raw and "prior to Fall 2024" in raw,
            "physics grade rules")
    rules = []
    for line, li in enumerate(root.xpath(".//li"), 1):
        m = re.match(r"(.+?) \( (prereq|coreq) : ([^)]+)\)", text(li))
        if m:
            subjects = labels(m[1])
            require(subjects and len(m[3]) <= 65, "unknown physics entry")
            rules.append({"li": line, "applies_to_row": subjects, "type": m[2], "terms": m[3].split(", ")})
    return {"ref": ref, "major_gpa_min": 2, "required_grade_min": "C", "declaration_before_fall_2024": "C-",
            "apma_space_not_guaranteed": True, "relations": rules}


def ds_rules(get):
    summary, curriculum, details = (get("p26" + c) for c in "abc")
    require("4 core and 10 collaborative" in text(summary) and "open only to first-year" in text(summary)
            and "not double-count" in text(curriculum), "DS applicant and track scope")
    core = []
    for h in details.xpath(".//h3"):
        name = text(h).removesuffix(" Concentration")
        choices = []
        for li in h.getnext().xpath("./li"):
            raw = text(li)
            code, = labels(raw)
            require("3 credits" in raw, "core credits")
            choices.append({"code": code, "credits": 3, "topic_required": "recommender_systems"
                            if code == "DS 5520" else None})
        core.append({"name": name, "choices": choices})
    collab = {}
    for h in details.xpath(".//details"):
        name = text(h.xpath(".//h2")[0]).removesuffix(" Concentration")
        collab[name] = {"references": labels(text(h))}
    require(len(collab) == 10 and len(core) == 4, "track count")
    # References may include prerequisites or advice. Only selected, reviewed clauses are classified.
    collab["Analytical Accounting"].update(
        required_credits={"CGBM 2110": 1.5, "CGBM 2710": 1.5, "COMM 3110": 3, "COMM 3559": 3},
        topic_required={"COMM 3559": "financial_accounting_pathway"},
        prerequisite={"COMM 3110": ["COMM 3559"]}, check_before_cgbm_without="COMM 1800")
    collab["Astronomy"].update(
        first_one_of=["PHYS 1420", "PHYS 1425"], plus_lab=True, required=["ASTR 2110", "ASTR 2120", "ASTR 4140"],
        corequisite={"PHYS 1420": ["MATH 1320"]}, prerequisite={"PHYS 1425": ["MATH 1320"]},
        check_general_three_course_rule=True)
    collab["Economics"].update(
        minimum_courses=3, credits=9, prerequisite=["ECON 2010"], one_of=["ECON 3010", "ECON 3110"],
        one_of_grade_min="C+", additional_count=2, additional_levels=[3000, 4000])
    collab["Educational Analytics"].update(
        count=3, listed=["EDLF 2080", "EDLF 3700", "EDLF 3701", "EDLF 4110"], exact_choice_review=True)
    collab["Environmental Science"].update(
        one_bundle=[["EVSC " + str(n), "EVSC " + str(n+1)] for n in (2800, 3200, 3300, 3600)],
        electives=2, elective_levels=[3000, 4000, 5000])
    collab["Global Public Health"].update(
        choose=3, choices=["PHS 3050", "PHS 3102", "PHS 3104", "PHS 3620"], instructor_permission=True)
    collab["Human Movement and Physiology"].update(
        required=["KINE 2000"], electives=2, prerequisite={"KINE 3410": ["BIOL 3410", "BIOL 3420"],
                                                         "KINE 4600": ["KINE 3600"]})
    collab["Mathematics"].update(
        required=["MATH 1310", "MATH 1320"], recommended=["MATH 2310"],
        sequence=["linear_algebra", "math_3000", "math_4000_or_higher"])
    math = details.xpath(".//details")[7]
    suggestions = [labels(text(h)) for h in math.xpath(".//li")]
    require(len(suggestions) == 12, "mathematics proposed sequences")
    collab["Mathematics"]["suggested_alternatives_by_slot"] = [suggestions[i:i+3] for i in range(0, 12, 3)]
    collab["Neuroscience (NESC)"].update(
        sequence=[["BIOL 2100"], ["PSYC 3200", "BIOL 3050"], ["one_neuroscience_elective"]])
    collab["Public Policy & Leadership"].update(
        minimum_courses=3, credits=9, required=["LPPP 2200", "LPPP 3230"],
        one_of=["LPPL 3210", "LPPL 4660", "LPPP 4200"])
    exclusions = labels(text(curriculum).split("Data Science Minor (")[1].split(")")[0])
    require(exclusions == ["DS 2002", "DS 2003", "DS 2004", "DS 3001", "DS 4002"], "minor exclusions")
    return {"refs": ["p26a", "p26b", "p26c"], "sequence_years": [2, 3, 4], "apply_year": 1,
            "prerequisites": {"completed_or_in_progress": ["DS 1001", "DS 1002"], "concurrent_ok": True,
                              "credits_each": 3, "calculus_for_application": False,
                              "ds_1002_alternatives": {"course": ["CS 1110", "CS 1111", "CS 1112",
                                                                    "PHYS 1655", "CS 1113"],
                                                       "ap_computer_science_a": [4, 5],
                                                       "ib_hl_computer_science": [5, 6, 7]}},
            "minor_courses_excluded": exclusions, "core_or_advanced_credits": 9,
            "core_or_advanced_min_courses": 3, "cross_concentration_reuse": False,
            "core_selection_wording_conflict": True, "core": core, "collaborative": collab}


def human_biology(root):
    raw = text(root)
    require("Fall Term: PHS 3130" in raw and "Spring Term: PHS 4050" in raw and
            "PHS 4050 and PHS 3130 are only offered in the Fall and Spring" in raw, "HBIO review terms")
    return {"ref": "p46a", "core": ["RELG 2650", "PHS 3050", "BIOL 3000", "BIOL 3010"],
            "recommended_by_end_of_year2": ["RELG 2650", "PHS 3050"], "recommended_core_by_end_of_year": 3,
            "year3": {"terms_unresolved": True, "approved_equivalents": True,
                      "table": {"fall": "PHS 3130", "spring": "PHS 4050"},
                      "prose": {"fall": "PHS 4050", "spring": "PHS 3130"}},
            "year4": {"fall": ["HBIO 4810", "HBIO 4998"], "spring": ["HBIO 4820", "HBIO 4999"],
                      "credits_each": 2}}


def build(get):
    return {"ds": ds_rules(get), "biology": charts.BIO_RULES,
            "physics_ba": physics("p66a", get), "physics_bs": physics("p66b", get),
            "human_biology": human_biology(get("p46a")),
            "commerce": {"ref": "p23a", "prerequisites": ["COMM 1800", "ECON 2010"],
                         "first_writing_requirement": True, "years_of_program": 3},
            "french": {"ref": "p40a", "in_sample": {"FREN 3039": ["FREN 3031", "FREN 3030"]}},
            "latin_american": {"ref": "p52a", "option": "DMP", "year": 4,
                               "courses": ["LAST 4993", "LAST 4999"], "credits_each": 3},
            "political_thought": {"ref": "p68a", "year": 4, "thesis": ["PST 4998", "PST 4999"],
                                  "thesis_hours": 6, "with_workshops_hours": 8},
            "political_philosophy": {"ref": "p67b", "year3": "PPL 2010", "year4": "PPL 4010"},
            "medieval": {"ref": "p59a", "year2_advice": "MSP 3501"},
            "nursing": {"ref": "p64a", "route": "traditional_bsn", "clinical_rotation_year": 2,
                        "clinical_rotation_semester_within_year": 2},
            "bphm": {"ref": "p44a", "accepting_applications_at_snapshot": False, "uva_min": 60,
                     "degree": 120, "major_core": 33}}
