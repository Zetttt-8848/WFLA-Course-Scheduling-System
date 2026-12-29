"""Scope-limited checks for published rules. No function returns enrollment approval."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from ...verify import require


@dataclass(frozen=True)
class Screen:
    failed: tuple[str,...] = ()
    pending: tuple[str,...] = ()

    @property
    def result(self):
        return "condition_failed" if self.failed else "needs_review" if self.pending else "conditions_met"


def _number(value, upper=None):
    require(type(value) in (float,int,Decimal), "Expected a numeric measurement")
    x = Decimal(str(value))
    require(x.is_finite() and x >= 0 and (upper is None or x <= upper), "Invalid measurement")
    return x


def _grade(value):
    if value is None:
        return None
    return _number(value,4)


def _screen(checks):
    return Screen(tuple(key for key,val in checks.items() if val is False),
                  tuple(key for key,val in checks.items() if val is None))


def research(option, *, standing=None, prior=None, completed=None, bmb_gpa=None, continuation_confirmed=False):
    """Check one printed row. prior is an attested count for the specified research stage."""
    require(standing is None or type(standing) is int and 1 <= standing <= 4, "Expected standing 1–4")
    require(type(continuation_confirmed) is bool, "Unclear confirmation")
    checks = {}
    if option["carry_down"] and not continuation_confirmed:
        checks["confirm_blank_cell"] = None
    if option["standing"] is not None:
        checks["standing"] = None if standing is None else standing == option["standing"]
    if option["prior_terms"] is not None:
        scope = option["research_stage"] or "all"
        count = (prior or {}).get(scope)
        require(count is None or type(count) is int and count >= 0, "Invalid research history")
        checks[f"prior_{scope}"] = None if count is None else count == option["prior_terms"]
    if option["prior_options"]:
        require(completed is None or isinstance(completed,(set,frozenset,tuple,list)), "Expected course list")
        alternatives = {"CAS "+code for code in option["prior_options"]}
        checks["prior_course"] = None if completed is None else bool(set(completed) & alternatives)
    if option["code"].startswith("CAS BB "):
        gpa = _grade(bmb_gpa)
        checks["bmb_gpa"] = None if gpa is None else gpa >= Decimal("2.7")
    return _screen(checks)


def dietetics(*, gateway_gpa=None, external=None, equivalence=None):
    """Accept the official mean for BI 107/108 and CH 171/174. Do not infer it from a transcript."""
    require(type(external) in (bool,type(None)) and type(equivalence) in (bool,type(None)), "Invalid review")
    gpa = _grade(gateway_gpa)
    checks = {"gateway_mean":None if gpa is None else gpa >= Decimal("2.3")}
    if external is not False:
        checks["external_equivalence"] = equivalence if external else None
    return _screen(checks)


def health_studies(year, *, spring_y2=None, spring_y3=None):
    """Test GPA checkpoints reached at the end of that spring in the BS/DPT pre-professional phase."""
    require(type(year) is int and year in (2,3), "Only two spring checkpoints are covered")
    checks = {}
    for y,score in ((2,spring_y2),(3,spring_y3)):
        if y <= year:
            checks[f"spring_y{y}_gpa"] = None if score is None else _grade(score) >= 3
    return _screen(checks)


def audiology(junior_spring_abroad):
    """Conditional example and explicit exception, independent of actual sections."""
    if junior_spring_abroad is None:
        return None
    require(type(junior_spring_abroad) is bool, "Expected a known plan or None")
    return (2,"spring","required_if_abroad") if junior_spring_abroad else (3,"spring","outline")


def regular_load(units, school, *, semester, first_semester=None):
    """Screen a standard full term in 2026–27, excluding summer. Only ENG and CFA are scoped here."""
    require(school in ("CFA","ENG") and semester in ("2026-fall","2027-spring"), "Unsupported load scope")
    require(type(first_semester) in (bool,type(None)), "Expected an entry or transfer status")
    n = _number(units)
    checks = {}
    if n < 12:
        checks["below_full_time_band"] = None
    if n > 20:
        checks["school_approval"] = None
    if n > 22:
        checks["exceptions_committee"] = None
    if school == "ENG":
        checks["eng_cap"] = n <= 20
        if n > 18:
            checks["first_semester_18"] = None if first_semester is None else not first_semester
    elif semester == "2026-fall":
        if n >= Decimal("20.5"):
            checks["cfa_advisor_and_form"] = None
        if n >= 23:
            checks["cfa_additional_contact"] = None
    elif n > 18:
        checks["spring_cfa_process_unverified"] = None
    return _screen(checks)
