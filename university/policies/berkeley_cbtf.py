"""Fall 2026 CBTF booking evidence. No logins, individual bookings or demand records."""
from __future__ import annotations

from collections import Counter
from datetime import date, timedelta
import json

from . import berkeley_machine_structures as cs

TERM = "2026-fall"
BASE = cs.CBTF
STUDENT = BASE+"/students"
RESERVE = STUDENT+"/making-changing-deleting-exam"
DSP = STUDENT+"/dsp-accommodations"
FAQ = BASE+"/instructors/instructor-faq"
MATH = "https://math.berkeley.edu/~apaulin/51%20%28Fall%202026%29.html"
A = "https://cs61a.org/fa26/"
D = "https://ds100.org/fa26/"
C = "https://c88c.org/fa26/"
S20 = "https://stat20.berkeley.edu/fall-2026/"
S131 = "https://stat131a.berkeley.edu/fall-2026/"
S133 = "https://stat133.berkeley.edu/fall-2026/"
S135 = "https://stat135.berkeley.edu/fall-2026/"
ROSTER = ("Berkeley Writing Assessment","Biology 1B","CE 200A","CS 61A","CS 61C","Data 100","Data C88C",
          "Data Science 89","EE 156","EPS 7","EPS 80","EPS C20","Math 51","Mechanical Engineering 106A/206A",
          "Mechanical Engineering 103","PE 177","PE 32","Philosophy 2","Philosophy 25A","Poli Sci 3",
          "Stat 131A","Stat 133","Stat 134","Stat 135","Stat 20")
SOURCES = {
    "CS 61A":("COMPSCI 61A",A,A+"syllabus/"),
    "CS 61C":("COMPSCI 61C",cs.EXAM,cs.POLICY),
    "Data 100":("DATA C100",D,D+"syllabus/"),
    "Data C88C":("DATA C88C",C,C+"syllabus/"),
    "Stat 20":("STAT 20",S20,S20+"syllabus.html"),
    "Stat 131A":("STAT 131A",S131,S131+"syllabus.html"),
    "Stat 133":("STAT 133",S133,S133+"syllabus.html"),
    "Stat 135":("STAT 135",S135+"syllabus.html",S135+"CBTesting.html")
}


def booking():
    return dict(**cs.cbtf(),student_source=STUDENT,reservations=RESERVE,dsp_source=DSP,faq=FAQ,
                software="PrairieTest",advance_booking=True,multiple_courses_same_session_allowed=True,
                standard_sessions_minutes={"exam":60,"final":120},standard_exam_minutes={"exam":50,"final":110},
                late_no_show_if_minutes_after_start_exceed=10,
                self_change_threshold_minutes={"reservation_body":30,"instructor_faq":30,
                                               "reservation_table":90,"stat135_course":90},
                stat135_source=S135+"CBTesting.html",resolved_threshold=None,
                missed_reservation_must_be_removed_before_rebooking=True,rebooking_requires_remaining_slot=True,
                outside_window_override="course_staff_review",override_approved=None,
                accommodation_submission_min_business_days_before_signup=2,
                stat135_submission_min_weeks_before_quiz=1,
                extended_time_factors=(1.5,2.0),extended_may_bridge_sessions=True,
                reduced_distraction_designated_seating=True,room_alone_separate_booking=True,
                room_alone_verified_capacity=None,break_pauses_timer=False,
                unmet_needs="course_staff_arranges_alternative",student_profile=None)


def self_service(minutes_before_start):
    """Compare the published times without inventing a definite cancellation rule."""
    if type(minutes_before_start) is not int:
        raise ValueError("Use whole minutes")
    outcomes = {k:minutes_before_start>=n for k,n in booking()["self_change_threshold_minutes"].items()}
    return dict(by_text=outcomes,all_texts_allow=all(outcomes.values()),some_text_allows=any(outcomes.values()),
                conflicting=len(set(outcomes.values()))>1,actual_platform_decision=None)


def _specs():
    # Separate registration openings, one optional retake across all four blocks.
    yield "CS 61A","midterm_2",False,"10-05","10-09","09-28T18:00","facility_standard"
    for start,end,release in (("10-19","10-20","10-16"),("11-05","11-06","10-29"),
                              ("11-09","11-09","11-05"),("11-10","11-10","11-09")):
        yield "CS 61A","midterm_2",True,start,end,release+"T08:00","facility_standard"
    for w in cs.windows():
        yield ("CS 61C",w["assessment"],w["retake"],w["first"][5:],w["last"][5:],
               w["self_reservation_opens"][5:16],w["duration_basis"])
    yield "Data C88C","midterm_1",False,"10-19","10-23","10-12T08:00","facility_standard"
    yield "Data C88C","midterm_1",True,"11-02","11-05",None,"facility_standard"
    for i,(first,last) in enumerate((("09-28","10-01"),("11-04","11-06"),("12-02","12-04")),1):
        yield "Data 100",f"quizterm_{i}",False,first,last,None,"course_60_minute_slot"
    # The general retake window has no published split by quizterm.
    yield "Data 100","quizterm_pool",True,"12-07","12-11",None,"facility_standard"
    for i,(day,end,release,redo,until,redo_release) in enumerate((
            ("09-08","09-11","09-01","09-14","09-25","09-12"),
            ("09-28","10-02","09-21","10-05","10-16","10-03"),
            ("10-19","10-23","10-12","10-26","11-06","10-24"),
            ("11-19","11-24","11-12","11-30","12-10","11-25")),1):
        yield "Stat 20",f"quiz_{i}",False,day,end,release+"T08:00","course_and_facility"
        yield "Stat 20",f"quiz_{i}",True,redo,until,redo_release+"T08:00","course_and_facility"
    for i,(day,end,redo,until) in enumerate((("10-01","10-02","10-07","10-08"),
                                             ("10-26","10-27","11-02","11-03"),
                                             ("12-02","12-03","12-07","12-08")),1):
        yield "Stat 131A",f"midterm_{i}",False,day,end,None,"course_and_facility"
        yield "Stat 131A",f"midterm_{i}",True,redo,until,None,"course_and_facility"
    for i,(day,end) in enumerate((("09-10","09-11"),("09-21","09-22"),("10-05","10-06"),
                                  ("10-19","10-20"),("11-02","11-03"),("11-16","11-17"),
                                  ("12-01","12-04")),1):
        yield "Stat 133",f"quiz_{i}",False,day,end,None,"facility_standard"
    for i,(day,end) in enumerate((("09-14","09-17"),("09-28","10-01"),
                                  ("10-26","10-29"),("11-16","11-19")),1):
        yield "Stat 135",f"quiz_{i}",False,day,end,None,"course_and_facility"


def windows():
    """One row per published opportunity. Never transform every day into required attendance."""
    for label,key,retake,first,last,opens,basis in _specs():
        code,source,policy = SOURCES[label]
        first,last = "2026-"+first,"2026-"+last
        opens = "2026-"+opens if opens else None
        start,end = date.fromisoformat(first),date.fromisoformat(last)
        if start>end or opens and opens[:10]>first:
            raise ValueError("Invalid published window")
        candidate = [start+timedelta(days=i) for i in range((end-start).days+1)]
        group = code+"/"+key+("/retake" if retake else "/initial")
        yield dict(school_id="berkeley.edu",term=TERM,label=label,course=code,assessment=key,
                   retake=retake,attempt_group=group,window_id=group+"/"+first,
                   shared_retake_window_without_split=key=="quizterm_pool",
                   explicit_retake_max=1 if retake and label in ("CS 61A","Stat 20","Stat 131A") else None,
                   opens=opens,first=first,last=last,zone="America/Los_Angeles",duration_basis=basis,
                   standard_exam_minutes=50,standard_session_minutes=60,
                   weekday_candidates=[d.isoformat() for d in candidate if d.weekday()<5],
                   holiday_operations_verified=None,specific_reservation=None,
                   source=source,policy=policy,checked=cs.CHECKED,
                   syllabus_tentative_calendar_published=label=="Data 100",
                   conflicting_syllabus_end="2026-12-04" if label=="Stat 20" and key=="quiz_4" and retake else None,
                   seat_quota=None,registered_examinees=None,attendance=None)


def differences():
    """STAT 20's syllabus differs from the calendar in signup dates and a test window."""
    syllabus = ("09-01","09-12","09-26","10-03","10-16","10-24","11-07","11-25")
    for w,alt in zip((w for w in windows() if w["label"]=="Stat 20"),syllabus,strict=True):
        day = "2026-"+alt
        if day!=w["opens"][:10] or w["conflicting_syllabus_end"]:
            yield dict(window_id=w["window_id"],calendar_open=w["opens"][:10],syllabus_open=day,
                       calendar_end=w["last"],syllabus_end=w["conflicting_syllabus_end"] or w["last"],
                       calendar=S20,syllabus=S20+"syllabus.html",authoritative_choice=None)


def roster():
    counts = Counter(w["label"] for w in windows())
    for label in ROSTER:
        partial = label=="Math 51"
        yield dict(official_label=label,term=TERM,source=BASE,checked=cs.CHECKED,
                   course=SOURCES[label][0] if counts[label] else "MATH 51" if partial else None,
                   windows=counts[label],frequency_only=partial,
                   coverage="window_evidence" if counts[label] else "component_only" if partial else "roster_only",
                   full_schedule=None,students=None,course_quota=None)


def math51():
    return dict(course="MATH 51",source=MATH,checked=cs.CHECKED,
                lecture_001="friday_discussion_quizzes_about_20_minutes",
                lecture_002="cbtf_self_booking_during_quiz_week",quiz_count=5,quiz_weeks=None,
                ordinary_makeups=False,exceptional_review=True,
                midterms_in_class=("2026-10-01","2026-11-05"),midterm_separate_cbtf_demand=False,
                quiz_dates_confirmed=None)


def summary():
    rows = list(windows())
    return dict(official_labels=len(ROSTER),coverage=dict(Counter(r["coverage"] for r in roster())),
                booking_windows=len(rows),distinct_opportunity_groups=len({r["attempt_group"] for r in rows}),
                initial_windows=sum(not r["retake"] for r in rows),retake_windows=sum(r["retake"] for r in rows),
                booking_openings=sum(bool(r["opens"]) for r in rows),calendar_syllabus_disagreements=len(list(differences())),
                options_with_real_time_slot_or_seat_assignment=0,verified_demand=None)


def progress_rows():
    yield dict(school_id="berkeley.edu",term=TERM,scenario_id="cbtf_booking_windows",
               run_id="berkeley-cbtf-v1-20261226",evidence_type="real_partial",
               artifact_path="university/policies/BERKELEY_CBTF.md",status="reference_only",
               blocker="unobserved_demand_slot_inventory_and_conflicting_change_deadline",coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(),indent=2))
