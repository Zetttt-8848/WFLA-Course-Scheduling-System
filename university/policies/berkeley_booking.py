"""UC Berkeley Fall 2026 room-request screening, separate from registration clocks.

Apply to general-assignment requests only. The department or cluster, inventory
control and request phase are inputs, never inferred from a course prefix.
"""
from __future__ import annotations

from collections import Counter
from datetime import date,timedelta
import json
import re

from . import berkeley_staff as staff, berkeley_gateway as gateway, load_profiles

SOURCE = staff.SCHEDULING
FINALS = ("https://www.registrar.berkeley.edu/faculty-staff-resources/"
          "aacademic-classroom-scheduling/final-exam-scheduling/")
CHECKED = "2026-12-26"
ACTIVE = {"Social Sciences Building 110":54,"Social Sciences Building 122":36,
          "Social Sciences Building 118":30,"Mulford 230":30,"Wheeler 100":15,"Wheeler 212":122}
ANY = {
    60:tuple(range(480,1261,60)),
    90:(1020,1110,1200),
    120:tuple(range(480,1201,60))+(1110,),
    180:(840,900,960,1020,1080,1110,1140),
}
TU_TH = {90:(480,570,660,750,840,930),180:(930,)}


def _minutes(value):
    if not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]",value):
        raise ValueError("Use local HH:MM")
    return staff._minutes(value)


def _clock(value):
    return f"{value//60:02}:{value%60:02}"


def _days(value):
    if not value or not set(value)<=set("MTWRF") or len(set(value))!=len(value):
        raise ValueError("Use distinct weekday codes MTWRF")
    return set(value)


def patterns(days, *, include_single_day_review=False):
    """All-day columns apply to the supplied weekdays. Keep the Tu/Th-only column separate."""
    week = _days(days)
    for duration,starts in ANY.items():
        for start in sorted(starts):
            yield dict(days=days,start=_clock(start),end=_clock(start+duration),
                       minutes=duration,scope="any_days",verified_pattern=True)
    if week==set("TR") or (include_single_day_review and week<set("TR")):
        for duration,starts in TU_TH.items():
            for start in starts:
                yield dict(days=days,start=_clock(start),end=_clock(start+duration),
                           minutes=duration,scope="tu_th_only",verified_pattern=True if len(week)==2 else None)


def _prime(days,start,duration):
    """Explicit table entries only. Flag table/summary ambiguities instead of imputing."""
    week = _days(days)
    if len(week)>=4:
        if duration!=60 or start==720:
            return None
        return start in (540,600,660)
    if week<=set("MWF"):
        if duration==60:
            return start in (540,600,660)
        if duration==120:
            if start in (540,660):
                return None
            return start==600
        if duration==180:
            return start==840
        return None
    if week<=set("TR"):
        if duration==60 and start==720:
            return None
        return 480<start<1020
    return None


def slot(days,start,end, *, sis=True):
    """SIS :29/:59 labels stand for the next half hour. Do not adjust an exam deadline."""
    week = _days(days)
    begin,finish = _minutes(start),_minutes(end)
    if not begin<finish:
        raise ValueError("Positive same-day interval required")
    corrected = bool(sis and finish%30==29)
    finish += int(corrected)
    duration = finish-begin
    standard = begin in ANY.get(duration,())
    if not standard and begin in TU_TH.get(duration,()):
        standard = True if week==set("TR") else None if week<set("TR") else False
    return dict(days=days,start=start,end=end,room_end=_clock(finish),sis_minute_corrected=corrected,
                usual_instruction_start=_clock(begin+10) if duration>10 else None,
                weekly_reserved_minutes=len(week)*duration,standard=standard,
                priority_prime=_prime(days,begin,duration) if standard else None,source=SOURCE)


def transfer(before_end,after_start, *, walk_minutes=None,setup_minutes=None):
    """No official building matrix is assumed. Optional costs are scenario inputs."""
    a,b = _minutes(before_end),_minutes(after_start)
    a += int(a%30==29)
    gap = b-a
    if any(v is not None and (type(v) is not int or v<0) for v in (walk_minutes,setup_minutes)):
        raise ValueError("Use nonnegative whole minutes")
    slack = None if walk_minutes is None or setup_minutes is None else gap+10-walk_minutes-setup_minutes
    return dict(room_gap_minutes=gap,room_overlap=gap<0,usual_next_setup_and_travel_minutes=10,
                scenario_slack_minutes=slack,official_walk_minutes=None,verified_feasible=None,source=SOURCE)


def deadlines():
    first = date.fromisoformat(load_profiles()["berkeley.edu"]["calendar"]["first"])
    friday = first+timedelta(days=(4-first.weekday())%7)
    return dict(regular=(friday+timedelta(days=7)).isoformat(),
                swap=(friday+timedelta(days=14)).isoformat(),
                notification=(friday+timedelta(days=21)).isoformat(),
                first=first.isoformat(),dates_derived=True,source=SOURCE)


def request(*,number,days,start,end,room=None,phase="priority",decal=None,
            full_term=None,approved_weekly_minutes=None,format_approved=None):
    """Check one proposed general-assignment request. Do not assume approvals from observed hours."""
    if phase not in ("priority","after_algorithm"):
        raise ValueError("Unknown request phase")
    info = slot(days,start,end)
    flags,review = [],[]
    if info["standard"] is False:
        flags.append("requires_department_controlled_space")
    if info["standard"] is None:
        review.append("tu_th_only_single_day_review")
    if number in ("98","198") and phase=="priority":
        flags.append("priority_excludes_98_and_198")
    if room in ACTIVE:
        if decal is True:
            flags.append("decal_in_active_learning")
        if decal is None:
            review.append("verify_decal_status")
    if full_term is False:
        flags.append("not_regular_full_term")
    if full_term is None:
        review.append("verify_regular_full_term")
    if format_approved is False:
        flags.append("format_not_approved")
    if format_approved is None:
        review.append("verify_format_approval")
    if approved_weekly_minutes is not None:
        if type(approved_weekly_minutes) is not int or approved_weekly_minutes<0:
            raise ValueError("Invalid contact hours")
        if info["weekly_reserved_minutes"]>approved_weekly_minutes:
            flags.append("above_approved_contact_minutes")
    else:
        review.append("verify_contact_minutes")
    return dict(slot=info,flags=flags,review=review,approval=None)


def transfer_request(*,old,new,same_department_or_cluster):
    """Compare a proposed recipient tuple against the exact day/time/room donated."""
    fields = ("days","start","end","room")
    if any(not r.get(k) for r in (old,new) for k in fields):
        raise ValueError("Supply complete donated and requested combinations")
    exact = all(old[k]==new[k] for k in fields)
    return dict(exact_tuple=exact,swap_candidate=exact and same_department_or_cluster is True,
                requires_regular_request=not exact or same_department_or_cluster is False,
                ordinary_checks_still_required=True,approved=None,source=SOURCE)


def priority(groups, *, prior_enrolled_minutes=None):
    """One complete cluster's Priority Phase general-assignment requests only.

    The two primary/secondary ratios count classes separately. Repeated weekly
    meetings of a class belong to its one entry and their minutes must be summed.
    """
    rows = list(groups)
    if len({r["key"] for r in rows})!=len(rows):
        raise ValueError("One row per class request")
    if any(r["role"] not in ("primary","secondary") or type(r["weekly_minutes"]) is not int or
           r["weekly_minutes"]<=0 or not any(r["prime"] is x for x in (True,False,None)) for r in rows):
        raise ValueError("Review request role, positive minutes or prime flag")
    exempt = len(rows)<=5
    result = {}
    for role in ("primary","secondary"):
        part = [r for r in rows if r["role"]==role]
        prime = sum(t["prime"] is True for t in part)
        unknown = sum(t["prime"] is None for t in part)
        bound = len(part)*7//10
        state = ("exempt" if exempt else "no_requests" if not part else "exceeds" if prime>bound
                 else "unknown" if prime+unknown>bound else "within")
        result[role] = dict(count=len(part),prime=prime,unknown=unknown,prime_state=state)
    if prior_enrolled_minutes is not None and (type(prior_enrolled_minutes) is not int or prior_enrolled_minutes<0):
        raise ValueError("Use comparable prior-term minutes, not enrollments")
    total = sum(r["weekly_minutes"] for r in rows)
    return dict(groups=result,weekly_minutes=total,prime_exempt=exempt,source=SOURCE,
                exceeds_weekly_limit=None if prior_enrolled_minutes is None else total*10>prior_enrolled_minutes*11)


def room_exception(limit,teaching_seats):
    if any(type(x) is not int or x<0 for x in (limit,teaching_seats)):
        raise ValueError("Use documented limit and instructional seats")
    return dict(above_ordinary_limit=limit>teaching_seats,
                review_if_above=["course_capture","written_chair_appeal_to_dean",
                                 "high_demand_and_curricular_need","crowding_prevention_plan"],
                physical_attendance_ceiling=teaching_seats,overflow_guaranteed=False,approved=None,source=SOURCE)


def exam_change():
    return dict(day_time_change_may_change_group=True,
                potential_common_groups=["online","some_foreign_languages","some_chemistry","some_economics"],
                student_makeup_request_possible=True,instructor_decision_required=True,
                remove_or_add_review="COCI 2.1.3.2",individual_approval=None,source=FINALS)


def meeting_audit(rows=None):
    """Timing screen only, not a violation audit of classes in unknown room inventories."""
    for r in gateway.enhanced() if rows is None else rows:
        if not r["physical_room"]:
            continue
        info = slot(r["days"],r["start"],r["end"])
        yield dict(info,key=r["key"],occurrence=r["occurrence"],course=r["course"],
                   room=r["physical_room"],inventory_control=None,authorized=None)


def summary():
    rows = list(meeting_audit())
    return dict(physical_meeting_rows=len(rows),sis_adjusted=sum(x["sis_minute_corrected"] for x in rows),
                pattern=dict(Counter("standard" if x["standard"] else "review" if x["standard"] is None
                                     else "outside_general_table" for x in rows)),
                standard_mwf=len(list(patterns("MWF"))),standard_tr=len(list(patterns("TR"))),
                deadlines=deadlines())


def progress_rows():
    yield dict(school_id="berkeley.edu",term="2026-fall",scenario_id="berkeley_booking",
               run_id="berkeley-booking-v1-20261226",evidence_type="real_partial",status="reference_only",
               artifact_path="university/policies/BERKELEY_BOOKING.md",
               blocker="room_control_cluster_approvals_and_travel_times_missing",coverage=summary())


if __name__=="__main__":
    print(json.dumps(summary(),indent=2))
