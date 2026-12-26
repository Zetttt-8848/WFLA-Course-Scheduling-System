"""Berkeley Fall 2026 table 44 physical capacity checks. No implied permission."""
from __future__ import annotations

from collections import Counter, defaultdict
from functools import lru_cache
import json

from . import berkeley_table44 as table, berkeley_space as space, berkeley_booking as booking

CHECKED = "2026-12-26"
RULE = "https://registrar.berkeley.edu/faculty-staff-resources/aacademic-classroom-scheduling/academic-scheduling-policies/"
REQUEST = "https://sis.berkeley.edu/sites/default/files/101_how_to_schedule_a_new_course_offering_ja_0.pdf#page=8"
CAMPBELL = "https://classrooms.berkeley.edu/campbell-131"
_REVIEW = ("Physics Building 215","Physics Building 351","Campbell Hall 131","Wheeler 120")


@lru_cache(maxsize=1)
def _roster():
    """Small immutable-snapshot projection. Never returned as public mutable rows."""
    keys = ("ccn","course","component","section","physical_room","combined_nominal_seats",
            "historical_limit","historical_dates","registration_source","source",
            "class_url","section_limit","days","start","end")
    return tuple({k:r.get(k) for k in keys} for r in table.enhanced()
                 if r["course"] in (*table.COURSES,"PHYSICS 8B") or r["physical_room"] in _REVIEW)


def controls():
    """Standard registration rules and actual headcount limits are distinct."""
    return dict(school_id="berkeley.edu",term="2026-fall",checked=CHECKED,
                source=RULE,locator="Course Enrollment Relative to Classroom Capacity",
                requested_capacity_source=REQUEST,requested_includes_department_rooms=True,
                normal_enrollment_le_requested=True,requested_le_assigned_seats=True,
                normal_enrollment_le_seats=True,occupancy_sign_is_seat_count=False,
                actual_attendance_le_seats_always=True,exception_for_attendance=False,
                exception_request=dict(course_capture=True,high_demand=True,critical_for_progress=True,
                    written_request="chair_to_dean",crowding_plan=True,
                    plan_examples=["historical_attendance_evidence","reserved_instructed_overflow"],
                    examples_exhaustive=False,automatic_approval=False),
                exam_overflow_guaranteed=False)


def check(limit, *,seats=None,requested=None,occupants=None,approved_exception=None):
    """Evaluate entered facts only. A nominal room never becomes a booking."""
    if type(limit) is not int or limit<0 or any(type(v) is not int or v<0 for v in
            (seats,requested,occupants) if v is not None):
        raise ValueError("Use nonnegative whole counts or None")
    if approved_exception is not None and type(approved_exception) is not bool:
        raise ValueError("Use a verified approval flag or None")
    direct = limit<=seats if seats is not None else None
    status = ("seats_unknown" if direct is None else "within_seat_count" if direct else
              "exception_documented" if approved_exception is True else
              "exception_not_granted" if approved_exception is False else "review_exception")
    return dict(seat_comparison=status,limit_le_requested=limit<=requested if requested is not None else None,
                requested_le_seats=requested<=seats if None not in (requested,seats) else None,
                ordinary_min_requested=limit,excess_over_seats=None if seats is None else max(0,limit-seats),
                maximum_all_present=None if seats is None else min(limit,seats),
                attendance_within_seats=occupants<=seats if None not in (occupants,seats) else None,
                approval=approved_exception,confirmed_registration=None,room_available=None)


def room_checks():
    """Inventory of gaps; repeat use of a registration limit never verifies seat count."""
    all_rows = _roster()
    wheeler = next(r for r in space.rooms() if r["room"]=="Wheeler 120")
    for room in _REVIEW:
        records = [r for r in all_rows if r["physical_room"]==room]
        measured = [r for r in records if r["course"] in table.COURSES]
        if not measured or any(r["combined_nominal_seats"] is not None for r in measured):
            raise ValueError("Review updated room evidence")
        maximum = standard = rtl = None
        sources = []
        if room=="Wheeler 120":
            maximum = wheeler["prior"]["maximum"]
            standard = wheeler["prior"]["standard"]
            rtl = wheeler["supplement"]["seats"]
            sources = [wheeler["prior"]["url"],*wheeler["supplement"]["sources"]]
        if room=="Campbell Hall 131":
            sources = [CAMPBELL]
        yield dict(room=room,table_ccns=[r["ccn"] for r in measured],
                   observed_ccns=[r["ccn"] for r in records],
                   prior_course_counts=dict(Counter(r["course"] for r in records)),
                   prior_limits_by_ccn={r["ccn"]:r["historical_limit"] for r in records},
                   course_sources=sorted({r.get("registration_source") or r["source"] for r in records}),
                   facility_sources=sources,posted_maximum=maximum,standard=standard,rtl_seats=rtl,
                   issue="standard_above_maximum" if standard else "seat_count_unconfirmed",
                   departmental_support="Astronomy" if room=="Campbell Hall 131" else None,
                   recording_supported=True if room in ("Campbell Hall 131","Wheeler 120") else None,
                   approved_capacity=None,substitute_available=None)


def sections():
    """Only nominal comparison. Raw labels, registration margins and room gaps survive."""
    for r in _roster():
        if r["course"] not in table.COURSES:
            continue
        limit,room,seats = r["section_limit"],r["physical_room"],r["combined_nominal_seats"]
        if not room and seats is not None:
            raise ValueError("Capacity without assigned venue")
        state = ("room_unpublished" if not room else "seat_count_unconfirmed" if seats is None
                 else "review_exception" if limit>seats else "listed_limit_within_nominal")
        yield dict(ccn=r["ccn"],course=r["course"],component=r["component"],section=r["section"],
                   room=room,nominal_seats=seats,section_limit=limit,source=r["class_url"],
                   registration_only_limit_for_teaching_review=(
                       r["course"]==table.CS and r["component"]!="LEC"),
                   registration_rule=RULE,review=state,nominal_comparison=check(limit,seats=seats),
                   booked_capacity=None,requested_room_seats=None,exception_approval=None,
                   actual_room_attendance=None)


def gaps():
    yield from (r for r in sections() if r["nominal_seats"] is None)


def _minute(clock):
    h,m = map(int,clock.split(":"))
    return 60*h+m


def _clock(t):
    return f"{t//60:02d}:{t%60:02d}"


def unlocated(*,include_8b=False):
    """Physical labs with scheduled time but no assigned space in public data."""
    for r in _roster():
        if r["course"]!=table.PHYS and not (include_8b and r["course"]=="PHYSICS 8B"):
            continue
        if r["component"]!="LAB" or r["physical_room"]:
            continue
        b = booking.slot(r["days"],r["start"],r["end"])
        if len(b["days"])!=1 or not r["historical_dates"]:
            raise ValueError("Review lab clock or active dates")
        yield dict(ccn=r["ccn"],course=r["course"],label=r["section"],day=b["days"],
                   first=r["historical_dates"][0][0],last=r["historical_dates"][0][1],
                   start=b["start"],room_end=b["room_end"],clock_source=b["source"],
                   section_limit=r["historical_limit"],source=r["registration_source"],
                   room=None,required_equipment=None,authorized_room=None)


def _partition(rows,turnover):
    """One repeat week, equal term windows and interchangeable hypothetical spaces."""
    if type(turnover) is not int or not 0<=turnover<=180:
        raise ValueError("Choose a separate setup assumption of 0 to 180 minutes")
    if not rows or len({(r["first"],r["last"]) for r in rows})!=1:
        raise ValueError("Expected the same schedule window")
    if len({r["ccn"] for r in rows})!=len(rows):
        raise ValueError("Duplicate lab CCN")
    by_day = defaultdict(list)
    for r in rows:
        a,b = _minute(r["start"]),_minute(r["room_end"])
        if a>=b or b+turnover>1440:
            raise ValueError("Review daily interval")
        by_day[r["day"]].append((a,b+turnover,r["ccn"]))
    assignment = {}
    proof = None
    peak = 0
    for day,intervals in sorted(by_day.items()):
        active = {}
        for a,b,key in sorted(intervals):
            active = {lane:item for lane,item in active.items() if item[0]>a}
            available = next(i for i in range(1,len(active)+2) if i not in active)
            assignment[key] = available
            active[available] = (b,key)
            if len(active)>peak:
                peak = len(active)
                proof = dict(day=day,start=_clock(a),blocked_until=_clock(min(x for x,_ in active.values())),
                             active_including_setup=sorted(k for _,k in active.values()))
    if max(assignment.values())!=peak:
        raise ValueError("Conditional lower bound and assignment differ")
    return dict(identical_resources_needed=peak,overlap_proof=proof,
                hypothetical_lane_by_ccn=assignment,turnover_minutes=turnover,
                assumptions=["weekly_as_listed","one_exclusive_space_per_lab","identical_capable_spaces",
                             "setup_after_booked_end","no_external_occupancy"],
                actual_rooms=None,actual_setup_minutes=None,approval=None)


def lab_bound(turnover=0,*,include_8b=False):
    """No real room is added. Witnesses use ordinal labels only in this sensitivity."""
    rows = list(unlocated(include_8b=include_8b))
    result = _partition(rows,turnover)
    minutes = sum(_minute(r["room_end"])-_minute(r["start"]) for r in rows)
    return dict(result,scope="7B+8B" if include_8b else "7B",labs=len(rows),
                offered_weekly_room_minutes=minutes,
                seats_per_identical_space_if_full=max(r["section_limit"] for r in rows),
                published_limits_sum=sum(r["section_limit"] for r in rows),
                observed_physical_capacity=None)


def summary():
    rows = list(sections())
    boundary = {r["ccn"]:r["nominal_comparison"]["excess_over_seats"]
                for r in rows if r["review"]=="review_exception"}
    bounds = [lab_bound(m,include_8b=both) for both in (False,True) for m in (0,5)]
    return dict(checked=CHECKED,ccns=len(rows),status_counts=dict(Counter(r["review"] for r in rows)),
                exception_review=boundary,room_gaps={r["room"]:len(r["table_ccns"]) for r in room_checks()},
                identical_space_sensitivities=[{k:r[k] for k in (
                    "scope","turnover_minutes","identical_resources_needed","labs","offered_weekly_room_minutes")}
                    for r in bounds],verified_booking_count=None)


def progress_rows():
    yield dict(school_id="berkeley.edu",term="2026-fall",scenario_id="engineering_44_room_checks",
               run_id="berkeley-capacity-v1-20261226",evidence_type="real_partial",
               artifact_path="university/policies/BERKELEY_CAPACITY.md",status="reference_only",
               blocker="unlocated_labs_seat_counts_and_exceptions_unverified",coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(),indent=2))
