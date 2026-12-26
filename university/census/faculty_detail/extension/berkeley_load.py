"""Conditional workload arithmetic from Berkeley EECS. No actual teaching-capacity or staffing claims."""
from __future__ import annotations

from fractions import Fraction as F

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

URL = "https://eecs.berkeley.edu/resources/faculty-staff/academic-personnel/heaven-point/"
FILE = "berkeley_load.json"
META = {
    "school_id": "berkeley.edu", "term": "Policy amended through 2004, application year not specified",
    "source": "EECS Heaven Point Formula, numbered provisions 1–18",
    "unit": "Teaching workload credit, not weekly clock capacity. Quotas settle over the academic year.",
    "missing": ["individual assignments", "final grade list enrollment", "appointment and leave fractions",
                "cross-list deduplication", "approved workload exceptions", "current applicability of undated rules"],
}
FACTS = {
    "adopted": 1981, "amended": [1982, 1990, 2004], "full_time_annual": {"faculty": 8, "lecturer": 18},
    "course_ceiling": 8, "lab_add_once": "7/20", "no_assigned_lecture_hours": "3/4",
    "each_additional_section_multiplier": "3/5", "all_present_ug_over_100_multiplier": "4/3",
    "grade_list_count": True, "spring_week_five_permitted": True, "cross_list_requires_combined_students": True,
    "undergraduate": [[0, 5, "0"], [6, 9, "N/10"], [11, 30, "1"], [31, None, "1+(N-30)/200"]],
    "graduate": [[1, 4, "N/5"], [6, 30, "1"], [31, None, "1+(N-30)/200"]],
    "unlisted_integer_cases": {"undergraduate": [10], "graduate": [0, 5]},
    "summary": "Primary credit is weighted weekly lecture hours plus a once-only lab adjustment inside the weight. Team assignments share a course. No automatic discussion teaching credit.",
    "approved_leave": {"research_industry": "proportional", "sabbatical_for_whole_period": "zero"},
}


def collect():
    from bs4 import BeautifulSoup

    raw = get(URL)
    h = BeautifulSoup(raw, "html.parser")
    s = " ".join((h.find("main") or h.body).get_text(" ").split())
    for phrase in ("adopted by the EECS faculty in 1981, and amended in 1982, 1990, and 2004",
                   "regularly-scheduled non-seminar course", "(# of lecture hours + lab credit)*(weighting factor)",
                   "increased by .35", "first section only of a multi-section course", "registrar’s grade list",
                   "upper limit of the workload for a single course, no matter how large, is 8.0",
                   "if N≤5, W=0.0 if 5<N<10, W=.1*N if 10<N<=30, W=1.0 if 30<N, W=1+.005*(N-30)",
                   "if 0<N<5, W=.2*N if 5<N<=30, W=1.0 if 30<N, W=1+.005*(N-30)",
                   "assigned .75 defined lecture hours", ".6 times the number of lecture hours",
                   "divided among the faculty involved in proportion to their work", "more than 100 students",
                   "each attends all lectures", "multiplied by 4/3 and shared equally",
                   "cross-listed with other departments shall be the total number of students",
                   "teaching of discussion sections shall be given only when this is done at the request of the department",
                   "full time faculty member with no reduction", "administrative assignments, shall be 8.0",
                   "full time lecturer is 18.0", "direct proportion to the percentage of leave",
                   "Approved sabbatical leaves", "workload quota to 0 for the semester or academic year",
                   "fifth week enrollment figures may be used", "appropriate yearly workload quota"):
        check(phrase in s, "Check EECS policy clause " + phrase)
    return {**META, "facts": FACTS, "sources": {"formula": source_record(URL, raw, FACTS)}}


def validate(d):
    check(all(d[k] == v for k, v in META.items()) and d["facts"] == FACTS and set(d["sources"]) == {"formula"}, "Policy")
    s = d["sources"]["formula"]
    check(s["url"] == URL and s["selected_sha256"] == digest(d["facts"]), "Source")
    return [{"term": d["term"], "annual_quota_examples": 2, "grade_list_enrollment": None,
             "verified_teacher_availability": None}]


def rational(x):
    check(type(x) in (str, int, float, F), "Expected numeric value")
    try:
        return F(str(x))
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError("Expected finite rational") from exc


def weight(level, n):
    """The printed inequalities have gaps. Never infer a value at an unlisted endpoint."""
    check(level in ("undergraduate", "graduate"), "Course level")
    check(type(n) is int and n >= 0, "Enrollment must be a nonnegative integer")
    if n in FACTS["unlisted_integer_cases"][level]:
        return None
    if n > 30:
        return F(1) + F(n-30, 200)
    if level == "graduate":
        return F(n, 5) if n < 5 else F(1)
    return F(0) if n <= 5 else (F(n, 10) if n < 10 else F(1))


def annual_quota(role, *, approved_research_or_industry_leave=0, full_year_sabbatical=False):
    """Standard full-time examples only. A semester-only sabbatical requires a separate term breakdown."""
    check(role in FACTS["full_time_annual"] and type(full_year_sabbatical) is bool, "Role or leave")
    leave = rational(approved_research_or_industry_leave)
    check(0 <= leave <= 1 and not (leave and full_year_sabbatical), "Leave fraction or overlap")
    return F(0) if full_year_sabbatical else FACTS["full_time_annual"][role] * (1 - leave)


def course_points(*, level, enrollment, lecture_hours, has_lab, instructors=1, shares=None,
                  all_present=None, extra_sections=0, cross_list_total_confirmed=True):
    """One regular non-seminar. Repeats refer to equal-hour lectures by the same instructor.

    Combined enrollment is required for multiple sections and cross-lists. Supplied
    shares refer to the entire credited work, including any lab adjustment.
    """
    check(type(instructors) is int and instructors > 0 and type(extra_sections) is int and extra_sections >= 0,
          "Instructor or extra section count")
    check(type(has_lab) is bool and (all_present is None or type(all_present) is bool) and
          type(cross_list_total_confirmed) is bool, "Expected booleans")
    check(shares is None or isinstance(shares, (tuple, list)), "Expected a vector of work shares")
    parts = [F(1, instructors)] * instructors if shares is None else [rational(x) for x in shares]
    check(len(parts) == instructors and all(0 < x <= 1 for x in parts) and sum(parts) == 1, "Work shares must sum to one")
    h = rational(lecture_hours)
    check(h >= 0, "Negative lecture hours")
    w = weight(level, enrollment)
    def unresolved(reason):
        return {"reason": reason, "points": None, "shares": None}
    if not cross_list_total_confirmed:
        return unresolved("combined_grade_list_unconfirmed")
    if w is None:
        return unresolved("unlisted_weight_boundary")
    if extra_sections and instructors > 1:
        return unresolved("need_responsibility_by_section")
    team_rule = level == "undergraduate" and enrollment > 100 and instructors > 1
    if team_rule and all_present is None:
        return unresolved("attendance_of_teaching_team_unknown")
    h = h or F(FACTS["no_assigned_lecture_hours"])
    basic = (h + (F(FACTS["lab_add_once"]) if has_lab else 0)) * w
    ceiling = F(FACTS["course_ceiling"])
    if team_rule and all_present:
        check(len(set(parts)) == 1, "Over-100 all-present team credit is shared equally")
        mult = F(FACTS["all_present_ug_over_100_multiplier"])
        if min(basic * mult, ceiling) != min(basic, ceiling) * mult:
            return unresolved("team_multiplier_and_cap_order_unspecified")
        total = basic * mult
    else:
        extra = h * F(FACTS["each_additional_section_multiplier"]) * extra_sections
        if extra and basic + extra > ceiling:
            return unresolved("extra_section_and_cap_order_unspecified")
        total = min(basic + extra, ceiling)
    return {"reason": None, "points": str(total), "shares": [str(total*x) for x in parts]}

def enrollment_proxies():
    """Calibration sensitivity only. A post-term registration snapshot does not establish grade-list counts."""
    from . import berkeley_eecs as e
    validate(read(FILE))
    rows = list(e.class_rows())
    related = {"COMPSCI " + x for pair in e.timetable.policy()["cs_mezzanine"] for x in pair}
    labs = {r["lecture_number"] for r in rows if r["kind"] == "LAB"}
    for r in rows:
        if r["kind"] != "LEC":
            continue
        check(r["usable_clock"] and r["timetable_band"] in ("lower", "upper", "graduate"), "Need clock and level")
        # Berkeley schedule convention interpreted as inclusive printed minutes, e.g. 09:00–09:59 = 1.
        h = sum((F(t["end"]+1-t["start"], 60)*len(t["days"]) for t in r["meetings"]), F())
        at_risk = r["course"] in related
        args = {"level": "graduate" if r["timetable_band"] == "graduate" else "undergraduate",
                "enrollment": r["enrolled"], "lecture_hours": h, "cross_list_total_confirmed": not at_risk}
        yield {"school_id": r["school_id"], "term": r["term"], "course": r["course"], "ccn": r["class_number"],
               "source_policy": URL, "source_count": r["url"], "evidence_type": "public_simulation",
               "registration_proxy": r["enrolled"], "assumed_weekly_lecture_hours": str(h),
               "has_lab_entry": r["class_number"] in labs, "review_related_course": at_risk,
               "single_no_lab": course_points(has_lab=False, **args),
               "single_with_lab": course_points(has_lab=True, **args),
               "verified_instructional_credit": None, "availability": None}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "berkeley_eecs_instructional_workload_reference", FILE,
                        "no_official_grade_list_or_contract_details_no_verification_of_individual_assignment")


if __name__ == "__main__":
    cli(FILE, validate, collect)
