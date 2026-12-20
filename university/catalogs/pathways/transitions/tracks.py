"""Rule fragments, limited to published scope. No admissions, work or seat assignments."""
from __future__ import annotations

from ...verify import require
from .sources import MAJORS

# School requirement, interpretation and model assumptions are kept separate.
DDEP = {
    "identity": {"source": "index", "independent_major": False, "sequential": True, "minimum_years": 5},
    "usual_length": {"sources": ["manual:1", "ox", "bba"], "years": [5, 6], "emory_phase_years": 3},
    "standard_phases": {"source": "admit", "partner_years": 3, "tech_years": 2},
    "bba": {"source": "bba", "origin": ["Emory College", "Oxford College"],
            "first_major": "Goizueta Business School", "usual_transfer_after": "third_spring"},
    "before_tech": {"sources": ["manual:1", "advice"], "academic_credits": 100, "exclude": ["PE", "HLTH 100"],
                    "emory_major": True, "ger": True, "pre_engineering": True},
    "application_stage": {"handbook": {"source": "manual:5", "checklist_says_complete": True},
                          "advising": {"source": "advice", "suggested_max_in_progress": 2,
                                       "final_term": ["fall", "spring"], "summer_finish_target": "next_spring"},
                          "gt": {"source": "admit", "allowed_in_progress": [1, 2, 3],
                                 "after_gap_over_2_semesters": "reenroll_minimum_one_before_application"}},
    "gpa": {"sources": ["manual:1", "admit"], "scale": 4, "minimum_by_program": ["overall", "math_lab"],
            "expected_per_sequence": 3.0, "sequences": ["English Composition", "Mathematics", "Lab Sciences"]},
    "core_examples": {
        "source": "manual:2", "individual_equivalences": None,
        "Ethics": {"emory": ["PHIL 116", "PSYC 110", "PSYC 111", "PSYC 210"],
                   "tech": ["PHIL 3105", "PSYC 1101", "PSYC 2230"]},
        "Political Science & US History": {
            "emory": ["POLS 100", "POLS 101", "POLS 120", "HIST 202", "HIST 231", "HIST 232", "HIST 356"],
            "tech": ["POL 1101", "INTA 1200", "HIST 2111", "HIST 2112"]},
        "no_transfer_physics": ["Physics 141", "Physics 142"],
    },
    "transfer_review": {"sources": ["manual:3", "manual:5", "transfer"],
                        "engl_1102": {"evaluation_after_admission": True, "syllabus": True,
                                      "minimum_pages": 20, "primary_citations": 5},
                        "arche_applied_to_gt_max": 2, "ap_ib_documentation_required": True},
    "completion": {"source": "completion", "return_without_second_degree": "apply_to_emory_for_readmission"},
}
COOP = {
    "design": {"sources": ["coop", "student", "req"], "program_years": 5, "paid": True, "major_related": True,
               "full_time_work": True, "full_time_student": True, "same_employer": True,
               "work_phases": 3, "alternating": True, "placement_form_each": True},
    "registration": {"source": "req", "first_academic_year_block": ["fall", "spring"],
                     "incoming_transfer": "advisor_approval", "minimum_gpa": 2.0,
                     "good_standing": True, "academic_exception": "advisor_approval",
                     "generic_internship_or_coop_min_weekly_hours": 10},
    "academic_load": {"source": "catalog", "field": "Effort 6 (Cooperative Option)", "edition": "2026-2027",
                      "codes": ["CO-OP 2000", "CO-OP 4000"], "audit_hours": 12, "min_weekly_hours": 36,
                      "required_terms": {"regular": 2, "summer": 1}, "minimum_weeks": {"regular": 14, "summer": 8}},
    "credit": {"source": "student", "degree_credit_hours": 0},
}
ALTERNATIVES = {
    "MATH 1553": {"source": "matrix", "row_label": ["MATH 1553", "MATH 1554"]},
    "CHEM 1310": {"source": "matrix", "where": "chem_choice", "options": ["CHEM 1310", "CHEM 1211K"]},
}
PROFILES = {"ddep": DDEP, "coop": COOP, "tech_choices": ALTERNATIVES}


def application_review(major, *, overall, math_lab, in_progress):
    """Compare two GPA floors and three timing signals without predicting admission."""
    require(major in MAJORS, "unknown major")
    require(in_progress is None or type(in_progress) is int and in_progress >= 0, "invalid pending count")
    threshold = MAJORS[major][2]
    floors = []
    for value in (overall, math_lab):
        require(value is None or type(value) in (int, float) and 0 <= value <= 4, "invalid GPA")
        floors.append(None if value is None else value >= threshold)
    timing = DDEP["application_stage"]
    if in_progress is None:
        flags = dict.fromkeys(timing)
    else:
        flags = {"handbook": in_progress == 0,
                 "advising": in_progress <= timing["advising"]["suggested_max_in_progress"],
                 "gt": in_progress == 0 or in_progress in timing["gt"]["allowed_in_progress"]}
    return {"gpa_floor": threshold, "overall": floors[0], "math_lab": floors[1],
            "within_pending_counts": flags, "admission": None}


def registration(*, term, first_year, transfer, gpa, good_standing, approval):
    """Check the Career Center's conditional registration rules separately from work hours."""
    require(term in ("fall", "spring", "summer"), "term")
    require(all(x is None or type(x) is bool for x in (first_year, transfer, good_standing, approval)),
            "invalid status")
    require(gpa is None or type(gpa) in (int, float) and 0 <= gpa <= 4, "invalid GPA")
    rules = COOP["registration"]
    if first_year and transfer is False and term in rules["first_academic_year_block"]:
        return "first_year_block"
    if transfer is None or (not transfer and first_year is None and term in rules["first_academic_year_block"]):
        return "unverified"
    if transfer or good_standing is False or (gpa is not None and gpa < rules["minimum_gpa"]):
        return "advisor_exception_only" if approval is True else "approval_needed"
    if gpa is None or good_standing is None:
        return "unverified"
    return "published_gate_only"


def rotations(calendar):
    """Test a three-rotation work-study window. The supplied window starts and ends with work.

    The list must give consecutive semesters. No entry or exception is fabricated if
    a required value is missing. Extra rotations and nonstandard windows need review.
    """
    require(isinstance(calendar, list) and all(type(row) is dict for row in calendar), "term rows required")
    terms = ("fall", "spring", "summer")
    missing, invalid = set(), set()
    work = []
    for i, row in enumerate(calendar):
        require(row.get("term") in terms and row.get("kind") in ("study", "work"), "invalid term")
        if i and terms[(terms.index(calendar[i - 1]["term"]) + 1) % 3] != row["term"]:
            raise ValueError("supply consecutive terms")
        if row["kind"] == "work":
            work.append(row)
    if len(work) != COOP["design"]["work_phases"]:
        return {"checks": "outside_scope", "missing": [], "issues": [], "audit_hours": None, "credits": None}
    if not calendar or calendar[0]["kind"] != calendar[-1]["kind"] or calendar[0]["kind"] != "work":
        raise ValueError("supply only the window between first and third work terms inclusive")
    if any(a["kind"] == b["kind"] for a, b in zip(calendar, calendar[1:])):
        invalid.add("alternation")
    limits = COOP["academic_load"]
    if sum(x["term"] == "summer" for x in work) != limits["required_terms"]["summer"]:
        invalid.add("summer_count")
    for i, row in enumerate(work):
        kind = "summer" if row["term"] == "summer" else "regular"
        for field, minimum in (("weeks", limits["minimum_weeks"][kind]), ("hours", limits["min_weekly_hours"])):
            value = row.get(field)
            if value is None:
                missing.add(f"{i + 1}.{field}")
            else:
                require(type(value) in (int, float) and value >= 0 and value < float("inf"), "invalid workload")
                if value < minimum:
                    invalid.add(f"{i + 1}.{field}")
        for field in ("paid", "major_related", "placement_form"):
            value = row.get(field)
            if value is None:
                missing.add(f"{i + 1}.{field}")
            else:
                require(type(value) is bool, "invalid condition")
                if value is False:
                    invalid.add(f"{i + 1}.{field}")
        if not row.get("employer_key"):
            missing.add(f"{i + 1}.employer_key")
        else:
            require(type(row["employer_key"]) is str, "anonymous employer key required")
    if len({row["employer_key"] for row in work if row.get("employer_key")}) > 1:
        invalid.add("employer_changed")
    clear = not (invalid or missing)
    return {"checks": "issues" if invalid else "unverified" if missing else "rotation_shape_only",
            "issues": sorted(invalid), "missing": sorted(missing),
            "audit_hours": limits["audit_hours"] * len(work) if clear else None,
            "credits": COOP["credit"]["degree_credit_hours"] * len(work) if clear else None}
