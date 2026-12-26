"""Registration placeholders and scheduled meetings for Berkeley Fall 2026 EE 64 and ENGIN 7."""
from __future__ import annotations

from copy import deepcopy
from itertools import combinations, product
import json

from . import berkeley_additions as extra, berkeley_joint_courses as prev, berkeley_gateway as gateway
from .berkeley_alternative import _overlap

FILE = "berkeley-engineering.json"
DIGEST = "c416ca25b789ab399976297cf1ea3992385acad9f5febc292d086899a97fccd2"
EE, E7 = "ELENG 64","ENGIN 7"
MAIN = {EE:"29725",E7:"29278"}
PLACEHOLDERS = {"33400":("DIS","999"),"33401":("LAB","999L")}
MODE = "In-Person Instruction"
CONFLICT = " Time Conflict Enrollment Allowed"
SCHEDULE = "https://www2.eecs.berkeley.edu/Courses/EE64/"
ESG = "https://esg.eecs.berkeley.edu/"
EE7 = "https://classes.berkeley.edu/content/2026-fall-engin-7-001-lec-001"
CS = "https://undergraduate.catalog.berkeley.edu/courses/"
ROOMS = {ccn:["RSF Fieldhouse"] for ccn in MAIN.values()}


def rules():
    return {
        EE:dict(units=4,components=("LEC","DIS","LAB"),catalog=CS+"1063282/overview-aoYks",
                assessment="written_exam",weekly_hours={"LEC":3,"DIS":1,"LAB":3,"outside":5},
                notes_source=SCHEDULE,catalog_summary_by_department=("MATH 54",),
                fall_2026_enforced_prior_any=("MATH 54","PHYSICS 89"),
                initial_registration_keys=("29725","33400","33401"),staff_assigned=("DIS","LAB"),
                reserve_release="during_adjustment",permission_seats="internal_programs_only",
                automatic_clearance=None,checked="2026-12-26"),
        E7:dict(units=4,components=("LEC","DIS","LAB"),catalog=CS+"1066961",
                assessment="written_exam",weekly_hours={"LEC":2,"DIS":1,"LAB":4,"outside":5},
                notes_source=EE7,prior_or_concurrent_any=("MATH 52",),no_credit_after=("ENGIN 77","ENGIN W7"),
                initial_registration_keys=None,staff_assigned=None,automatic_clearance=None,
                checked="2026-12-26")
    }


def checked(observations,placeholders):
    """Validate the full panel, including untimed registration keys, before projecting timed rows."""
    entries = deepcopy(observations)
    flags = set()
    empty = {}
    for entry in entries:
        r = entry["row"]
        ccn = r["class_number"]
        if r["mode"]==MODE+CONFLICT:
            flags.add(ccn)
            r["mode"] = MODE
        if r["mode"]!=MODE:
            raise ValueError("Unexpected delivery mode")
        if not r["meetings"]:
            empty[ccn] = (r["kind"],r["section"])
    if empty!=placeholders:
        raise ValueError("Check placeholder metadata before filtering")
    index,parents = extra.index(entries)
    for ccn in placeholders:
        if ccn not in parents:
            raise ValueError("Unlinked registration placeholder")
    for entry in entries:
        if "linked" in entry:
            entry["linked"] = [r for r in entry["linked"] if r["class_number"] not in placeholders]
    timed = [v for k,v in index.items() if k not in placeholders]
    return timed,parents,flags


def registration():
    """Registration CCNs and possible teaching CCNs are intentionally separate."""
    src = extra.load(FILE,DIGEST)
    _,parents,flags = checked(src,PLACEHOLDERS)
    for item in src:
        r = item["row"]
        key,c = r["class_number"],r["course"]
        top = MAIN[c]
        if parents.get(key,key)!=top or key in PLACEHOLDERS and c!=EE:
            raise ValueError("Review lecture or placeholder")
        yield dict(ccn=key,course=c,section=r["section"],component=r["kind"],parent_ccn=parents.get(key),
                   section_limit=r["limit"],waitlist_limit=r["waitlist_limit"],source=r["url"],
                   retrieved=item["retrieved"],placeholder=key in PLACEHOLDERS,teaching_clock=bool(r["meetings"]),
                   conflict_enrollment_notice=key in flags,teaching_conflict_waived=None,
                   initial_registration_key=key in rules()[EE]["initial_registration_keys"] if c==EE else None,
                   actual_availability=None)


def meetings():
    timed,_,flags = checked(extra.load(FILE,DIGEST),PLACEHOLDERS)
    spaces = {v["room"]:v for v in gateway.spaces()}
    for row in extra.periods(timed,rules()):
        current = spaces.get(row["physical_room"])
        if current and current["nominal_seats"] is not None:
            row.update(nominal_ceiling=current["nominal_seats"],combined_nominal_seats=current["nominal_seats"],
                       room_source=current["source"],room_source_refresh=current["refresh"])
        staff = row["course"]==EE and row["component"]!="LEC"
        yield dict(row,staff_assignment_required=True if staff else None,
                   conflict_enrollment_notice=row["ccn"] in flags,teaching_conflict_waived=None,
                   section_limit_as_teaching_capacity=None)


def refresh(old,updates,*,new_courses=()):
    """Merge on CCN and checked meeting fields. Keep anonymous pool and department provenance."""
    added = list(updates)
    by_key = {r["ccn"]:r for r in added}
    if len(by_key)!=len(added) or None in by_key:
        raise ValueError("Invalid update identifiers")
    known = set()
    identity = ("course","section","component","days","start","end","raw_room","fixed_units")
    for earlier in old:
        ccn = earlier["ccn"]
        if ccn not in by_key:
            yield earlier
            continue
        r = by_key[ccn]
        if (ccn in known or r["course"] in new_courses or
                any(r[k]!=earlier[k] for k in identity)):
            raise ValueError(f"Review changed department meeting {ccn}")
        known.add(ccn)
        merged = {**earlier,**r}
        for k in ("pool","key","occurrence","credit_status","staff_keys","credit_sources","source"):
            merged[k] = earlier[k]
        if earlier["combined_nominal_seats"] is not None and r["combined_nominal_seats"] is None:
            for k in ("combined_nominal_seats","nominal_ceiling","room_source"):
                merged[k] = earlier.get(k)
        yield merged
    for ccn,r in by_key.items():
        if ccn not in known:
            if r["course"] not in new_courses:
                raise ValueError(f"Missing department match {ccn}")
            yield r


def enhanced():
    yield from refresh(prev.enhanced(),meetings(),new_courses=(E7,))


def plans():
    yield from prev.project(enhanced())


def finals():
    yield from extra.exams(extra.load(FILE,DIGEST),ROOMS)


def midterms():
    for date in ("2026-09-29","2026-11-03"):
        yield dict(course=E7,ccn="29278",keys=["29278"],role="midterm",date=date,start="19:00",end="21:00",
                   duration_minutes=120,source=EE7,checked="2026-12-26",additional_slot=True,
                   clock_basis="published",tentative=False,room=None,rooms=[],room_nominal={},
                   room_sources={},exam_seating_capacity=None,room_split=None)


def fixed_exams(*,include_tentative=False):
    yield from prev.fixed_exams(include_tentative=include_tentative)
    yield from finals()
    yield from midterms()


def attendance_candidates(rows=None):
    """Conditional one of each, not evidence of a free choice or a DIS to LAB authorization."""
    if rows is None:
        rows = list(meetings())
    for c in (EE,E7):
        chosen = [r for r in rows if r["course"]==c]
        groups = [[r for r in chosen if r["component"]==k] for k in rules()[c]["components"]]
        if len(groups[0])!=1 or not all(groups):
            raise ValueError("Missing component in lecture group")
        for lec,dis,lab in product(*groups):
            trio = lec,dis,lab
            if any(r["parent_ccn"]!=lec["ccn"] for r in (dis,lab)):
                raise ValueError("Incorrect parent")
            yield dict(course=c,keys=tuple(r["ccn"] for r in trio),
                       panel_url=lec["panel_url"],section_limits=tuple(r["section_limit"] for r in trio),
                       two_component_attendance_assumed=True,staff_assignment=c==EE or None,
                       weekly_overlap=any(_overlap(a,b) for a,b in combinations(trio,2)),
                       explicit_dis_to_lab_link=None,authorized_pair=None,actual_capacity=None)


def cory():
    """Separate the equipment description from a room booking or an assignment license."""
    return dict(room="Cory 125",assignment=ESG+"lab-assignment-fall-2026/",
                assignment_dates=("2026-08-26","2026-12-11"),courses=(EE,"ELENG 105"),
                former_label="EE 16B",former_lab_source=ESG+"wiki/ee-16b/",
                former_station_labels=(33,53),former_student_stations=20,former_staff_stations=1,
                ee105_lab_source=ESG+"wiki/ee-105/",ee105_station_labels=(1,12),
                ee105_undated_lab_headcount=34,equipment_edition=None,
                verified_fall_station_map=None,nominal_seating=None,permission_for_co_use=None,
                checked="2026-12-26")


def cory_overlaps():
    """Weekly co-location only. The legacy station labels do not prove permission."""
    a = [r for r in meetings() if r["physical_room"]=="Cory 125" and r["course"]==EE]
    b = [r for r in prev.enhanced() if r["physical_room"]=="Cory 125" and r["course"]=="ELENG 105"]
    for x,y in product(a,b):
        if (x["days"],x["start"],x["end"])==(y["days"],y["start"],y["end"]):
            yield dict(keys=(x["ccn"],y["ccn"]),days=x["days"],start=x["start"],room_end=x["room_end"],
                       room=x["physical_room"],courses=(EE,"ELENG 105"),sources=(x["class_url"],y["source"]),
                       confirmed_common_dates=None,simultaneous_permission=None,stations_verified=None)


def table45_candidates():
    """Only alternative 1. Include zero limits and conflicting cases to expose each filter."""
    rows = list(meetings())
    index = {r["ccn"]:r for r in rows+list(prev.meetings())}
    options = [o for o in attendance_candidates(rows) if o["course"]==EE]
    for core,o in product(prev.table45_core(),options):
        selected = core["keys"]+o["keys"]
        conflicts = [(a,b) for a,b in combinations(selected,2) if _overlap(index[a],index[b])]
        zero = [k for k in selected if index[k]["section_limit"]==0]
        yield dict(table=45,alternative=1,keys=selected,units=15,weekly_collisions=conflicts,
                   zero_limit=zero,clock_and_positive_limits_only=not conflicts and not zero,
                   initial_ee_keys=rules()[EE]["initial_registration_keys"],
                   authorized_assignment=None,verified_transition=None,actual_capacity=None)


def lab_sensitivity():
    """Two conditional assignment bounds for alternative 1, never confirmed capacity."""
    allowed = [v for v in table45_candidates() if v["clock_and_positive_limits_only"]]
    possible = {v["keys"][-1] for v in allowed}
    shared = {v["keys"][0] for v in cory_overlaps()}
    limits = {r["ccn"]:r["section_limit"] for r in meetings()}
    for scenario,keys in (("allow_legacy_station_partition",possible),("assume_ee105_exclusive",possible-shared)):
        yield dict(condition=scenario,table=45,alternative=1,lab_keys=sorted(keys),
                   conditional_lab_limit=sum(limits[k] for k in keys),one_timed_lab_per_student_assumed=True,
                   all_published_limits_apply_to_teaching_assumed=True,
                   assignment_verified=None,room_permission=None,physical_limit=None)


def summary():
    rows = list(meetings())
    reg = list(registration())
    missing = sorted({c for p in plans() for c in p["projected_missing"]})
    names = {c for p in prev.paths.bundles() for c in p["named_courses"]}
    candidates = list(table45_candidates())
    return dict(ccns=len(reg),timed_rows=len(rows),new_timed_rows=sum(r["course"]==E7 for r in rows),
                placeholder_count=sum(r["placeholder"] for r in reg),
                conflict_notices=sum(r["conflict_enrollment_notice"] for r in reg),
                nominal_observations=sum(r["nominal_ceiling"] is not None for r in rows),
                finals=len(list(finals())),midterms=len(list(midterms())),named_codes=len(names),
                observed_named_codes=len(names)-len(missing),missing_codes=missing,
                table45_candidates=len(candidates),
                table45_after_clock_and_positive_limits=sum(r["clock_and_positive_limits_only"] for r in candidates),
                conditional_lab_limits={r["condition"]:r["conditional_lab_limit"] for r in lab_sensitivity()},
                guaranteed_capacity=None)


def progress_rows():
    yield dict(school_id="berkeley.edu",term="2026-fall",scenario_id="joint_engineering_45_eleng",
               run_id="berkeley-engineering-v1-20261226",evidence_type="real_partial",
               artifact_path="university/policies/BERKELEY_ENGINEERING.md",status="reference_only",
               blocker="staff_assignments_and_cory_125_station_use_unconfirmed",coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(),indent=2))
