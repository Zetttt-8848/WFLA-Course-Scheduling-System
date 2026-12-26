"""Fall 2026 joint-engineering sample coverage and extra registration observations."""
from __future__ import annotations

from itertools import combinations, product
import json

from university.census.faculty_detail.extension import berkeley_paths as paths
from . import berkeley_additions as extra, berkeley_alternative as prev

FILE = "berkeley-joint-courses.json"
DIGEST = "fed6aaa5de83118087c1d993cfb7b7c7601b4195edde7cc8638b830f2857518a"
ROOMS = {"29457":["Physics Building 4"],"29298":["Hearst Mining 348"],
         "29665":["Dwinelle 145"],"30179":["GSPP 150"],
         "23018":["Morgan 101","Mulford 159"],"22805":["McCone 141"],
         "24559":["Tan 180","Wheeler 222"],"22848":["Physics Building 3"]}
UAB = "https://classrooms.berkeley.edu/uab-129"
EXAMPLE = "https://registrar.berkeley.edu/sites/default/files/pdf/CS_Room_Characteristics.pdf#page=5"
MISSING = "https://classes.berkeley.edu/content/2026-fall-physics-12-001-lec-001"
CORE = ("ENGIN 40","MATSCI 102","PHYSICS 137A")


def _spec(page,units,outside,discussion=0,assessment="written_exam",**review):
    """Fall catalog hours, not class minutes. Conditions below require individual review."""
    hours = {"LEC":3}
    if discussion:
        hours["DIS"] = discussion
    hours["outside"] = outside
    return dict(catalog=prev.CAT+page,units=units,components=("LEC","DIS") if discussion else ("LEC",),
                weekly_hours=hours,assessment=assessment,checked="2026-12-26",
                automatic_clearance=None,**review)


def rules():
    return {
        "ENGIN 40":_spec("1545451",4,8,1,prior_all=("PHYSICS 7B","MATH 54"),recommended=("CHEM 1B",)),
        "MATSCI 102":_spec("1147831",3,6,prior_all=("MATSCI 45",)),
        "MATSCI 131":_spec("1648471",3,6,assessment="no_final",prior_all=("MATSCI 45","MECENG C85"),
                           instructor_consent_alternative=True,recommended=("ENGIN 29","PHYSICS 7A"),
                           optional=("ENGIN 26",)),
        "NUCENG 100":_spec("1167901/overview-aoYks",3,6,prior_all=("PHYSICS 7A","PHYSICS 7B","MATH 53")),
        "NUCENG 101":_spec("1167911",4,8,1,prior_all=("PHYSICS 7C","NUCENG 100")),
        "PHYSICS 5A":_spec("1254291",3,4,2,prior_all=("MATH 51",),prior_or_concurrent_any=("MATH 52",),
                           minimum_grade="C- or Passed"),
        "PHYSICS 89":_spec("1184991",4,7,2,prior_all=("MATH 53",),
                           prior_or_concurrent_any=("PHYSICS 5A","PHYSICS 7A"),
                           instructor_consent_alternative=True),
        "PHYSICS 137A":_spec("1183731",4,8,1,prior_chains=(("PHYSICS 5A","PHYSICS 5B","PHYSICS 5C"),
                                                         ("PHYSICS 7A","PHYSICS 7B","PHYSICS 7C"))),
        "PHYSICS 141A":_spec("1183771/overview-aoYks",4,8,1,prior_all=("PHYSICS 137A",),
                             prior_or_concurrent_any=("PHYSICS 137B",)),
    }


def meetings():
    for r in extra.periods(extra.load(FILE,DIGEST),rules()):
        if r["physical_room"]=="Undergrad Academic Bldg 129":
            r.update(nominal_ceiling=108,combined_nominal_seats=108,room_source=UAB,
                     room_source_refresh="2026-06")
        if r["physical_room"]=="GSPP 150":
            # A furnishing example is not a current seat inventory.
            r.update(historical_example_seats=86,historical_example_source=EXAMPLE)
        yield r


def enhanced():
    yield from extra.combine(prev.enhanced(),meetings())


def finals():
    yield from extra.exams(extra.load(FILE,DIGEST),ROOMS)


def fixed_exams(*,include_tentative=False):
    yield from prev.fixed_exams(include_tentative=include_tentative)
    yield from finals()


def options():
    """A lecture alone or one explicit discussion of that lecture. No inferred alternatives."""
    rows = list(meetings())
    for lec in rows:
        if lec["component"]!="LEC":
            continue
        key = lec["ccn"]
        children = [r for r in rows if r["parent_ccn"]==key]
        if bool(children) != ("DIS" in rules()[lec["course"]]["components"]):
            raise ValueError("Check discussion roster")
        for dis in children or [None]:
            selected = (lec,dis) if dis else (lec,)
            limits = tuple(r["section_limit"] for r in selected)
            yield dict(course=lec["course"],units=lec["fixed_units"],lecture_ccn=key,
                       discussion_ccn=dis["ccn"] if dis else None,keys=tuple(r["ccn"] for r in selected),
                       section_limits=limits,section_limit_bound=min(limits),
                       lecture_source=lec["class_url"],association_source=lec["panel_url"],
                       weekly_overlap=bool(dis and prev._overlap(lec,dis)),
                       personal_eligibility=None,actual_capacity=None)


def table45_core():
    """Three common courses of alternatives 1 and 3 only, before the fourth course is tested."""
    rows = {r["ccn"]:r for r in meetings()}
    choices = list(options())
    for selection in product(*([p for p in choices if p["course"]==c] for c in CORE)):
        keys = tuple(k for p in selection for k in p["keys"])
        collisions = []
        for a,b in combinations(keys,2):
            if prev._overlap(rows[a],rows[b]):
                dates = sorted(set(rows[a]["candidate_dates"]) & set(rows[b]["candidate_dates"]))
                collisions.append(dict(keys=(a,b),first=dates[0],last=dates[-1],days=len(dates),
                                       start=max(rows[a]["start"],rows[b]["start"]),
                                       end=min(rows[a]["room_end"],rows[b]["room_end"])))
        yield dict(table=45,alternatives=(1,3),courses=CORE,keys=keys,units=sum(p["units"] for p in selection),
                   conflicts=collisions,section_limits={k:rows[k]["section_limit"] for k in keys},
                   fourth_course_by_alternative={1:"ELENG 64",3:"COMPSCI 61C"},source=paths.PROGRAMS,
                   complete_assignment=None,actual_capacity=None)


def project(observed):
    """New literal course coverage, keeping all published sample and earlier match fields."""
    credits = {}
    for r in observed:
        c,u = r["course"],r.get("fixed_units")
        if not r.get("ccn") or u is None:
            continue
        if credits.setdefault(c,u)!=u:
            raise ValueError("Conflicting fixed units")
    for p in paths.bundles():
        named = p["named_courses"]
        matches = {k:credits[k] for k in named if k in credits}
        missing = sorted(set(named)-matches.keys())
        complete = not (missing or p["unresolved_slots"])
        yield dict(p,source=paths.PROGRAMS,course_units=matches,projected_missing=missing,
                   all_named_codes_observed=not missing,fully_named_selection=complete,
                   projected_named_units=sum(matches.values()),
                   projected_units=sum(matches.values()) if complete else None,
                   all_sections_exhaustive=False)


def plans():
    yield from project(enhanced())


def summary():
    rows = list(meetings())
    plans_by_choice = list(plans())
    names = {c for p in plans_by_choice for c in p["named_courses"]}
    missing = sorted({c for p in plans_by_choice for c in p["projected_missing"]})
    return dict(ccns=len(rows),courses=len(rules()),known_nominal=sum(r["nominal_ceiling"] is not None for r in rows),
                lecture_discussion_pairs=sum(r["parent_ccn"] is not None for r in rows),
                scheduled_finals=len(list(finals())),sample_tables=len({p["table"] for p in plans_by_choice}),
                alternatives=len(plans_by_choice),named_codes=len(names),observed_named_codes=len(names)-len(missing),
                missing_codes=missing,table45_core_conflicts=sum(bool(r["conflicts"]) for r in table45_core()),
                complete_by_literal_code=[(p["table"],p["alternative"],p["projected_units"])
                                          for p in plans_by_choice if p["fully_named_selection"]],
                guaranteed_capacity=None)


def progress_rows():
    yield dict(school_id="berkeley.edu",term="2026-fall",scenario_id="joint_engineering_45",
               run_id="berkeley-joint-courses-v1-20261226",evidence_type="real_partial",
               artifact_path="university/policies/BERKELEY_JOINT_COURSES.md",status="reference_only",
               blocker="missing_physics_12_and_no_personal_eligibility_or_facility_permissions",coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(),indent=2))
