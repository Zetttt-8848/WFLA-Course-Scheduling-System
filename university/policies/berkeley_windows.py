"""Fall 2026 Berkeley course calendars, test center windows and joint pressure checks.

These are offerings and dated plans. A window is not a set of open seats.
"""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import re

from . import berkeley, berkeley_math as math, load_profiles, teaching_dates

CHECKED = "2026-12-26"
CBTF = "https://rtl.berkeley.edu/services-programs/computer-based-testing-facility-cbtf"
SOURCES = {
    "MATH 51":"https://math.berkeley.edu/~apaulin/51%20(Fall%202026).html",
    "MATH 54":"https://math.berkeley.edu/~kwohm/Math54-FA26.html",
    "54_syllabus":"https://math.berkeley.edu/~kwohm/Syllabus54-FA26.html",
    "54_calendar":"https://math.berkeley.edu/~kwohm/Calendar54-FA26.html",
    "STAT 135":"https://stat135.berkeley.edu/fall-2026/syllabus.html",
    "135_guide":"https://stat135.berkeley.edu/fall-2026/CBTesting.html",
    "STAT 151A":"https://stat151a.berkeley.edu/fall-2026/",
    "COMPSCI 61A":"https://www-inst.eecs.berkeley.edu/~cs61a/fa26/",
    "cbtf":CBTF,
    "capacity":CBTF+"/cbtf-location-175-moffitt",
    "instructors":CBTF+"/instructors",
    "faq":CBTF+"/instructors/instructor-faq",
    "student_faq":CBTF+"/students/student-faqs",
    "reservation":CBTF+"/students/making-changing-deleting-exam",
    "arrival":CBTF+"/students/cbtf-getting-started-students",
}
MATH51_SHA256 = "815bc8c14882793e93e5e094879fbbeb2735ae74a858653ce43c3410010af89f"
REGULAR = 72
SEPARATE = 16
_MATH = {
    "27288": ("MATH 51", "001","TR","09:30","10:59","Wheeler 150"),
    "27289": ("MATH 51", "002","TR","08:00","09:29","Wheeler 150"),
    "22384": ("MATH 54", "001","MWF","08:00","08:59","Wheeler 150"),
    "22385": ("MATH 54", "002","MWF","10:00","10:59","Dwinelle 155"),
}
# Selected STAT instructor schedules. The exact start/end style belongs to that source.
# The final tuple holds a historical Class Search CCN, limit and waitlist cap when checked.
_STAT = (
    ("STAT 135",None,"MWF","11:00","11:59","Hearst Field Annex A1",None),
    ("STAT 135","101","T","09:00","11:00","Etcheverry 3105",None),
    ("STAT 135","102","T","10:00","12:00","Hearst Field Annex B1",("21139",35,6)),
    ("STAT 135","103","T","12:00","14:00","Social Sciences Building 185",None),
    ("STAT 135","104","T","14:00","16:00","Hearst Gym 242",None),
    ("STAT 135","105","T","14:00","16:00","Hearst Mining 310",None),
    ("STAT 135","106","T","16:00","18:00","Moffitt Library 106",("21204",35,6)),
    ("STAT 151A",None,"TR","09:30","11:00","Moffitt Library 145",None),
    ("STAT 151A","101","F","14:00","16:00","The Gateway Building B1012",("20727",35,8)),
    ("STAT 151A","102","F","16:00","18:00","The Gateway Building B1012",("20728",35,8)),
)
_DISCUSSION_QUIZ = {"MATH 51":("09-04","09-18","10-09","10-23","11-13"),
                    "MATH 54":("09-09","09-16","09-23","10-07","10-14","10-21","10-28","11-13","11-18","12-02")}
_CBT = {
    "MATH 51":(("09-07","09-11"),("09-14","09-17"),("10-05","10-08"),("10-19","10-22"),("11-09","11-13")),
    "STAT 135":(("09-14","09-17"),("09-28","10-01"),("10-26","10-29"),("11-16","11-19")),
    "COMPSCI 61A":(("11-05","11-06"),),
}


def teaching():
    """Course evidence and published clock differences; no generated child CCNs."""
    rows = {r["ccn"]:r for r in math.sections() if r["ccn"] in _MATH}
    attrs = {r["room"]:r for r in berkeley.inventory() if r["room"]}
    for ccn,expected in _MATH.items():
        r = rows[ccn]
        if tuple(r[k] for k in ("course","section","days","start","end","room")) != expected:
            raise ValueError("Review Math schedule")
        site_end = {"27288":"11:00","27289":"09:30"}.get(ccn,r["end"])
        yield dict(course=r["course"], section=r["section"], ccn=ccn, component="LEC", days=r["days"],
                   start=r["start"], end=site_end, room=r["room"], nominal_ceiling=r["nominal_ceiling"],
                   room_source=attrs.get(r["room"],{}).get("url"), schedule=math.SOURCE,
                   department_end=r["end"], indexed=r["indexed"], source=SOURCES[r["course"]],
                   required_for_attendance=None, linked_registration=None, actual_seats=None)
    yield dict(course="MATH 51", section=None, ccn=None, component="open_lab", parent_ccn="27289",
               days="TR", start="17:00", end="18:30", room="Wheeler 150", nominal_ceiling=rows["27289"]["nominal_ceiling"],
               room_source=attrs["Wheeler 150"]["url"], schedule=None, department_end=None, indexed=None,
               source=SOURCES["MATH 51"], required_for_attendance=False, linked_registration=None, actual_seats=None)
    for course,section,days,start,end,room,prior in _STAT:
        inv = attrs.get(room,{})
        if inv.get("standard_above_maximum"):
            raise ValueError("Resolve ambiguous ODAC count")
        historical = None
        if prior:
            # Exact course, section, room and start. Historical display ends :59;
            # course website uses rounded ends. Never extend this to the other sections.
            code = course.lower().replace(" ","-")
            url = f"https://classes.berkeley.edu/content/2026-fall-{code}-{section}-lab-{section}"
            historical = dict(source=url,ccn=prior[0],section_max=prior[1],waitlist_max=prior[2],
                              first="2026-08-26",last="2026-12-11",end=f"{int(end[:2])-1:02}:59",
                              status="historical_search_index",reported_age_months_approx=5,
                              units_on_page=4,seat_available=None)
        yield dict(course=course, section=section, ccn=prior[0] if prior else None,
                   component="LEC" if not section else "LAB" if prior else "section",
                   days=days, start=start, end=end, room=room, nominal_ceiling=inv.get("maximum"),
                   room_source=inv.get("url"), schedule=None, department_end=None, indexed=historical,
                   source=SOURCES[course], required_for_attendance=True if section and course=="STAT 151A" else None,
                   linked_registration=None, actual_seats=None)


def attendance():
    """Instructor policies do not generate the missing registration links."""
    yield dict(course="MATH 51", lecture_ccns=("27288",), source=SOURCES["MATH 51"],
               component="discussion", registered_section_only=True, required=True,
               discussion_hours_per_week=3, typical_group_range=(20,30), actual_limit=None)
    yield dict(course="MATH 51", lecture_ccns=("27289",), source=SOURCES["MATH 51"],
               component="open_lab", required=False, discussion_registration_waived=None)
    yield dict(course="MATH 54", lecture_ccns=("22384","22385"), source=SOURCES["54_syllabus"],
               component="discussion", expected_registered_section=True, days="MWF",
               calendar=SOURCES["54_calendar"], no_discussion=("2026-08-26","2026-09-30","2026-11-04"),
               first_discussion="2026-08-28",room=None)
    yield dict(course="STAT 135",source=SOURCES["STAT 135"],component="section",days="T",
               section_credit_attendance_minimum=9,section_credit_denominator=13,
               section_credit_starts="2026-09-08",course_credit_guaranteed=None)
    yield dict(course="STAT 151A",source=SOURCES["STAT 151A"],component="LAB",days="F",
               required=True, dropped_labs_allowed=4, registration_pairing=None)


def discussion_quizzes():
    """The posted dates do not specify section clocks; never use as additional fixed blocks."""
    for course,days in _DISCUSSION_QUIZ.items():
        for number,mmdd in enumerate(days,1):
            is51 = course=="MATH 51"
            yield dict(course=course,lecture_ccns=("27288",) if is51 else ("22384","22385"),
                       date="2026-"+mmdd, number=number, nominal_minutes=20 if is51 else 15,
                       source=SOURCES["MATH 51" if is51 else "54_calendar"],
                       duration_source=SOURCES["MATH 51" if is51 else "54_syllabus"],
                       component="discussion", start=None, end=None, section=None, additional_slot=False)


def fixed_exams():
    """Per lecture. At-lecture records use the lecture as a containing window only."""
    for r in teaching():
        if r["component"]!="LEC":
            continue
        course,ccn = r["course"],r["ccn"]
        key = ccn or course
        source = SOURCES["54_syllabus"] if course=="MATH 54" else r["source"]
        for day in {"MATH 51":("10-01","11-05"),"MATH 54":("09-30","11-04"),
                    "STAT 135":("10-15",),"STAT 151A":("10-13",)}[course]:
            extra = course=="STAT 135"
            yield dict(course=course,ccn=ccn,role="midterm",date="2026-"+day,source=source,
                       start="20:00" if extra else r["start"],end="22:00" if extra else r["end"],
                       clock_basis="published" if extra else "in_class_window",
                       duration_minutes={"MATH 54":45,"STAT 135":120,"STAT 151A":90}.get(course),
                       room="UABX100" if extra else r["room"] if course=="STAT 151A" else None,
                       additional_slot=extra)
        d,a,b,place = {
            "27288":("15","15:00","17:00","RSF Fieldhouse"),
            "27289":("16","15:00","17:00","Wheeler 150"),
            "22384":("14","19:00","22:00",None),
            "22385":("14","08:00","11:00",None),
            "STAT 135":("14","11:30","14:30",None),
            "STAT 151A":("15","15:00","18:00",None)
        }[key]
        yield dict(course=course,ccn=ccn,role="final",date="2026-12-"+d,source=source,
                   start=a,end=b,room=place,clock_basis="published",
                   duration_minutes=120 if course=="MATH 51" else 180,additional_slot=True)


def appointments():
    """Evidence of windows, not sessions. The two departments can compete for nominal seats."""
    holidays = {r["first"] for r in load_profiles()["berkeley.edu"]["calendar"]["breaks"]}
    for course,windows in _CBT.items():
        for n,(a,b) in enumerate(windows,1):
            first,last = "2026-"+a,"2026-"+b
            dates = [d for d in holidays if first<=d<=last]
            yield dict(course=course, ccn={"MATH 51":"27289","COMPSCI 61A":"29147"}.get(course),
                       role="retake_midterm_2" if course=="COMPSCI 61A" else "quiz",
                       number=None if course=="COMPSCI 61A" else n, first=first, last=last,
                       source=SOURCES[course], center_source=CBTF, checked=CHECKED,
                       source_status="indexed_only" if course=="COMPSCI 61A" else "course_website",
                       stated_minutes=50 if course=="STAT 135" else None,
                       nonteaching_dates_in_range=sorted(dates), exact_bookable_dates=None, slots=None)


def lecture_conflicts():
    """Flag only unavoidable overlaps in the displayed lecture and final windows.

    A non-overlapping pair here still requires compatible secondary sections,
    booking authorization, and separate consideration of testing appointments.
    """
    lectures = [r for r in teaching() if r["component"] == "LEC"]
    finals = {(r["course"],r["ccn"]):r for r in fixed_exams() if r["role"] == "final"}
    def clash(a,b):
        return max(a["start"],b["start"]) < min(a["end"],b["end"])
    for a,b in combinations(lectures,2):
        if a["course"]==b["course"]:
            continue
        keys = ((a["course"],a["ccn"]),(b["course"],b["ccn"]))
        fa,fb = (finals[k] for k in keys)
        weekly = bool(set(a["days"]) & set(b["days"])) and clash(a,b)
        exam = fa["date"]==fb["date"] and clash(fa,fb)
        if weekly or exam:
            yield dict(keys=keys, weekly_overlap=weekly, final_overlap=exam,
                       final_date=fa["date"] if exam else None, simultaneous_enrollment=None)


def shared():
    for a,b in combinations(appointments(),2):
        if a["course"] == b["course"]:
            continue
        start,end = max(a["first"],b["first"]),min(a["last"],b["last"])
        if start <= end:
            yield dict(first=start,last=end,events=(a,b), simultaneous_demand=None)


def pressure(math51,stat135):
    """One shared-window sensitivity, excluding other courses and special seats.

    Assume each requested regular appointment occupies a complete standard
    50-minute seat slot. Neither booking volume nor MATH 51 duration is observed.
    """
    if any(type(v) is not int or v < 0 for v in (math51,stat135)):
        raise ValueError("Supply nonnegative whole counts of hypothetical regular appointments")
    count = math51+stat135
    rounds = (count+REGULAR-1)//REGULAR
    return dict(first="2026-09-14",last="2026-09-17", assumption="one_standard_50_minute_slot_per_request",
                hypothetical_counts={"MATH 51 002":math51,"STAT 135":stat135},
                regular_seats=REGULAR, separate_seats_excluded=SEPARATE, standard_appointments=count,
                seat_minutes=50*count, busiest_seat_jobs_at_least=rounds,
                elapsed_minutes_at_least=50*rounds, usable_slots=None, actual_demand=None)


def check_math51(path):
    """Optional authorized HTML comparison. Read schedule metadata only; never execute scripts."""
    raw = Path(path).read_bytes()
    pattern = (r'\{\s*d:"(2026-\d\d-\d\d)",(?:\s*to:"(2026-\d\d-\d\d)",)?\s*w:"Quiz (\d+)",'
               r'\s*lec:"(\d{3})",\s*x:"(At the CBTF|In discussion section)"\s*\}')
    matches = re.findall(pattern,raw.decode("utf-8"))
    expected = [(r["first"],r["last"],str(r["number"]),"002","At the CBTF")
                for r in appointments() if r["course"]=="MATH 51"]
    expected += [(r["date"],"",str(r["number"]),"001","In discussion section")
                 for r in discussion_quizzes() if r["course"]=="MATH 51"]
    return dict(sha256_equal=sha256(raw).hexdigest()==MATH51_SHA256,
                projected_events_equal=sorted(matches)==sorted(expected), matched_pattern_count=len(matches))


def summary():
    rows = list(teaching())
    windows = list(appointments())
    subset = [r for r in rows if r["course"].startswith("STAT ")]
    return dict(checked=CHECKED,sources=SOURCES.copy(), teaching_periods=len(rows),
                stat_periods=len(subset),stat_indexed_labs=sum(bool(r["indexed"]) for r in subset),
                stat_nominal_rooms=sum(r["nominal_ceiling"] is not None for r in subset),
                discussion_quizzes=len(list(discussion_quizzes())),
                exam_lecture_keys=dict(Counter(r["role"] for r in fixed_exams())),
                lecture_or_final_flags=len(list(lecture_conflicts())),
                appointment_windows=len(windows), intersecting_windows=len(list(shared())),
                disjoint_nominal_pools={"regular":REGULAR,"reduced_distraction":SEPARATE},
                reschedule_notice_minutes_candidates=[30,90], reschedule_rule_confirmed=None,
                recommended_arrival_in_advance_minutes=10, confirmed_exam_enrollment=None)


def progress_rows():
    yield dict(school_id="berkeley.edu",term="2026-fall",scenario_id="math_stat_test_windows",
               run_id="berkeley-windows-v1-20261226",evidence_type="real_partial",status="reference_only",
               artifact_path="university/policies/BERKELEY_WINDOWS.md",
               blocker="course_specific_reservations_demand_and_staffed_seats_unknown",coverage=summary())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html",type=Path)
    parser.add_argument("--example",type=int,nargs=2,metavar=("MATH51","STAT135"))
    args = parser.parse_args()
    result = summary()
    if args.html:
        result["comparison"] = check_math51(args.html)
    if args.example is not None:
        result["hypothetical"] = pressure(*args.example)
    print(json.dumps(result,indent=2))
