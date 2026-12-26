"""UC Berkeley 2026 Fall workload, participation and timetable-change evidence."""
from __future__ import annotations

from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

from . import berkeley_discussions as math, berkeley_math as department, berkeley_physics_links as physics
from . import berkeley_table44 as table, berkeley_windows as windows

CHECKED = "2026-12-26"
FILE = Path(__file__).with_name("berkeley-load-review.json")
DIGEST = "b936659be412e24bc301a49ab2d2ce539566189b691d9c23f73dc11dac8b3a59"
CS, PHYS = table.CS, table.PHYS
CREDITS = "https://undergraduate.catalog.berkeley.edu/policies/units-courses"
PARTNERS = table.SITE+"proj5/partnerships/"
DESIGN = table.SITE+"proj5/proj5a/"
ENG = "https://engineering.berkeley.edu/students/"
LATE = ENG+"undergraduate-guide/policies-procedures/enrollment/"
CANCELLATION = "https://sis.berkeley.edu/sites/default/files/how_to_cancel_a_class_section_after_enrollment.pdf#page=1"
CATALOG = {"MATH 53":"1147021","MATH 54":"1147051",CS:"1044261",PHYS:"1184921"}
# In printed order. Do not silently flip the Mathematics 54 outside-work pair.
HOURS = {
    "MATH 53":{"LEC":(3,3),"DIS":(2,3),"outside":(7,8)},
    "MATH 54":{"LEC":(3,3),"DIS":(2,3),"outside":(8,7)},
    CS:{"LEC":(3,3),"DIS":(1,1),"LAB":(2,2),"outside":(6,6)},
    PHYS:{"LEC":(3,3),"DIS":(2,2),"LAB":(2,2),"outside":(5,5)}
}


@lru_cache(maxsize=1)
def _cohort():
    """Read-only internal projection of the 161 dated CCN records."""
    return tuple(table.meetings())


def rechecks():
    """Independent revisit of the 27 gaps, all seven lectures, all 32 Physics pages."""
    text = FILE.read_text(encoding="utf8")
    if sha256(text.encode()).hexdigest()!=DIGEST:
        raise ValueError("Review public page projections")
    roster = {row["ccn"]:row for row in _cohort() if row["component"]=="LEC" or
              row["course"]==PHYS or row["combined_nominal_seats"] is None}
    for row in json.loads(text)["checks"]:
        old = roster.pop(row["ccn"],None)
        if (not old or row["source"]!=old["class_url"] or row["meeting_location"]!=old["physical_room"]
                or row["limit"]!=old["section_limit"]):
            raise ValueError("Registration or facility changed")
        yield dict(row,course=old["course"],component=old["component"],
                   queried_capacity_gap=old["combined_nominal_seats"] is None,
                   location_confirmed=row["meeting_location"] is not None,
                   room_access_verified=None)
    if roster:
        raise ValueError("Missing revisit")


def _minute(clock):
    h,m = map(int,clock.split(":"))
    return 60*h+m


def periods():
    """Room envelopes and typical instruction clocks, not measured focus or staff hours."""
    for row in _cohort():
        n = len(row["days"])
        room = _minute(row["room_end"])-_minute(row["start"])
        usual = _minute(row["room_end"])-_minute(row["usual_instruction_start"])
        if not n or not 0<usual<=room:
            raise ValueError("Review clock convention")
        count = len(row["candidate_dates"])
        yield dict(ccn=row["ccn"],course=row["course"],component=row["component"],
                   section=row["section"],days=row["days"],source=row["class_url"],
                   time_source="https://registrar.berkeley.edu/faculty-staff-resources/"
                               "aacademic-classroom-scheduling/academic-scheduling-policies/",
                   offered_meetings_per_week=n,weekly_booking_minutes=n*room,
                   usual_weekly_instruction_minutes=n*usual,candidate_days=count,
                   candidate_booking_minutes=count*room,candidate_usual_minutes=count*usual,
                   measured_instruction_minutes=None,confirmed_teaching_assignment=None)


def courses():
    """One row per academic code; no multiplication of student workload by section counts."""
    terms = defaultdict(list)
    sources = defaultdict(list)
    for x in periods():
        terms[x["course"]].append(x)
    for x in rechecks():
        if x["component"]=="LEC":
            sources[x["course"]].append(x["source"])
    for course, hours in HOURS.items():
        offerings = terms[course]
        stats = {}
        for component in hours:
            if component=="outside":
                continue
            selected = [r for r in offerings if r["component"]==component]
            sizes = {r["weekly_booking_minutes"] for r in selected}
            if len(sizes)!=1:
                raise ValueError("Review heterogeneous room envelopes")
            contact = {r["ccn"]:r["usual_weekly_instruction_minutes"] for r in selected}
            span = min(contact.values()),max(contact.values())
            room = sizes.pop()
            stats[component] = dict(ccns=len(selected),weekly_booking_per_choice=room,
                                    usual_weekly_instruction_range=span,
                                    usual_weekly_instruction_by_ccn=contact,
                                    weekly_all_offered_room_minutes=sum(r["weekly_booking_minutes"] for r in selected),
                                    all_candidate_days=sum(r["candidate_days"] for r in selected))
        outside = hours["outside"]
        yield dict(course=course,checked=CHECKED,units=4,catalog_term="Fall and Spring",weeks=15,
                   source="https://undergraduate.catalog.berkeley.edu/courses/"+CATALOG[course],
                   source_locator="Durations and Hours",class_sources=sources[course],
                   outside_hours_printed=outside,outside_order_conflict=outside[0]>outside[1],
                   usable_outside_interval=None if outside[0]>outside[1] else outside,
                   contact_hours={k:v for k,v in hours.items() if k!="outside"},
                   catalog_delivery=("in_person","online") if course==CS else ("in_person",),
                   unit_reference_hours_per_week=12,unit_source=CREDITS,components=stats,
                   if_one_each_booking_minutes=sum(r["weekly_booking_per_choice"] for r in stats.values()),
                   if_one_each_usual_range=tuple(sum(r["usual_weekly_instruction_range"][i]
                                                      for r in stats.values()) for i in (0,1)),
                   observed_attendance_minutes=None,staff_total_hours=None)


def burden():
    """A comparison of catalog workload and a hypothetical typical full weekly selection."""
    rows = list(courses())
    return dict(units=sum(r["units"] for r in rows),unit_reference_hours_per_week=3,
                reference_hours_per_week=sum(r["unit_reference_hours_per_week"] for r in rows),
                source=CREDITS,table_scope=table.COURSES,
                one_each_booking_minutes=sum(r["if_one_each_booking_minutes"] for r in rows),
                one_each_usual_range=tuple(sum(r["if_one_each_usual_range"][i] for r in rows) for i in (0,1)),
                assumption="one_timed_section_per_listed_component_in_a_regular_week_including_cs",
                established_student_schedule=None,actual_workload=None,verified_staff_load=None)


def participation():
    """Separate registration requirements, attendance and graded activities."""
    for course in math.COURSES:
        known = course=="MATH 54"
        yield dict(course=course,registration=("LEC","corresponding_DIS"),
                   lecture_attendance_required=False if known else None,
                   discussion_attendance_required=False if known else None,
                   discussion_quiz_dates=10 if known else None,attendance_source=(
                       windows.SOURCES["54_syllabus"] if known else None),
                   registration_source=department.ENROLL,time_conflict_waiver=False,
                   switching_to_full_discussion_risks_both_waitlists=True,
                   individual_exception=None)
    rules = physics.enrollment_rules()
    yield dict(course=PHYS,registration=("LAB","automatic_DIS","automatic_LEC"),
               attend_to_avoid_drop=("LAB","DIS"),weeks=(1,2),switching_allowed=False,
               lecture_attendance_required=None,term_source=rules["source_by_lecture"],
               general_source=rules["general_faq"],time_conflict_waiver=False,
               general_instructions_diverge=True,individual_exception=None)
    yield dict(table.participation(),registration="separate_999_labels_observed",
               timed_signup_link=None,individual_exception=None)


def project_rules():
    return dict(course=CS,project=5,course_syllabus_size=(2,),specific_allowed_sizes=(2,3),
                triple_extra_work=True,partner_required=True,individual_exception_requires_review=True,
                same_course_only=True,retakers_only_with_retakers=True,
                completion_47b_partner_optional=True,cross_course_team_allowed=False,
                timezone="America/Los_Angeles",formation_due="2026-11-10T23:59",
                unpaired_after_deadline="random_assignment",dissolution_requires_review=True,
                reassignment_due="2026-11-16T23:59",reassignment_requires_acceptance=True,
                eligible_for_reassignment=("dissolved_to_solo","originally_solo_47B"),
                revised_design_due="2026-11-20T23:59",same_room_for_development_required=False,
                final_checkoff=table.checkoff(),sources=[table.SOURCES["grading"],PARTNERS,DESIGN,
                                                        table.SOURCES["47B"]],
                assignment_observed=None)


def group_shapes(n):
    """All integer decompositions of one eligible 61B pool. No participant identities.

    Supply first attempts and retakes as two separate calls. Membership,
    exceptions, participant availability and appointment slots are unknown.
    """
    if type(n) is not int or n<0:
        raise ValueError("Supply a nonnegative aggregate group size")
    for triples in range(n%2,n//3+1,2):
        pairs = (n-3*triples)//2
        yield dict(pool_size=n,pairs=pairs,triples=triples,
                   if_one_appointment_per_group=pairs+triples,bookable_appointments=None)


def changes():
    """Academic decisions and changes to institutional sections use different rules."""
    return dict(timezone="America/Los_Angeles",term="2026-fall",scope="College of Engineering",
                source=ENG,early_drop="2026-09-04T23:59",confirmed_early_courses=(PHYS,),
                early_designation_source=physics.ENROLL,
                regular_add_drop="2026-09-16T23:59",variable_units="2026-09-16T23:59",
                nondegree_technical_grading="2026-09-25T23:59",
                humanities_social_or_nontechnical_grading="2026-10-30T23:59",
                petition_deadline="2026-12-04T23:59",hardship_semesters_up_to=2,
                hardship_source=LATE,automatic_petition_approval=False,
                cancellation_reference=dict(source=CANCELLATION,edition="2017-02-15",
                    scope="enrolled_secondary_non_enrollment_section",
                    primary_dropped_with_secondary=True,automatic_student_notice=False,
                    current_system_behavior_verified=None),individual_history=None)


def summary():
    verified = list(rechecks())
    return dict(checked=CHECKED,independent_pages=len(verified),
                by_course=dict(Counter(row["course"] for row in verified)),
                nominal_gaps_revisited=sum(r["queried_capacity_gap"] for r in verified),
                lab_location_unresolved=sum(r["component"]=="LAB" and not r["location_confirmed"]
                                            for r in verified),
                outside_range_conflicts=[r["course"] for r in courses() if r["outside_order_conflict"]],
                load_reference=burden(),team_sizes=project_rules()["specific_allowed_sizes"],
                personal_enrollment=None)


def progress_rows():
    yield dict(school_id="berkeley.edu",term="2026-fall",scenario_id="engineering_44_course_load",
               run_id="berkeley-load-v1-20261226",evidence_type="real_partial",
               artifact_path="university/policies/BERKELEY_LOAD.md",status="reference_only",
               blocker="course_hours_conflict_and_actual_attendance_appointments_unknown",coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(),indent=2))
