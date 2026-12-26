"""UCSD Fall 2026 MATH 10A/10B lecture checks and shared testing demand.

Standard testing appointments only. No rosters, enrollment projections or
requests for disability accommodations. The nominal pool is not a reservation.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date, timedelta
import json
from pathlib import Path

from . import load_profiles, offerings, teaching_dates, torrey_math

CHECKED = "2026-12-26"
CBTF = "https://tritontesting.ucsd.edu/computer-based-testing/"
SOURCES = {
    "pool": CBTF + "instructors/cbtf-faq-for-instructors.html",
    "cuts": CBTF + "students/cbtf-faq-for-students.html",
    "durations": CBTF + "instructors/cbtf-requirements.html",
    "normal_hours": CBTF + "instructors/cbtf-intro.html",
    "hours": CBTF + "hours-and-location-cbtf/index.html",
    "leddn_map": "https://m.ucsd.edu/maps/static/location/7001221694001656?query=LEDDN",
    "hss_conversion": "https://mathweb.ucsd.edu/~gptesler/assigningseats.html",
    "term": torrey_math.CALENDAR,
}
SITE = "https://mathweb.ucsd.edu/~abowers/courses/10{}_fall_2026/"
POOL = 75  # Combined nominal maximum for both labs. Edition unspecified.
COURSES = {"MATH 010A": "M", "MATH 010B": "W"}
# Independent public course pages. Department ID and PDF page are cross-checks.
_LECTURES = (
    ("A", "001", "00001496", "09", "CENTR", "119", "center hall | 119", 1),
    ("A", "002", "00001497", "15", "YORK", "2722", "york hall | 2722", 2),
    ("A", "003", "00001498", "12", "MOS", "0114", "mosaic | mo0114", 2),
    ("A", "005", "00006800", "14", "PCYNH", "106", "pepper canyon hall | 106", 2),
    ("B", "001", "00001532", "08", "LEDDN", "AUD", "humanities and social sciences | 2250", 2),
    ("B", "002", "00001533", "12", "PETER", "110", "peterson hall | 110", 3),
    ("B", "003", "00001534", "16", "MOS", "0114", "mosaic | mo0114", 3),
)


def room_alias():
    """Conservative supplementary key. Do not overwrite the original room field."""
    room, = (r for r in offerings.rooms("ucsd.edu") if r["room_id"] == _LECTURES[4][6])
    return dict(building="LEDDN", room="AUD", alias="Ledden Auditorium", candidate=room,
                sources=[SOURCES["leddn_map"], SOURCES["hss_conversion"], room["source"]],
                confirmed_available=None, course_limit=None)


def lectures():
    rooms = {r["room_id"]: r for r in offerings.rooms("ucsd.edu")}
    calendar = load_profiles()["ucsd.edu"]
    for suffix, group, sid, hour, bldg, room, alias, page in _LECTURES:
        url = SITE.format(suffix.lower())
        course = "MATH 010" + suffix
        yield dict(school_id="ucsd.edu", term="2026-fall", course=course, group=group, id=sid,
                   component="LE", section=group+"-000-LE", credits=4, days="MWF", start=hour+":00",
                   end=hour+":50", building=bldg, room=room, room_reference=alias,
                   room_source=rooms[alias]["source"], leddn_alias_candidate=bldg == "LEDDN",
                   nominal_lecture_room_seats=rooms[alias]["capacity"], course_limit=None,
                   source=url+"index.html", syllabus=url+"syllabus.html", calendar=url+"calendar.html",
                   department=torrey_math.URL+"#page="+str(page), checked=CHECKED,
                   projected_dates=teaching_dates(calendar, "MWF"), discussion_day=COURSES[course],
                   mandatory_discussion_id=None, real_calendar_confirmed=None)


def assessments():
    """One per course and period, never duplicated per lecture or in addition to MI."""
    for course in COURSES:
        source = SITE.format(course[-1].lower())
        for week, kind in enumerate(("quiz", "quiz", "midterm", "quiz", "quiz", "quiz",
                                     "midterm", "quiz", "makeup", "final"), 2):
            monday = date(2026, 9, 28) + timedelta(weeks=week-1)
            yield dict(course=course, week=week, teaching_calendar_monday=monday.isoformat(), kind=kind,
                       duration=110 if week == 11 else 45, in_person=True,
                       retake_one_midterm=week == 10, specific_window=None, seat_reservation=None,
                       source=source+"syllabus.html", calendar=source+"calendar.html",
                       notes_revision="2026-10-06" if course == "MATH 010B" else None)


def _lower_bound(count, duration):
    # Even if all 75 seats were available, one must process ceil(count/75)
    # complete jobs. Sessions may start at different times at different seats.
    jobs = (count+POOL-1)//POOL
    return dict(appointments=count, minutes_each=duration, seat_minutes=count*duration,
                jobs_on_busiest_seat_at_least=jobs, elapsed_lower_bound_minutes=jobs*duration,
                verified_sessions=None)


def demand(counts, *, makeup=None):
    """Aggregate hypothetical standard appointments. Missing retakes are not zero."""
    if not isinstance(counts, dict) or set(counts) != set(COURSES):
        raise ValueError("Supply both course-level counts")
    if any(type(v) is not int or v < 0 for v in counts.values()):
        raise ValueError("Use nonnegative whole numbers")
    if makeup is not None:
        if (not isinstance(makeup, dict) or set(makeup) != set(COURSES)
                or any(type(v) is not int or not 0 <= v <= counts[k] for k, v in makeup.items())):
            raise ValueError("Retake demand must be specified for both courses and bounded by headcount")
    data = list(assessments())
    observations = []
    for week in range(2, 12):
        events = [r for r in data if r["week"] == week]
        signature, = {(r["kind"], r["duration"]) for r in events}
        need = makeup if signature[0] == "makeup" else counts
        observations.append(dict(week=week, kind=signature[0],
            bound=None if need is None else _lower_bound(sum(need.values()), signature[1])))
    return dict(hypothesis="one_full_duration_job_per_standard_request_retake_separate",
                scenarios=dict(counts), shared_nominal_seats=POOL, weeks=observations,
                annual_or_term_enrollment=None, seat_assignment=None, confirmed_capacity=None)


def check(path):
    """Match the optional approved, exact P50 projection. Include missing and canceled rows."""
    rows = list(torrey_math.sections(path))
    selected = [r for r in rows if r["course"] in COURSES and r["status"] != "canceled"]
    lecture_key = {r["id"]: r for r in selected if r["component"] == "LE"}
    if set(lecture_key) != {r["id"] for r in lectures()}:
        raise ValueError("Review active lecture keys")
    for r in lectures():
        obs = lecture_key[r["id"]]
        if any(r[k] != obs[k] for k in ("course", "group", "section", "days", "start",
                                      "end", "building", "room", "projected_dates")):
            raise ValueError("Course site and department timetable disagree")
        if not r["leddn_alias_candidate"] and obs["room_reference"] != r["room_reference"]:
            raise ValueError("Unexpected room reference")
    discussions = [r for r in selected if r["component"] == "DI"]
    if not all(COURSES[r["course"]] == r["days"] for r in discussions):
        raise ValueError("Discussion day differs from calendar")
    mi = [r for r in torrey_math.dated_meetings(path)
          if r["course"] in COURSES and r["parent_status"] != "canceled"]
    alias = [r for r in rows if r["building"] == "LEDDN" and r["room"] == "AUD" and not r["review_fields"]]
    return dict(matched_lectures=len(lecture_key), discussion_day_checks=len(discussions),
        missing_discussion_ids=sum(not r["id"] for r in discussions),
        leddn_alias_candidates=len(alias),
        components_with_nominal_room_if_alias=sum(bool(r["room_reference"]) and not r["review_fields"]
                                                  for r in rows)+len(alias),
        active_mi_observations=len(mi), distinct_mi_dates=sorted({r["date"] for r in mi}),
        matched_appointments=None, verified_packages=None)


def summary():
    lecture_rows = list(lectures())
    tasks = list(assessments())
    return dict(checked=CHECKED, lecture_count=len(lecture_rows), courses=len(COURSES),
                projected_lecture_days_per_group=len(lecture_rows[0]["projected_dates"]),
                nominal_seats_by_course={key:sum(r["nominal_lecture_room_seats"] for r in lecture_rows
                    if r["course"] == key) for key in COURSES}, candidate_aliases=1,
                tasks_by_type=dict(Counter(r["kind"] for r in tasks)), standard_pool_reference=POOL,
                actual_sessions=None, observed_occupancy=None, sources=SOURCES.copy())


def progress_rows():
    yield dict(school_id="ucsd.edu", term="2026-fall", scenario_id="two_calculus_shared_testing",
               run_id="torrey-testing-v1-20261226", evidence_type="real_partial", status="reference_only",
               artifact_path="university/policies/TORREY_TESTING.md",
               blocker="actual_exam_windows_demand_and_staffed_testing_capacity_missing", coverage=summary())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--standard", type=int, nargs=2, metavar=("MATH10A", "MATH10B"))
    args = parser.parse_args()
    result = summary()
    if args.csv:
        result["crosscheck"] = check(args.csv)
    if args.standard is not None:
        result["hypothetical"] = demand(dict(zip(COURSES, args.standard, strict=True)))
    print(json.dumps(result, indent=2))
