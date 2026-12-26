"""Fall 2026 Berkeley engineering table 44 teaching evidence, with uncertain slots separated."""
from __future__ import annotations

from collections import Counter
from datetime import date,timedelta
from hashlib import sha256
import json
from pathlib import Path

from university.census.faculty_detail.extension import berkeley_eecs as eecs, berkeley_physics as physics
from . import berkeley as campus, berkeley_booking as booking, berkeley_discussions as math
from . import berkeley_math_dates as dates, berkeley_physics_links as exams, load_profiles, teaching_dates

CHECKED = "2026-12-26"
FILE = Path(__file__).with_name("berkeley-61b-dates.json")
DIGEST = "0ccbaf194da56e8765cd00c31ea05472304677a82208c17b458623913080411c"
CS,PHYS = exams.CS,exams.PHYSICS
COURSES = (*math.COURSES, CS, PHYS)
SITE = "https://fa26.datastructur.es/"
SOURCES = {
    "calendar":SITE, "grading":SITE+"policies/", "checkoff":SITE+"proj5/checkoff/",
    "47B":SITE+"policies/cs47b/", "47B_catalog":"https://undergraduate.catalog.berkeley.edu/courses/1044141/overview-aoYks",
    "61B_catalog":"https://undergraduate.catalog.berkeley.edu/courses/1044261",
    "61BL_catalog":"https://undergraduate.catalog.berkeley.edu/courses/1044271",
    "eecs":"https://www2.eecs.berkeley.edu/Scheduling/CS/schedule-f.html",
    "physics":"https://undergraduate.catalog.berkeley.edu/courses/1184921"
}
PLACEHOLDERS = {"29605":("999","DIS",4,5),"29606":("999A","LAB",6,7)}
# Teaching-week Monday markers. The institution still supplies teaching days.
_NO_SECTION = {"LEC":{}, "DIS":{"2026-08-24":"opening_week","2026-09-07":"labor_day_week",
                                "2026-11-23":"thanksgiving"},
               "LAB":{"2026-11-16":"no_lab_13","2026-11-23":"thanksgiving",
                      "2026-11-30":"project_5_checkoff_instead"}}


def _load():
    text = FILE.read_text(encoding="utf8")
    if sha256(text.encode()).hexdigest()!=DIGEST:
        raise ValueError("Review CS 61B class page snapshot")
    return json.loads(text)["checks"]


def _compare(checks):
    rows = {r["class_number"]:r for r in eecs.class_rows() if r["course"]==CS}
    for check in checks:
        row = check["row"]
        key = row["class_number"]
        original = rows.pop(key,None)
        if (not original or row["units"] != 4 or original.get("units") not in (None,4) or
                any(row[k]!=original[k] for k in
                    ("term","course","section","kind","limit","waitlist_limit","url"))):
            raise ValueError("CCN or published limit differs from the independent snapshot")
        if row["mode"]!=original.get("mode_display",original["mode"]):
            raise ValueError("Delivery or conflict label changed")
        slot = math._period(row)
        if (not slot["first"] or slot["last"]<slot["first"] or
                any(slot[k]!=v for k,v in math._period(original).items() if k not in ("first","last"))):
            raise ValueError("Class location, time or date mismatch")
        yield key,dict(original,meetings=row["meetings"],course_units=row["units"],date_retrieved=check["retrieved"],
                       direct_mode=row["mode"],associated_url=row["associated_url"])
    if rows:
        raise ValueError("Incomplete CS child set")


def registration_only():
    """The two 999 labels are not physical teaching or free time."""
    for ccn,r in _compare(_load()):
        if ccn not in PLACEHOLDERS:
            continue
        (m,) = r["meetings"]
        if (r["section"],r["kind"],m["start"],m["end"])!=PLACEHOLDERS[ccn] or m["days"]!="U" or m["room"]:
            raise ValueError("Review short Sunday records")
        yield dict(course=CS,ccn=ccn,component=r["kind"],section=r["section"],parent_ccn=r["lecture_number"],
                   source=r["url"],registration_limit=r["limit"],registration_total=r["enrolled"],
                   raw=math._period(r),usable_clock=None,physical_room=None,physical_seats=None,
                   actual_assignment=None,reason="one_minute_unlocated_999_label")


def _week(d):
    day = date.fromisoformat(d)
    return (day-timedelta(days=day.weekday())).isoformat()


def _other_rows():
    direct = {k:r for k,r in _compare(_load()) if k not in PLACEHOLDERS}
    for r in physics.class_rows():
        if r["course"]==PHYS:
            if r["class_number"] in direct:
                raise ValueError("Duplicate CCN")
            direct[r["class_number"]] = r
    return direct


def _join(rows):
    profile = load_profiles()["berkeley.edu"]
    direct = _other_rows()
    for base in rows:
        if base["course"] not in (CS,PHYS):
            yield base
            continue
        key = base["ccn"]
        row = direct.pop(key,None)
        if (not row or row["kind"] != base["component"] or row["course"] != base["course"]
                or row["section"]!=base["section"] or row["limit"]!=base["historical_limit"]
                or row["course_units"] != base["fixed_units"]):
            raise ValueError("Review P66 and class page correspondence")
        slot = math._period(row)
        if (any(base[k]!=slot[k] for k in ("days","start","end")) or base["raw_room"]!=slot["room"]
                or not slot["first"] or not slot["last"]):
            raise ValueError("Review timed classroom source")
        booked = booking.slot(slot["days"],slot["start"],slot["end"])
        regular = tuple(d for d in teaching_dates(profile,slot["days"]) if slot["first"]<=d<=slot["last"])
        is_cs = row["course"] == CS
        exclusions = _NO_SECTION[row["kind"]] if is_cs else {}
        removed = {d:exclusions[_week(d)] for d in regular if _week(d) in exclusions}
        parent = row["lecture_number"]
        yield dict(base,**slot,room_end=booked["room_end"],
                   usual_instruction_start=booked["usual_instruction_start"],
                   parent_ccn=None if parent==key else parent,lecture_ccn=parent,
                   class_url=row["url"],registration_mode=row.get("direct_mode",row["mode"]),
                   section_limit=row["limit"],waitlist_limit=row["waitlist_limit"],
                   date_source=row["url"],date_checked=CHECKED,regular_dates=regular,
                   candidate_dates=tuple(d for d in regular if d not in removed),
                   calendar_exclusions=removed,course_calendar=SITE if is_cs else None,
                   individual_eligibility=None,observed_attendance=None,
                   physical_assignment_verified=None,room_bookings_verified=None,
                   registration_calendar_applies_to_real_section=None,
                   status=("lecture" if row["kind"]=="LEC" else "timed_section_unmapped_to_signups"
                           if is_cs else "registration_component"))
    if direct:
        raise ValueError("New course or missing CCN requires revalidation")


def enhanced():
    """P70 with the aligned CS and Physics evidence. No Sunday labels added."""
    yield from _join(dates.enhanced())


def meetings():
    """The four table-44 courses only. Components do not multiply the four course units."""
    yield from (r for r in enhanced() if r["course"] in COURSES)


def margins():
    """Post-term registration marginals are not evidence of physical attendance."""
    groups = {}
    for ccn,r in _compare(_load()):
        k = "registration" if ccn in PLACEHOLDERS else "timed"
        key = (r["kind"],k)
        group = groups.setdefault(key, dict(component=r["kind"],kind=k,sections=0,
                                            listed_limit=0,registered=0,actual_attendance=None))
        group["sections"] += 1
        group["listed_limit"] += r["limit"]
        group["registered"] += r["enrolled"]
    yield from groups.values()


def participation():
    """Course-level grading and appointment rules are distinct from SIS registration."""
    return dict(course=CS,lecture_attendance_required=False,recordings=True,
                lab_attendance_grading="opt_in",discussion_attendance_grading="opt_in",
                full_mark_attendances_if_selected={"DIS":10,"LAB":10},
                syllabus_count={"DIS":12,"LAB":13},syllabus_lab1_excluded=True,
                calendar_cancellations=_NO_SECTION["LAB"].copy(),
                calendar_counts_override_grading=None,actual_signups=None,
                lecture_conflict_label=True,other_department_override=None,
                source=SOURCES["grading"],calendar=SITE)


def checkoff():
    """A separate in-person appointment is required. No pair, duration or room inferred."""
    return dict(courses=(CS,"COMPSCI 47B"),role="project_5_checkoff",
                first="2026-11-30",last="2026-12-04",main_first="2026-12-02",
                main_last="2026-12-04",assignment_required=True,all_members_in_person_expected=True,
                usual_ten_minute_delay=False,start=None,end=None,duration=None,
                appointment_capacity=None,assigned_room=None,source=SOURCES["checkoff"],
                additional_sources=[SITE,SOURCES["47B"]])


def related():
    """Do not substitute a related course or turn a shared project into a shared enrollment."""
    matches = [r for r in campus.sections() if r["course"]=="COMPSCI 47B"]
    if len(matches)!=1 or matches[0]["ccn"]!="29974" or matches[0]["component"]!="SLF":
        raise ValueError("Review current CS 47B schedule")
    return dict(course=CS,no_credit_after=("COMPSCI 47B","COMPSCI 61BL"),source=SOURCES["61B_catalog"],
                completion_course=dict(course="COMPSCI 47B",ccn="29974",component="SLF",units=1,
                    lecture_required=False,exam_required=False,shared_project_checkoff=True,
                    prerequisites=("prior_data_structures_course","COMPSCI 9G","instructor_consent"),
                    engineering_substitution_permissions=("College of Engineering","EECS"),
                    entitlement=None,sources=[matches[0]["source"],SOURCES["47B"],SOURCES["47B_catalog"]]),
                laboratory_variant=dict(course="COMPSCI 61BL",units=4,
                    in_eecs_fall_table=any(r["course"]=="COMPSCI 61BL" for r in campus.sections()),
                    sources=[SOURCES["eecs"],SOURCES["61BL_catalog"]]),
                shared_registration_capacity=None)


def summary():
    rows = list(meetings())
    return dict(checked=CHECKED,ccns=len({r["ccn"] for r in rows}),
                components=dict(Counter(r["course"] for r in rows)),
                first_last_observed=sum(bool(r["first"] and r["last"]) for r in rows),
                missing_room=sum(not r["physical_room"] for r in rows),
                missing_nominal=sum(r["combined_nominal_seats"] is None for r in rows),
                individual_cs_checks=len(_load()),cs_registration_margins=list(margins()),
                cs_excluded_candidate_days=dict(Counter(code for r in rows if r["course"]==CS
                                                         for code in r["calendar_exclusions"].values())),
                cs_non_teaching_labels=len(list(registration_only())),
                appointment_required=checkoff()["assignment_required"],certified_registration=None)


def progress_rows():
    yield dict(school_id="berkeley.edu",term="2026-fall",scenario_id="engineering_44_section_audit",
               run_id="berkeley-table44-v1-20261226",evidence_type="real_partial",
               artifact_path="university/policies/BERKELEY_TABLE44.md",status="reference_only",
               blocker="cs_signups_physics_labs_and_actual_availability_unobserved",coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(),indent=2))
