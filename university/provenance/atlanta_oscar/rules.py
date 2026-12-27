"""Narrow registration-rule checks. Never interpret a local result as enrollment eligibility."""

from __future__ import annotations

from decimal import Decimal

from .public import COURSE_SET, require

PHASE = {"same_course_set", "phase_exception", "phase_release", "phase_math"}
SPECIAL = frozenset(("1551", "1554"))


def phase_one(rows, refs, phase, *, complete=False):
    """Check the explicit undergraduate registration credit restriction only.

    The caller supplies every registered class plus proposed additions. No inferred
    waitlist credits, completeness, eligibility, per-student exceptions, or priority.
    """
    require(type(complete) is bool and phase in {"phase_i", "transition", "all_phase_ii_open"},
            "Unrecognized registration state")
    refs = tuple(refs)
    require(len(refs) == len(set(refs)) and all(k in rows for k in refs),
            "Duplicate or unreviewed registration number")
    selected = [rows[k] for k in refs if rows[k]["number"] in COURSE_SET]
    result = dict(state="undetermined", registration_credits=None, eligible=None,
                  enrolled=None, pass_95=None)
    if not complete or phase == "transition" or any(r["credits"] is None for r in selected):
        return result
    positive = [r for r in selected if Decimal(r["credits"]) > 0]
    if any(not PHASE.issubset(r["note_labels"]) for r in positive):
        return result
    numbers = {r["number"] for r in positive}
    if len(positive) != len(numbers):
        return result
    credits = sum((Decimal(r["credits"]) for r in positive), Decimal(0))
    result["registration_credits"] = str(credits)
    if phase == "all_phase_ii_open":
        result["state"] = "credit_limit_lifted"
    elif credits <= 4:
        result["state"] = "within_credit_limit"
    elif numbers == SPECIAL:
        result["state"] = "specified_exception"
    else:
        result["state"] = "exceeds_credit_limit"
    return result


def term_observations(rows):
    """Preserve the registrar schedule type including zero-credit required components."""
    for crn, r in sorted(rows.items()):
        for i, meeting in enumerate(r["meetings"]):
            common = meeting["kind"] == "common_exam"
            yield dict(crn=crn, number=r["number"], section=r["section"], campus=r["campus"],
                       schedule_type=r["kind"], credit_field=r["credits"], component_index=i, **meeting,
                       recurrence="assessment_window" if common else "printed_meeting",
                       active_dates=None, enrollment_limit=None, eligibility=None, staffing=None)
