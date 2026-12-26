"""Exact joins to Berkeley Fall 2026 departmental and course-catalog facts.

No eligibility, lecture/discussion package, or exam time is inferred from units,
a catalog's nominal hours, or a course-level assessment label.
"""
from __future__ import annotations

from collections import Counter,defaultdict
from pathlib import Path
import json
import re

from . import berkeley_staff as staff, berkeley_joint as joint

FILE = Path(__file__).with_name("berkeley-catalog.json")
CHECKED = "2026-12-26"
CLOCK_COMPONENTS = {"lecture":"LEC","discussion":"DIS","laboratory":"LAB",
                    "directed group study":"GRP","seminar":"SEM"}


def _interval(pair):
    a,b = pair
    if not all(x is None or type(x) in (int,float) and 0<=x<100 for x in pair):
        raise ValueError("Invalid credit or hours value")
    if a is not None and b is not None and a>b:
        raise ValueError("Inverted interval")


def sources():
    """Each source is a separate observation, including disagreements."""
    data = json.loads(FILE.read_text("utf8"))
    if data["checked"]!=CHECKED or data["school_id"]!="berkeley.edu":
        raise ValueError("Wrong collection")
    seen = set()
    for row in data["records"]:
        code = row["course"]
        key = (row["source"],code)
        if key in seen or not re.fullmatch(r"(COMPSCI|EECS|ELENG|MATH|STAT|ECON) [A-Z0-9]+",code):
            raise ValueError("Repeated or unexpected course code")
        seen.add(key)
        if row["source"]=="department":
            url = "https://www2.eecs.berkeley.edu/Courses/"+joint._page(code)+"/"
            if row["url"]!=url or row["fall_schedule_attested"] is not True:
                raise ValueError("Check EECS Fall listing")
        elif row["source"]=="catalog":
            if row["level"] not in ("Undergraduate","Graduate"):
                raise ValueError("Missing catalog level")
            if not re.fullmatch(r"https://undergraduate\.catalog\.berkeley\.edu/courses/[0-9]+(?:/overview-aoYks|/)?",row["url"]):
                raise ValueError("Check catalog link")
            if row["term"] not in ("Fall and Spring","Fall",None):
                raise ValueError("Review catalog term")
            if not row["term"] and row["hours"]:
                raise ValueError("Do not carry other terms into Fall")
        else:
            raise ValueError("Unknown source")
        _interval(row["units"])
        for interval in row["hours"].values():
            _interval(interval)
        yield dict(row,checked=CHECKED)


def _units(references,meetings):
    """Units of one registration in this course, never multiplied by components."""
    known = [r["units"] for r in references if None not in r["units"]]
    observed = sorted({r["units_display"] for r in meetings if r["units_display"] is not None})
    bounds = sorted({tuple(x) for x in known})
    if not bounds:
        # A single observed section may not establish fixed units for the whole course.
        return None,"section_display_only" if observed else "missing",observed
    if len(bounds)>1:
        return None,"different_source_ranges",observed
    lo,hi = bounds[0]
    if any(not lo<=n<=hi for n in observed):
        return None,"display_outside_catalog_range",observed
    if lo!=hi:
        return None,"range",observed
    return lo,"fixed_course_units",observed


def _evidence(rows):
    groups = defaultdict(list)
    for row in sources():
        groups[row["course"]].append(row)
    rosters = defaultdict(list)
    for row in rows:
        rosters[row["course"]].append(row)
    for course in sorted(set(groups)|set(rosters)):
        refs,items = groups.get(course,[]),rosters.get(course,[])
        units,status,observed = _units(refs,items)
        catalog = next((r for r in refs if r["source"]=="catalog"),{})
        department = next((r for r in refs if r["source"]=="department"),{})
        disjoint = sorted(k for k in set(catalog.get("hours",{})) & set(department.get("hours",{}))
                          if catalog["hours"][k]!=department["hours"][k])
        formats = catalog.get("formats",[])
        extra = set(catalog.get("hours",{}))-set(formats)
        components = sorted({item["component"] for item in items})
        expected = set(formats)|set(department.get("hours",{}))
        unseen = sorted(k for k in expected if k in CLOCK_COMPONENTS and CLOCK_COMPONENTS[k] not in components)
        yield dict(course=course,references=refs,level=catalog.get("level"),
                   fixed_units=units,units_status=status,displayed_units=observed,
                   catalog_assessment=catalog.get("assessment"),
                   department_final=department.get("assessment"),exam_slot=None,
                   timed_keys=sorted({item["key"] for item in items}),
                   components_seen=components,unseen_formats=unseen,extra_hours_fields=sorted(extra),
                   differing_hours=disjoint,eligibility_confirmed=None,required_package=None)


def courses():
    """Full union of cataloged courses and observed teaching records."""
    yield from _evidence(staff.meetings())


def meetings():
    """Keep the P62 meeting keys, including STAT rows without a control number."""
    items = list(staff.meetings())
    lookup = {item["course"]:item for item in _evidence(items)}
    for item in items:
        info = lookup[item["course"]]
        yield dict(item,**{k:info[k] for k in
                   ("level","fixed_units","units_status","department_final","catalog_assessment")},
                   credit_sources=[r["url"] for r in info["references"]])


def lecture_spans():
    """Compare recurring main lecture lengths separately to *each* catalog estimate.

    Keep raw clock labels, e.g. 09:00 to 09:59 is 59. The tolerance column
    assesses sensitivity to the last minute, never modifies the timetable.
    """
    rows = list(staff.meetings())
    lectures = defaultdict(list)
    for row in rows:
        if row["component"]=="LEC":
            lectures[row["key"]].append(row)
    info = {c["course"]:c for c in _evidence(rows)}
    for key,items in sorted(lectures.items()):
        minutes = sum((staff._minutes(r["end"])-staff._minutes(r["start"]))*len(r["days"]) for r in items)
        n = sum(len(item["days"]) for item in items)
        main = items[0]
        for ref in info[main["course"]]["references"]:
            bounds = ref["hours"].get("lecture")
            if not bounds or None in bounds:
                continue
            lo,hi = [60*v for v in bounds]
            yield dict(key=key,ccn=main["ccn"],course=main["course"],source=ref["url"],
                       source_type=ref["source"],printed_clock_minutes=minutes,weekly_slots=n,
                       catalog_range_minutes=[lo,hi],within_range=lo<=minutes<=hi,
                       within_one_minute_per_slot=lo-n<=minutes<=hi+n,
                       actual_instruction_minutes=None)


def summary():
    refs = list(sources())
    codes = list(courses())
    rows = list(meetings())
    spans = list(lecture_spans())
    return dict(sources=dict(Counter(r["source"] for r in refs)),
                source_courses=len({r["course"] for r in refs}),
                timed_courses=sum(bool(r["timed_keys"]) for r in codes),
                timed_courses_matched=sum(bool(r["timed_keys"] and r["references"]) for r in codes),
                credit_by_course=dict(Counter(r["units_status"] for r in codes)),
                fixed_units_ccns=len({r["ccn"] for r in rows if r["ccn"] and r["fixed_units"] is not None}),
                catalog_level_ccns=len({r["ccn"] for r in rows if r["ccn"] and r["level"]}),
                department_final=dict(Counter(r["assessment"] for r in refs if r["source"]=="department")),
                extra_hours_fields=sum(bool(r["extra_hours_fields"]) for r in codes),
                differing_hours=sum(bool(r["differing_hours"]) for r in codes),
                missing_component_signals=sum(bool(r["unseen_formats"] and r["timed_keys"]) for r in codes),
                lecture_checks=len(spans),
                review_after_one_minute_tolerance=sum(not r["within_one_minute_per_slot"] for r in spans))


def progress_rows():
    yield dict(school_id="berkeley.edu",term="2026-fall",scenario_id="berkeley_credits",
               run_id="berkeley-catalog-v1-20261226",evidence_type="real_partial",status="reference_only",
               artifact_path="university/policies/BERKELEY_CATALOG.md",
               blocker="nominal_hours_and_assessments_do_not_prove_required_attendance",coverage=summary())


if __name__=="__main__":
    print(json.dumps(summary(),indent=2))
