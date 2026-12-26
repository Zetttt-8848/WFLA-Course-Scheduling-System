"""Fall 2026 UCSD undergraduate registration screens, separate from physical seats.

Do not use account details or individual records. Use hypothetical, distinct
course packages only. The optional projection must pass the P50 hash check.
"""
from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path

from . import load_profiles, offerings, teaching_dates, torrey_math, torrey_testing

CHECKED = "2026-12-26"
SOURCES = {
    "unit_cap": "https://students.ucsd.edu/academics/enroll/booking-guide.html",
    "package": torrey_math.TSS,
    "incoming": "https://advising.ucsd.edu/students/important-dates.html",
    "deadlines": "https://www.sixth.ucsd.edu/academics/academics_files/deadline-calendar.pdf#page=1",
    "cse": "https://cse.ucsd.edu/undergraduate/fall-2026-undergraduate-course-updates",
    "math": "https://math.ucsd.edu/resources/instructor-resources/student-enrollment-information",
    "faq": "https://www.math.ucsd.edu/students/undergraduate/faq",
    "legacy": "https://blink.ucsd.edu/instructors/courses/enrollment/over-enrollment.html",
    "math_schedule": torrey_math.URL,
    "term": torrey_math.CALENDAR,
}
CAP = {"first": 11.5, "second": 19.5, "instruction": 22}
# Effective Jan 2027 the Math concurrent route switches to TEA. Do not roll forward.
_ROUTES = {
    "ucsd": ("TSS", ("catalog_prerequisites_or_waiver",)),
    "uceap": ("TSS", ("department_prerequisite_review",)),
    "concurrent": ("Kuali", ("instructor", "department")),
    "cross": ("application_form", ("instructor", "department", "registrar")),
}


def math_routes():
    for population, (channel, conditions) in _ROUTES.items():
        yield dict(population=population, channel=channel, required_checks=conditions,
                   term="2026-fall", seat_needed=True, seat_verified=None,
                   source=SOURCES["math"], confirmed_enrollment=None)


def _units(value):
    if type(value) not in (int, float) or not (0 <= value < float("inf")):
        raise ValueError("Supply nonnegative finite units")
    return Fraction(str(value))


def budget(phase, *, booked, waiting, request, action="book", cse_with_queue=False):
    """Standard cap check for one distinct NEW course, never a waitlist promotion.

    Include each course once. 'waiting' is the units already on any waitlist,
    excluding the new request. 'cse_with_queue' applies only to the target course.
    """
    if phase not in CAP or action not in ("book", "join_queue") or type(cse_with_queue) is not bool:
        raise ValueError("Check phase, action and CSE queue flag")
    enrolled, queued, increase = map(_units, (booked, waiting, request))
    total = enrolled + queued + increase
    cap = Fraction(str(CAP[phase]))
    flags = []
    if phase == "first" and (queued or action == "join_queue"):
        flags.append("waitlists_start_in_second_pass")
    if total > cap:
        flags.append("ordinary_unit_limit_exceeded")
        if phase == "instruction":
            flags.append("cse_waitlisted_course_exception_not_approved" if cse_with_queue
                         else "course_specific_exception_review_from_week_1_monday")
    return dict(phase=phase, action=action, cap=CAP[phase], sum_units=float(total),
                over_by=float(max(0, total-cap)), standard_budget_passed=not flags,
                flags=flags, permission=None, confirmed_seat=None,
                sources=[SOURCES["unit_cap"], SOURCES["cse"]])


def _bounds(row, room, *, alias, requested):
    # Model only LE rows with an exact "Lecture Hall" type. The Math policy
    # cannot be extrapolated to ordinary classrooms, linked DI, LA or CSE.
    is_hall = room is not None and room["kind"] == "Lecture Hall"
    cap = room["capacity"] if room else None
    scenario = None
    if is_hall and requested:
        # Integer floor is our conservative convention, not a TSS rounding rule.
        scenario = dict(illustrative_temporary_registration=cap+cap//10,
                        required_reduction_if_filled=cap//10,
                        assumption="direct_request_department_agrees_full_10pct_floor",
                        physical_seats=cap, approved=None)
    return dict(school_id="ucsd.edu", term="2026-fall", course=row["course"], id=row["id"],
                section=row["section"], group=row["group"], building=row["building"], room=row["room"],
                room_reference=room["room_id"] if room else None,
                nominal_physical_seats=cap, kind=room["kind"] if room else None,
                basis="leddn_candidate" if alias else "p50" if room else "unmatched",
                room_source=room["source"] if room else None, source=row["source"],
                alias_sources=torrey_testing.room_alias()["sources"] if alias else [],
                policy=SOURCES["math"], reviewable_hall=is_hall, scenario=scenario,
                registration_limit=None, approved_overage=None, verified_package=None,
                room_available=None, seat_available=None)


def limits(path, *, include_leddn=False, assume_approval=False):
    """One screened physical lecture per row, never substitute a DI count for seats."""
    if type(include_leddn) is not bool or type(assume_approval) is not bool:
        raise ValueError("Use explicit Boolean scenario switches")
    rooms = {r["room_id"]:r for r in offerings.rooms("ucsd.edu")}
    candidate = torrey_testing.room_alias()
    for row in torrey_math.sections(path, screened=True):
        if row["component"] != "LE" or row["room_kind"] != "physical":
            continue
        alias = include_leddn and (row["building"],row["room"]) == (candidate["building"],candidate["room"])
        room = candidate["candidate"] if alias else rooms.get(row["room_reference"])
        yield _bounds(row, room, alias=alias, requested=assume_approval)


def audit(path, *, include_leddn=False):
    rows = list(limits(path, include_leddn=include_leddn, assume_approval=True))
    halls = [r for r in rows if r["reviewable_hall"]]
    return dict(screened_lectures=len(rows), room_types=dict(Counter(r["kind"] or "unmatched" for r in rows)),
                candidate_aliases=sum(r["basis"] == "leddn_candidate" for r in rows),
                lectures_in_halls=len(halls), courses_in_halls=len({r["course"] for r in halls}),
                hall_seats_summed_by_lecture=sum(r["nominal_physical_seats"] for r in halls),
                illustrative_excess_if_all_approved_and_filled=sum(
                    r["scenario"]["required_reduction_if_filled"] for r in halls),
                actual_extra_registrations=None, approval_count=None)


def summary():
    dates = teaching_dates(load_profiles()["ucsd.edu"], "MTWRF")
    return dict(school_id="ucsd.edu", term="2026-fall", checked=CHECKED, sources=SOURCES.copy(),
                undergraduate_caps=CAP.copy(), first_waitlist_phase="second",
                new_fall_admit_first_open="2026-08-31", new_fall_admit_second_open="2026-09-04",
                regular_add_last_day="2026-10-09", first_instruction=dates[0],
                math_routes=list(math_routes()), linked_components="book_required_event_package_together",
                math_reserves="entry_courses_prior_to_incoming_window_counts_unconfirmed",
                math_temporary_overage_percent=10, requires_instructor_request=True,
                historical_guideline_date="2021-08-11",
                historical_return_to_nominal_by_day=15,
                if_legacy_rule_applied_to_projected_dates=dates[14],
                current_tss_day_15_rule=None, confirmed_extra_lecture_seats=None)


def progress_rows():
    yield dict(school_id="ucsd.edu", term="2026-fall", scenario_id="registration_caps_and_rooms",
               run_id="torrey-enrollment-v1-20261226", evidence_type="real_partial",
               status="reference_only", artifact_path="university/policies/TORREY_ENROLLMENT.md",
               blocker="individual_approval_actual_packages_and_seat_release_unknown", coverage=summary())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    result = summary()
    if args.csv:
        result["nominal_reference"] = audit(args.csv)
        result["leddn_sensitivity"] = audit(args.csv, include_leddn=True)
    print(json.dumps(result, indent=2))
