"""Keep literal term labels, cohort status and reservation pools distinct."""
from __future__ import annotations

from ...verify import require

MATH = {
    "direct": ("234","245","265","285"),
    "preferred": ("234","245","265","285"),
    "csp": ("170","171","172","173","174","175","176","177","178","179"),
}
CSP = "https://lsa.umich.edu/content/dam/csp-assets/course-lists/CSP%20Course%20List%20-%20Winter-2027.pdf#page=2"


def registration(inputs):
    win = inputs.sources["winter_2027"]
    require(MATH["direct"] == MATH["preferred"], "Reserved MATH 115 section lists disagree")
    shared = sorted(set(MATH["direct"]) & set(MATH["csp"]))
    require(not shared, "Recheck whether the section numbers refer to the same pool")
    require(win["first_year"] == win["sophomore"] == "assigned" and
            win["preferred"] == "permission_then_self_register", "Admission routes conflated")
    require(win["sophomore_section_crosswalk"] is None, "No sophomore section numbers transcribed")
    return dict(
        winter_2027=win, math_115=dict(
            first_year_bba=list(MATH["direct"]), separate_csp=list(MATH["csp"]), csp_source=CSP,
            csp_version="2026-11-10", common_numbers=shared, bba_meetings=None,
            bba_eligibility=None, available_seats=None,
        ),
        capstone_context=dict(
            thesis=dict(course="BA 480", required_terms=["senior_fall","senior_winter"]),
            fund=dict(course="ES 402", prior_course="ES 401", required_term="senior_winter"),
            ranked_award=None, confirmed_prerequisites=None,
        ),
        cohort_after_processed_change=dict(first_bba_term="new_cohort",later_term="prior_cohort_restored"),
        actual_admissions=None, completed_registrations=None,
    )


def credit_screen(limits, credits, *, first_full_term):
    """Report only what follows from a proposed credit value in the 2026–27 rules."""
    require(type(credits) in (int,float) and 0 <= credits < float("inf"), "Expected a finite credit total")
    require(type(first_full_term) is bool, "First full term status needed")
    if credits > limits["ordinary_term_max"]:
        if first_full_term:
            return "first_full_term_no_increase"
        if credits >= limits["committee_petition_from"]:
            return "advisor_review_and_committee_petition"
        return "advisor_review"
    if credits < limits["full_time_credit_threshold"]:
        return "below_full_time"
    return "within_ordinary_credit_band"
