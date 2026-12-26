"""Berkeley Fall 2026: auditable prerequisites, recommendations and exceptions.

The course-label screen is descriptive. A missing catalog label is not a
registration refusal and a match supplies neither seats nor permission.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
import json
import re

from . import berkeley_catalog as catalog, berkeley_enrollment as enrollment

EE_POLICY = "https://eecs.berkeley.edu/resources/undergrads/faqs/getting-into-ee-classes/"
EE_PROGRAM = "https://eecs.berkeley.edu/resources/undergrads/eecs-2/degree-reqs-lowerdiv-2/"
ECON_PROGRAM = "https://econ.berkeley.edu/undergraduate/program/major-requirements"
CODE = re.compile(r"[A-Z]+ [A-Z0-9]+")
GRADES = "F D- D D+ C- C C+ B- B B+ A- A A+".split()


def _r(*prior,recommended=(),no_credit=(),notes=(),concurrent=(),advisory_co=()):
    """All prior groups apply. Within each group, any listed code is a literal match."""
    clauses = [[p] if isinstance(p,str) else list(p) for p in prior]
    return dict(prior_all=clauses,recommended=list(recommended),no_credit_after=list(no_credit),
                review=list(notes),concurrent_instead=list(concurrent),
                suggested_concurrent=list(advisory_co))


_INTRO = ("ECON 1","ECON 2")
_CALC1 = ("MATH 51","MATH 16A")
_CALC2 = ("MATH 52","MATH 16B")
_STATS = ("STAT 20","STAT 21","STAT W21","STAT 88","STAT 131A","STAT 135")
_EQ = ("equivalent_background_review",)
_CONSENT = ("alternative_instructor_consent",)
_CIRCUITS = ("ELENG 66","ELENG 64")

# Authority: each course's own P63 URL. No missing prerequisites are invented.
# Department-specific Fall instructions are joined separately in rules().
_RULES = {
    "ECON 2":_r(no_credit=("ENVECON 1","ECON 3","ECON 1")),
    "ECON C3":_r("MATH 32",notes=("check_legacy_math_number",)),
    "ECON 100A":_r((*_INTRO,"ECON C3","ENVECON 1"),_CALC1,_CALC2,notes=_EQ,
                   no_credit=("ECON 101A","UGBA 101A","ECON S100A")),
    "ECON 100B":_r(_INTRO,_CALC1,no_credit=("ECON 101B","UGBA 101B","ECON S100B")),
    "ECON 101A":_r(_INTRO,"MATH 53",notes=_EQ+_CONSENT,no_credit=("ECON 100A","UGBA 101A")),
    "ECON 101B":_r(_INTRO,"MATH 51","MATH 52"),
    "ECON 119":_r(("ECON 100A","ECON 101A")),
    "ECON 130":_r(_INTRO),
    "ECON 131":_r(notes=("prerequisite_group_labels_not_visible",)),
    "ECON 139":_r(("ECON 100A","ECON 101A"),recommended=("MATH 54","STAT 20"),
                  notes=_EQ+("math_linear_algebra_part_only",)),
    "ECON 140":_r(_INTRO,_STATS,no_credit=("ECON 141",),notes=_EQ),
    "ECON 141":_r(_INTRO,_STATS,"MATH 53","MATH 54",no_credit=("ECON S141","ECON 140"),notes=_EQ),
    "ECON 165":_r(("ECON 100B","ECON 101B"),("ECON 140","ECON 141","ENVECON C118","IAS C118")),
    "STAT 135":_r(("STAT 134","STAT 140"),("MATH 54","ELENG 16A","STAT 89A","MATH 110"),
                  advisory_co=("STAT 133",),notes=_EQ+("verify_eleng_16a_label",)),
    "STAT 151A":_r("STAT 135",recommended=("STAT 133",),notes=("recommended_label_vs_all_heading",)),
    "MATH 3":_r(notes=("three_years_school_math","verify_old_credit_label_32")),
    "MATH 10A":_r(notes=("three_and_half_years_school_math_trig_analytic_geometry",)),
    "MATH 16A":_r(notes=("three_years_school_math_with_trig",)),
    "MATH 16B":_r("MATH 16A"),
    "MATH 51":_r(notes=("three_and_half_years_school_math_trig_analytic_geometry","prior_exam_credits_review")),
    "MATH 52":_r("MATH 51",notes=("credit_rule_references_old_label_1b",)),
    "MATH 53":_r("MATH 52",notes=("legacy_1b_n1b_review",)),
    "MATH 54":_r(("MATH 52","MATH 10B","MATH N10B"),notes=("legacy_1b_n1b_review",),
                 no_credit=("MATH H54","MATH N54","MATH W54","MATH 56")),
    "MATH 55":_r(recommended=("MATH 51","MATH 52"),notes=("mathematical_maturity",)),
    "MATH 104":_r("MATH 53","MATH 54","MATH 55",notes=("proofs_equivalent_review",)),
    "MATH 110":_r(("MATH 54","MATH 56"),recommended=("MATH 55","MATH 74"),
                  notes=_EQ+("proofs_recommendation_or_group_review",)),
    "MATH 125A":_r("MATH 104","MATH 113",notes=_CONSENT),
    "MATH 142":_r("MATH 104","MATH 113"),
    "COMPSCI 47A":_r("COMPSCI 61B","COMPSCI 9D",notes=("consent_needed",)),
    "COMPSCI 47B":_r("COMPSCI 9G",notes=("data_structures_course","consent_needed")),
    "COMPSCI 47C":_r("COMPSCI 9C",notes=("assembly_and_interrupt_handling","consent_needed"),
                     no_credit=("COMPSCI 61C","COMPSCI 61CL")),
    "COMPSCI 61A":_r(("MATH 1A","MATH 10A","MATH 16A"),concurrent=("MATH 1A",),
                     notes=("programming_background_ap_cs_3_level","math_1a_legacy_label"),
                     no_credit=("COMPSCI 47A","COMPSCI 61AS","COMPSCI W61A")),
    "COMPSCI 61B":_r(("COMPSCI 61A","COMPSCI 88","ENGIN 7"),no_credit=("COMPSCI 61BL","COMPSCI 47B")),
    "COMPSCI 61C":_r("COMPSCI 61A",("COMPSCI 61B","COMPSCI 61BL"),notes=("programming_experience_alternative",)),
    "COMPSCI 70":_r(notes=("mathematical_maturity","programming_experience")),
    "COMPSCI 152":_r("COMPSCI 61C"),
    "COMPSCI 160":_r(("COMPSCI 61B","COMPSCI 61BL")),
    "COMPSCI 164":_r("COMPSCI 61B","COMPSCI 61C"),
    "COMPSCI 168":_r("COMPSCI 61B",recommended=("COMPSCI 61C",)),
    "COMPSCI 169A":_r(("COMPSCI C88C","DATA C88C","COMPSCI 61A","COMPSCI 47A"),
                      ("COMPSCI 61B","COMPSCI 61BL","COMPSCI 47B"),no_credit=("COMPSCI 169","COMPSCI W169A")),
    "COMPSCI 170":_r("COMPSCI 61B","COMPSCI 70"),
    "COMPSCI 171":_r("COMPSCI 70"),
    "COMPSCI 180":_r("COMPSCI 61B","MATH 53",("MATH 54","MATH 56","MATH 110","ELENG 66"),
                     advisory_co=("COMPSCI C182","COMPSCI 189")),
    "COMPSCI 184":_r("COMPSCI 61B",("MATH 54","MATH 110"),notes=("cpp_and_math_competence",)),
    "COMPSCI 186":_r(("COMPSCI 61C","COMPSCI 47C"),notes=("transfer_47c_concurrent_exception",),
                     no_credit=("COMPSCI W186",)),
    "COMPSCI 188":_r("COMPSCI 61A","COMPSCI 61B","COMPSCI 70"),
    "COMPSCI 189":_r("MATH 53","MATH 54","COMPSCI 70",notes=_CONSENT),
    "COMPSCI C182":_r("MATH 53","MATH 54","COMPSCI 61B",("COMPSCI 70","STAT 134"),
                      recommended=("COMPSCI 189",),notes=("credit_rule_mentions_182_without_c",)),
    "COMPSCI 194":_r(notes=("consent_needed",)),
    "ELENG 105":_r(*_CIRCUITS,no_credit=("ELENG 240A","ELENG 140")),
    "ELENG 113":_r("ELENG 108"),
    "ELENG 118":_r("MATH 53",notes=("review_alternatives_eleng_64_and_66_or_math_54",)),
    "ELENG 121":_r(*_CIRCUITS,"COMPSCI 70",recommended=("ELENG 120",)),
    "ELENG 140":_r("ELENG 105"),
    "ELENG 143":_r("PHYSICS 7B",notes=("review_fall_physics_5b_bl_branch",)),
    "ELENG 156":_r(notes=("engineering_or_stem_or_math_background_and_consent",)),
    "ELENG 194":_r(notes=("review_senior_course_list_or_consent",)),
    "ELENG 39":_r(notes=("freshman_sophomore_priority",)),
    "EECS 116":_r(("EECS C106A","BIOE C106A","ME C106A","EECS C206A"),notes=_EQ+("expected_background",)),
    "EECS 126":_r(recommended=("COMPSCI 70",),notes=("linear_algebra_familiarity",)),
    "EECS 127":_r(*_CIRCUITS,notes=_CONSENT),
    "EECS 144":_r("ELENG 66","COMPSCI 70",recommended=("ELENG 64","COMPSCI 61C")),
    "EECS 149":_r("COMPSCI 61C","COMPSCI 70",*_CIRCUITS,
                  notes=_CONSENT+("catalog_repeats_66_department_lists_64_and_66",)),
    "EECS 151":_r(*_CIRCUITS),
    "EECS 151LA":_r("COMPSCI 61C",*_CIRCUITS,"ELENG 105"),
    "EECS 151LB":_r(*_CIRCUITS,"COMPSCI 61C",recommended=("ELENG 105",)),
    "EECS 183":_r(("COMPSCI C182","COMPSCI 188","COMPSCI 189"),no_credit=("COMPSCI 288",),
                  notes=("review_fall_cs182_label_without_c","neural_network_background")),
    "EECS C106A":_r(notes=("linear_algebra_and_python_background","software_and_linux_preferred")),
    "EECS C128":_r("ELENG 66",recommended=("MATH 110","ELENG 120"),advisory_co=("ELENG 120",),
                   notes=("math_110_example_of_linear_algebra",)),
    "EECS C191A":_r(("ELENG 66","PHYSICS 89","MATH 54"),notes=_EQ+("quantum_or_discrete_background",)),
}
for suffix in "74 118 126 128A H104".split():
    _RULES["MATH "+suffix] = _r("MATH 53","MATH 54")
for suffix in "113 H113".split():
    _RULES["MATH "+suffix] = _r("MATH 54","MATH 55",notes=_EQ)
for suffix in "140 185 H185".split():
    _RULES["MATH "+suffix] = _r("MATH 104")
for suffix in ("161","162"):
    _RULES["COMPSCI "+suffix] = _r("COMPSCI 61B","COMPSCI 61C","COMPSCI 70")
for dept in ("COMPSCI","ELENG"):
    _RULES[dept+" 198"] = _r(notes=("gpa_at_least_2_and_60_completed_units",))
for suffix in ("64","66"):
    _RULES["ELENG "+suffix] = _r("MATH 54")
for suffix in ("120","130","147","C145B"):
    _RULES["ELENG "+suffix] = _r(*_CIRCUITS)


def _labels(values):
    if isinstance(values,str):
        raise ValueError("Supply a collection, not a course string")
    result = set(values)
    if any(not isinstance(c,str) or not CODE.fullmatch(c) for c in result):
        raise ValueError("Use exact upper-case school course labels")
    return result


def rules():
    references = {}
    for row in catalog.sources():
        references.setdefault(row["course"],{})[row["source"]] = row["url"]
    special = {row["course"]:row for row in enrollment.rules()}
    for course,rule in sorted(_RULES.items()):
        if course not in references:
            raise ValueError("Missing independent course source")
        note = special.get(course,{})
        conditions = note.get("conditions",{})
        is_eecs = course.startswith(("COMPSCI ","EECS ","ELENG "))
        policy = EE_POLICY if is_eecs else None
        stage = (conditions.get("enforcement") or conditions.get("prerequisite_enforcement")
                 or ("department_guidance_only" if is_eecs else "unverified"))
        for group in rule["prior_all"]:
            if not group or len(group)!=len(_labels(group)):
                raise ValueError("Invalid alternative group")
        for field in ("recommended","suggested_concurrent","concurrent_instead","no_credit_after"):
            _labels(rule[field])
        yield dict(course=course,**deepcopy(rule),references=references[course],term="2026-fall",
                   term_source=note.get("source"),term_conditions=deepcopy(conditions),
                   department_guidance=policy,check_stage=stage,checked=catalog.CHECKED,
                   enrolled=None,seats=None,prerequisite_clearance=None)


def _gaps(clauses,passed):
    return [group for group in clauses if not set(group).intersection(passed)]


def _grade_signal(alternatives,passed,grades,minimum):
    if not minimum:
        return None
    choices = set(alternatives) & passed
    if not choices:
        return "listed_code_not_found"
    if any(c in grades and GRADES.index(grades[c])>=GRADES.index(minimum) for c in choices):
        return "at_least_one_meets_threshold"
    if all(c in grades for c in choices):
        return "below_threshold"
    return "grade_unknown"


def screen(course, *, prior=(), same_term=(), grades=None, transfer=False):
    """Compare abstract completed codes with concurrent intentions, never a person.

    Recommendations, unresolved equivalents and informal checks remain visible.
    No implicit version mappings and no automatic registration decision.
    """
    if type(transfer) is not bool:
        raise ValueError("Transfer status must be an explicit Boolean")
    passed = _labels(prior)
    planned = _labels(same_term)
    grades = {} if grades is None else grades
    if not isinstance(grades,dict) or set(grades)-passed or any(g not in GRADES for g in grades.values()):
        raise ValueError("Supply only letter grades for the prior course labels")
    rule = next((r for r in rules() if r["course"]==course),None)
    if not rule:
        raise KeyError(course)
    term = rule["term_conditions"]
    prior_gaps = _gaps(rule["prior_all"],passed)
    co = set(rule["concurrent_instead"])
    if course=="COMPSCI 186" and transfer:
        co.add("COMPSCI 47C")
    concurrent_prior = sorted(co & planned)
    residual = _gaps(prior_gaps,set(concurrent_prior))
    term_groups = term.get("prerequisites")
    threshold,grade_check = None,None
    if rule["check_stage"]=="required_for_enrollment" and course in ("ELENG 64","ELENG 66"):
        threshold = "C-"
    if course=="EECS 183":
        # The Fall note prints CS 182; the catalog prints COMPSCI C182.
        # Never substitute either spelling for the other.
        term_groups = [[x.replace("CS ","COMPSCI ") for x in term["required_any_as_printed"]]]
        threshold = term["minimum_grade"]
    if threshold:
        grade_check = _grade_signal(term_groups[0],passed,grades,threshold)
    # A same-term label does not demonstrate confirmed lab registration.
    companion = None
    if term.get("needs_confirmed_lab"):
        companion = dict(condition="confirmed_lab",printed=term["lab_families"],
                         same_term_candidates=sorted(planned & {"EECS 151LA","EECS 151LB","EECS 251LA","EECS 251LB"}),
                         verified=None)
    if term.get("concurrent_lecture_unless_previously_taken"):
        options = {"EECS 151","EECS 251A"}
        companion = dict(condition="concurrent_lecture_or_prior",printed=term["concurrent_lecture_unless_previously_taken"],
                         same_term_candidates=sorted(planned & options),prior_candidates=sorted(passed & options),
                         verified=None)
    return dict(rule=rule,prior_code_gaps=prior_gaps,concurrent_exception_candidates=concurrent_prior,
                residual_code_gaps=residual,term_prior_code_gaps=_gaps(term_groups,passed) if term_groups else None,
                minimum_letter_grade=threshold,grade_signal=grade_check,
                suggested_concurrent_matches=sorted(planned & set(rule["suggested_concurrent"])),
                term_concurrent_gaps=_gaps([term["concurrent_any"]],planned) if term.get("concurrent_any") else None,
                prior_credit_flags=sorted(passed & set(rule["no_credit_after"])),
                companion=companion,eligibility_verified=None,registration_confirmed=None)


def program_context():
    """Independent program examples. Never substitute them for catalog prerequisites."""
    return {
        "economics":{
            "source":ECON_PROGRAM,"checked":catalog.CHECKED,
            "intro":list(_INTRO),"calculus_all":[list(_CALC1),list(_CALC2)],
            "statistics_any":["STAT 20","STAT 21","STAT W21","STAT 88","DATA C88S",
                              "DATA 89","STAT C131A","STAT 135","STAT C140","DATA C140"],
            "upper_core_all":[["ECON 100A","ECON 101A"],["ECON 100B","ECON 101B","UGBA 101B"],
                              ["ECON 140","ECON 141"]],
            "approved_upper_electives":5,"at_berkeley_other_department_upper_max":2,
            "dual_major_upper_overlap_max":2,"letter_grades_fall_2026":True,
            "no_double_credit":[["ECON C181","UGBA 118"]],
        },
        "eecs":{
            "source":EE_PROGRAM,"checked":catalog.CHECKED,
            "lower_math":["MATH 51","MATH 52","MATH 53","MATH 54"],
            "former_labels":{"ELENG 66":"EECS 16A","ELENG 64":"EECS 16B"},
            "credit_alternatives":{
                "MATH 51":{"AP_calc_AB":3,"AP_calc_BC":3,"IB_math_HL":5,"A_level_math":"B"},
                "MATH 52":{"AP_calc_BC":4,"A_level_further_math":"B"},
            }
        },
    }


def summary():
    rows = {r["course"]:r for r in rules()}
    seen = [row for row in catalog.meetings() if row["course"] in rows]
    return dict(course_rules=len(rows),timed_courses=len({t["course"] for t in seen}),
                timed_ccns=len({t["ccn"] for t in seen if t["ccn"]}),
                literal_prior_rules=sum(bool(r["prior_all"]) for r in rows.values()),
                alternative_groups=sum(len(g)>1 for r in rows.values() for g in r["prior_all"]),
                prior_credit_rules=sum(bool(r["no_credit_after"]) for r in rows.values()),
                check_stage=dict(Counter(r["check_stage"] for r in rows.values())))


def progress_rows():
    yield dict(school_id="berkeley.edu",term="2026-fall",scenario_id="berkeley_course_requirements",
               run_id="berkeley-requirements-v1-20261226",evidence_type="real_partial",status="reference_only",
               artifact_path="university/policies/BERKELEY_REQUIREMENTS.md",
               blocker="student_eligibility_and_permissions_not_observed",coverage=summary())


if __name__=="__main__":
    print(json.dumps(summary(),indent=2))
