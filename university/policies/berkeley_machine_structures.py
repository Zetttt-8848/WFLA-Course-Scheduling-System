"""Fall 2026 Berkeley CS 61C and EE 105. Separate registration, instruction and testing."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from datetime import date
from itertools import combinations, product
import json

from . import berkeley_additions as extra, berkeley_joint_courses as core
from . import berkeley_engineering as prev, berkeley_space as venue, berkeley_gateway as gateway
from .berkeley_alternative import _overlap

FILE = "berkeley-machine-structures.json"
DIGEST = "fb317cf099d2b2ccc1e1cf21a648ca83c7a35225099ba508ef7f7dd43027d92e"
CS, EE = "COMPSCI 61C","ELENG 105"
MAIN = {CS:"29121",EE:"29195"}
UNTIMED = {"29607":("DIS","999"),"29608":("LAB","999A")}
ROOMS = {"29121":["The Gateway Building 1210","Wheeler 150","Barker 101"],
         "29195":["Undergrad Academic Bldg 100"]}
DEPT = "https://www2.eecs.berkeley.edu/Courses/"
SITE = "https://cs61c.org/fa26/"
EXAM, POLICY = SITE+"exam/",SITE+"policies/"
ANNOUNCEMENT = SITE+"?ytplid=PLnvUoC1Ghb7wQo0yy_mV_0cAabtbhk6gm"
CBTF = "https://rtl.berkeley.edu/services-programs/computer-based-testing-facility-cbtf"
WHEELER = "https://odac.berkeley.edu/navigating-berkeley/classrooms/wheeler-120"
CHECKED = "2026-12-26"


def rules():
    return {
        CS:dict(units=4,components=("LEC","DIS","LAB"),catalog=prev.CS+"1044281",assessment="written_exam",
                weekly_hours={"LEC":3,"DIS":1,"LAB":2,"outside":6},prior_all=("COMPSCI 61A",),
                prior_any=("COMPSCI 61B","COMPSCI 61BL"),experience_alternative_to_second=("9C","9F","9G"),
                department=DEPT+"CS61C/",time_conflict_registration=True,recorded=True,
                permission_seats="internal_programs_only",automatic_clearance=None,checked=CHECKED),
        EE:dict(units=4,components=("LEC","DIS","LAB"),catalog=prev.CS+"1062821",assessment="written_exam",
                weekly_hours={"LEC":3,"DIS":1,"LAB":3,"outside":5},prior_all=("ELENG 66","ELENG 64"),
                no_credit_after=("ELENG 240A","ELENG 140"),department=DEPT+"EE105/",
                phase_1_2=("ECE","EECS","CS","other_COE"),remaining_seats="during_adjustment",
                permission_seats="internal_programs_only",automatic_clearance=None,checked=CHECKED)
    }


def checked(snapshot):
    """Preserve date-only direct labels even though the association display has no meeting."""
    data = deepcopy(snapshot)
    for item in data:
        r = item["row"]
        key = r["class_number"]
        if key in UNTIMED:
            if len(r["meetings"])!=1 or r["course"]!=CS:
                raise ValueError("Review untimed registration row")
            m = r["meetings"][0]
            if (not m["first"] or not m["last"] or m["first"]>m["last"]
                    or any(m[k] is not None for k in ("days","start","end","room"))):
                raise ValueError("Review date-only CCN")
            r["meetings"] = []
    timed,parents,flags = prev.checked(data,UNTIMED)
    for item in data:
        r = item["row"]
        key = r["class_number"]
        if MAIN[r["course"]]!=parents.get(key,key):
            raise ValueError("Review course linkage")
    return timed,parents,flags


def registration():
    data = extra.load(FILE,DIGEST)
    _,parents,flags = checked(data)
    for item in data:
        r = item["row"]
        key = r["class_number"]
        m, = r["meetings"]
        yield dict(course=r["course"],ccn=key,section=r["section"],component=r["kind"],
                   parent_ccn=parents.get(key),first=m["first"],last=m["last"],
                   date_only=key in UNTIMED,confirmed_placeholder=None,
                   conflict_enrollment_notice=key in flags,teaching_conflict_waived=None,
                   section_limit=r["limit"],waitlist_limit=r["waitlist_limit"],source=r["url"],
                   retrieved=item["retrieved"],remaining_seats=None)


def meetings():
    timed,_,flags = checked(extra.load(FILE,DIGEST))
    published = {r["room"]:r for r in gateway.spaces()}
    for r in extra.periods(timed,rules()):
        room = r["physical_room"]
        seats = published.get(room)
        if seats:
            r.update(nominal_ceiling=seats["nominal_seats"],combined_nominal_seats=seats["nominal_seats"],
                     room_source=seats["source"],room_source_refresh=seats["refresh"])
        elif room in ("Cory 521","Undergrad Academic Bldg 125"):
            v = venue._extra(room)
            r.update(nominal_ceiling=v["seats"],combined_nominal_seats=v["seats"],
                     room_source=v["sources"][-1],room_source_refresh=v.get("refreshed"))
        elif room=="Wheeler 120":
            r.update(standard_seats=45,maximum_seats=40,inconsistent_nominal_seats=True,
                     nominal_ceiling=None,combined_nominal_seats=None,room_source=WHEELER)
        yield dict(r,conflict_enrollment_notice=r["ccn"] in flags,teaching_conflict_waived=None,
                   section_limit_as_teaching_capacity=None)


def enhanced():
    yield from prev.refresh(prev.enhanced(),meetings())


def finals():
    for event in extra.exams(extra.load(FILE,DIGEST),ROOMS):
        if event["course"]==CS:
            event["room_nominal"]["The Gateway Building 1210"] = 252
            event["room_sources"]["The Gateway Building 1210"] = gateway.GATEWAY
            event["course_confirmation"] = EXAM
        if event["course"]==EE:
            room = event["room"]
            v = venue._extra(room)
            event["room_nominal"][room] = v["seats"]
            event["room_sources"][room] = v["sources"][0]
        yield event


def alternate_final():
    return dict(course=CS,ccn=MAIN[CS],date="2026-12-14",start="14:30",end=None,
                condition="unavoidable_conflict_and_adjustment_request",room=None,
                automatic_approval=None,source=EXAM,checked=CHECKED)


def fixed_exams(*,include_tentative=False):
    yield from prev.fixed_exams(include_tentative=include_tentative)
    yield from finals()


def instruction():
    return dict(course=CS,source=POLICY,checked=CHECKED,lecture_minutes=50,
                recorded=True,mandatory_in_person_lecture=None,
                discussion_start_week=2,discussion_credit_from_week=4,
                discussion_regular_only_signed_up_section=True,full_regular_credit_sessions=10,
                video_discussion_synchronous=False,full_credit_in_video_track=True,
                published_discussion_days="MTW",published_lab_days="WR",lab_available_asynchronous=True,
                individual_lab_submission=True,free_lab_attendance_choice=True,
                weekly_section_tool_assignment=None,teaching_seats=None)


def dated_lectures():
    """Only numbered syllabus entries checked through 23 November. Not evidence of delivery."""
    calendar = {8:(26,28,31),9:(2,4,9,11,14,16,18,21,23,25,28,30),
                10:(2,5,7,9,12,14,16,19,21,23,26,28,30),11:(2,4,6,9,13,16,18,20,23)}
    n = 0
    for month,days in calendar.items():
        for day in days:
            n += 1
            yield dict(course=CS,ccn=MAIN[CS],number=n,date=date(2026,month,day).isoformat(),
                       source=SITE,delivery_confirmed=None,checked=CHECKED)


def no_lecture():
    for d in ("2026-09-07","2026-11-11","2026-11-25","2026-11-27"):
        yield dict(course=CS,ccn=MAIN[CS],date=d,
                   source=ANNOUNCEMENT if d>="2026-11-25" else SITE,checked=CHECKED)


def cory_overlaps():
    rows = {r["ccn"]:r for r in list(meetings())+list(prev.meetings())}
    for original in prev.cory_overlaps():
        a,b = (rows[k] for k in original["keys"])
        days = sorted(set(a["candidate_dates"]) & set(b["candidate_dates"]))
        yield dict(original,registrations=(a["class_url"],b["class_url"]),
                   limits=(a["section_limit"],b["section_limit"]),
                   common_scheduled_candidates=days,confirmed_common_dates=None,
                   official_equipment_support=prev.cory()["assignment"])


def cbtf():
    return dict(room="Moffitt 175",term="2026-fall",zone="America/Los_Angeles",source=CBTF,
                location=CBTF+"/cbtf-location-175-moffitt",policy=CBTF+"/instructors",
                hours_observed="2026-12-26T06:31:30.768655+00:00",
                hours_sha256="5dc39060808f57a6e6742c8daec75377fe5b135dfd121001b96c48ff1b9d16aa",
                days="MTWRF",start="10:00",end="18:00",regular_seats=72,reduced_distraction_seats=16,
                normal_exam_minutes=50,check_in_before_minutes=10,reserved_for_this_course=None,
                specific_session_times=None,actual_availability=None,verified_holiday_operations=None)


def verify_hours_local(html):
    """Check a locally held public version of the displayed table. No network calls."""
    from bs4 import BeautifulSoup
    from hashlib import sha256

    s = BeautifulSoup(html,"html.parser")
    table, = [t for t in s.select("table") if t.find_previous("h3") and
              t.find_previous("h3").get_text(" ",strip=True)=="At a Glance [Fall 2026]"]
    fields = [[v.get_text(" ",strip=True) for v in r.select("th,td")] for r in table.select("tr")]
    return dict(same_response=sha256(html).hexdigest()==cbtf()["hours_sha256"],
                same_hours=len(fields)==2 and fields[0][0:1]==["Hours"] and
                fields[1][0:1]==["10 AM - 6 PM, Mon - Fri"])


def windows():
    """These are booking windows, not all-day occupancies or inferred appointment grids."""
    records = (("quest",False,"09-09","09-16","09-18"),("quest",True,"09-17","09-24","09-25"),
               ("midterm_1",False,"10-21","10-28","10-30"),("midterm_1",True,"10-26","11-02","11-03"),
               ("midterm_2",False,"11-02","11-09","11-13"),("midterm_2",True,"11-12","11-19","11-20"))
    for key,retake,release,first,last in records:
        yield dict(course=CS,ccn=MAIN[CS],assessment=key,retake=retake,retake_mandatory=False,
                   self_reservation_opens="2026-"+release+"T08:00:00-0"+("8" if release>="11-01" else "7")+":00",
                   first="2026-"+first,last="2026-"+last,room="Moffitt 175",duration_minutes=50,
                   duration_basis="facility_standard" if retake else "course_and_facility",
                   arrival_before_minutes=10,source=EXAM,policy=POLICY,facility_policy=cbtf()["policy"],
                   appointment=None,capacity_for_course=None,checked=CHECKED)


def regular_seat_bound(count):
    """Necessary regular-seat service for one assessment, excluding reduced-distraction seats."""
    if type(count) is not int or count<0:
        raise ValueError("Expected nonnegative regular-seat demand")
    spec = cbtf()
    occupied = spec["normal_exam_minutes"]+spec["check_in_before_minutes"]
    return dict(assumed_regular_demand=count,nominal_regular_seats=spec["regular_seats"],
                regular_seat_minutes_including_check_in=occupied*count,
                minimum_full_room_equivalents_rounded_up=(count+spec["regular_seats"]-1)//spec["regular_seats"],
                appointment_supply_verified=None,student_headcount=None)


def table45_candidates():
    """Alternative 3. Always include the scheduled lecture. Include two independent course policy options."""
    rows = list(meetings())
    c = [r for r in rows if r["course"]==CS]
    discussion = [r["ccn"] for r in c if r["component"]=="DIS"]+[None]
    labs = [r["ccn"] for r in c if r["component"]=="LAB"]+[None]
    index = {r["ccn"]:r for r in rows+list(core.meetings())}
    for common,d,l in product(core.table45_core(),discussion,labs):
        selected = common["keys"]+tuple(k for k in (MAIN[CS],d,l) if k)
        collisions = [(a,b) for a,b in combinations(selected,2) if _overlap(index[a],index[b])]
        yield dict(table=45,alternative=3,keys=selected,units=15,weekly_collisions=collisions,
                   discussion_ccn=d,video_discussion=d is None,lab_ccn=l,asynchronous_lab=l is None,
                   lecture_slot_included=True,registration_zero=[k for k in selected if not index[k]["section_limit"]],
                   policy=POLICY,teaching_assignment_verified=None,authorized_eligibility=None,actual_capacity=None)


def summary():
    reg = list(registration())
    timed = list(meetings())
    lectures = list(dated_lectures())
    candidates = list(table45_candidates())
    compatible = [r for r in candidates if not r["weekly_collisions"]]
    return dict(registered=len(reg),timed=len(timed),date_only=sum(r["date_only"] for r in reg),
                known_nominal=sum(r["nominal_ceiling"] is not None for r in timed),
                zero_limit=sum(not r["section_limit"] for r in reg),
                conflict_notices=sum(r["conflict_enrollment_notice"] for r in reg),
                dated_lecture_labels=len(lectures),lecture_checked_until=lectures[-1]["date"],
                windows=len(list(windows())),new_fixed_exams=len(list(finals())),
                candidate_combinations=len(candidates),no_weekly_overlap=len(compatible),
                no_overlap_by_option=dict(Counter(("video" if r["video_discussion"] else "room")+"_"+
                                          ("async" if r["asynchronous_lab"] else "lab") for r in compatible)),
                guaranteed_capacity=None)


def progress_rows():
    yield dict(school_id="berkeley.edu",term="2026-fall",scenario_id="joint_engineering_45_compsci",
               run_id="berkeley-machine-structures-v1-20261226",evidence_type="real_partial",
               artifact_path="university/policies/BERKELEY_MACHINE_STRUCTURES.md",status="reference_only",
               blocker="teaching_assignments_and_testing_appointments_unobserved",coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(),indent=2))
