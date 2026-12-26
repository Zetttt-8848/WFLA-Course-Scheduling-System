"""Berkeley fall 2026 EECS joint tables 40 and 44. Observed, non-exhaustive alternatives."""
from __future__ import annotations

from itertools import product
import json

from university.census.faculty_detail.extension import berkeley_paths as paths
from . import berkeley_additions as extra, berkeley_table44 as table, berkeley_physics_links as seven

FILE = "berkeley-alternative.json"
DIGEST = "872b0928d78a459a4bb478f2814cfc0c59b39016f2f9c22ee72e9c5d482c779b"
CAT = "https://undergraduate.catalog.berkeley.edu/courses/"
MSE, B, BL = "MATSCI 45","PHYSICS 5B","PHYSICS 5BL"
ROOMS = {"29454":["Latimer 120"],"23581":["Physics Building 3"]}


def rules():
    """Prerequisite conjunctions by group; no student profile is implied."""
    return {
        MSE:dict(units=3,components=("LEC",),catalog=CAT+"1543181/overview-aoYks",
                 assessment="written_exam",review="high_school_AP_or_honors_chemistry_and_physics",
                 weekly_hours={"LEC":3,"outside":6},automatic_clearance=None),
        B:dict(units=3,components=("LEC","DIS"),catalog=CAT+"1254301/overview-aoYks",
               assessment="written_exam",prior_any=("PHYSICS 5A","PHYSICS 7A"),
               prior_or_concurrent_any=("MATH 53",),weekly_hours={"LEC":3,"DIS":2,"outside":4},
               repeat_only_for_deficient_grade=True,automatic_clearance=None),
        BL:dict(units=2,components=("LAB",),catalog=CAT+"1254311/overview-aoYks",
                assessment="alternative_final",prior_any=("PHYSICS 5A","PHYSICS 7A"),
                prior_or_concurrent_any=(B,"PHYSICS 7B"),early_drop_source=seven.ENROLL,
                repeat_only_for_deficient_grade=True,weekly_hours={"LAB":5,"outside":2},
                automatic_clearance=None)
    }


def meetings():
    yield from extra.periods(extra.load(FILE,DIGEST),rules())


def enhanced():
    yield from extra.combine(table.enhanced(),meetings())


def teaching():
    """All timed records for both tracks. Excludes the separate Sunday labels."""
    yield from extra.combine(table.meetings(),meetings())


def finals():
    yield from extra.exams(extra.load(FILE,DIGEST),ROOMS)


def fixed_exams(*,include_tentative=False):
    yield from seven.fixed_exams(include_tentative=include_tentative)
    yield from finals()


def plans():
    credits = {r["course"]:r["fixed_units"] for r in teaching()}
    for p in paths.bundles():
        if p["table"] not in (40,44):
            continue
        if p["unresolved_slots"] or not set(p["named_courses"])<=credits.keys():
            raise ValueError("Review named sample and catalog matches")
        yield dict(p,source=paths.PROGRAMS,
                   course_units={k:credits[k] for k in p["named_courses"]},
                   projected_units=sum(credits[k] for k in p["named_courses"]),
                   prior_missing=list(p["missing_in_slice"]),current_missing_course_codes=[],
                   all_sections_exhaustive=False)


def _overlap(a,b):
    return (max(a["start"],b["start"]) < min(a["room_end"],b["room_end"])
            and bool(set(a["candidate_dates"]) & set(b["candidate_dates"])))


def physics_options():
    """Lecture-to-discussion is explicit in SIS. The separate 5BL choice is a study-plan combination."""
    rows = list(meetings())
    lec, = [r for r in rows if r["course"]==B and r["component"]=="LEC"]
    dis = [r for r in rows if r["course"]==B and r["component"]=="DIS"]
    labs = [r for r in rows if r["course"]==BL]
    materials, = [r for r in rows if r["course"]==MSE]
    for d,l in product(dis,labs):
        if d["parent_ccn"]!=lec["ccn"] or l["parent_ccn"] is not None:
            raise ValueError("Review section association")
        chosen = lec,d,l
        yield dict(courses=(B,BL),keys=tuple(r["ccn"] for r in chosen),
                   lecture_ccn=lec["ccn"],discussion_ccn=d["ccn"],lab_ccn=l["ccn"],
                   section_limits=tuple(r["section_limit"] for r in chosen),
                   nominal_seats=tuple(r["combined_nominal_seats"] for r in chosen),
                   lecture_discussion_source=d["panel_url"],separate_lab_source=l["class_url"],
                   course_combination_source=paths.PROGRAMS,lab_compulsorily_linked_by_sis=None,
                   weekly_overlap=any(_overlap(a,b) for a,b in ((lec,d),(lec,l),(d,l))),
                   clashes_with_matsci_45=any(_overlap(a,materials) for a in chosen),
                   units=5,personal_eligibility=None,actual_capacity=None)


def lab_bounds():
    """One cut per scope in this observed subset, ignoring all other classes and approvals."""
    rows = {r["ccn"]:r for r in meetings()}
    pairs = [p for p in physics_options() if not p["weekly_overlap"]]
    for scope in ("table_40","both_tables"):
        eligible = sorted({p["lab_ccn"] for p in pairs
                           if scope!="table_40" or not p["clashes_with_matsci_45"]})
        yield dict(scope=scope,condition="selected_5B_and_5BL_observed_sections_only",
                   lab_keys=eligible,lab_limit_sum=sum(rows[k]["section_limit"] for k in eligible),
                   assignment_exists=None,physical_capacity=None)


def cross_checks():
    """Additional inputs that eliminate primary/secondary choices under the stated meeting dates."""
    rows = list(teaching())
    for a,b in product((r for r in rows if r["course"] in rules()),
                       (r for r in rows if r["course"] in table.COURSES)):
        if _overlap(a,b):
            dates = sorted(set(a["candidate_dates"]) & set(b["candidate_dates"]))
            yield dict(keys=(a["ccn"],b["ccn"]),courses=(a["course"],b["course"]),
                       components=(a["component"],b["component"]),first_candidate=dates[0],
                       candidate_days=len(dates),start=max(a["start"],b["start"]),
                       end=min(a["room_end"],b["room_end"]),
                       observed_coenrollment=None,requires_both_in_selected_path=True)


def summary():
    rows = list(meetings())
    labs = [r for r in rows if r["course"]==BL]
    return dict(ccns=len(rows),known_nominal=sum(r["nominal_ceiling"] is not None for r in rows),
                lecture_discussion_pairs=sum(r["parent_ccn"] is not None for r in rows),
                known_lab_units=rules()[BL]["units"],observed_labs=len(labs),
                lab_limit_in_observed_set=sum(r["section_limit"] for r in labs),
                compatible_combinations=sum(not r["weekly_overlap"] for r in physics_options()),
                new_scheduled_finals=len(list(finals())),
                pathways=[(r["table"],r["alternative"],r["projected_units"]) for r in plans()],
                guaranteed_capacity=None)


def progress_rows():
    yield dict(school_id="berkeley.edu",term="2026-fall",scenario_id="joint_engineering_40_44",
               run_id="berkeley-alternative-v1-20261226",evidence_type="real_partial",
               artifact_path="university/policies/BERKELEY_ALTERNATIVE.md",status="reference_only",
               blocker="5bl_room_seats_and_full_catalog_of_sections_unconfirmed",coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(),indent=2))
