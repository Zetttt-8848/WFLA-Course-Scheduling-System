"""Fall 2026 Berkeley Math 53 / 54 registration panels and published finals.

The class page supplies the association. A parent and one of its corresponding
discussion sections each consume a place. A single course earns four units.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re

from . import berkeley, berkeley_booking as booking, berkeley_gateway as gateway
from . import berkeley_math as math, berkeley_windows as windows

CHECKED = "2026-12-26"
FILE = Path(__file__).with_name("berkeley-discussions.json")
DIGEST = "d8c01afc62ec924df3e28958e104da4c592268025f4187bf31775f9026bea25a"
SIS = "https://sis.berkeley.edu/sites/default/files/113_understanding_class_types_and_associated_class_numbers_ja.pdf"
BIRGE = "https://odac.berkeley.edu/navigating-berkeley/classrooms/birge-50"
COURSES = ("MATH 53","MATH 54")


def _load():
    text = FILE.read_text(encoding="utf8")
    if sha256(text.encode()).hexdigest() != DIGEST:
        raise ValueError("Review registration snapshot and its provenance")
    return json.loads(text)


def _clock(n):
    if type(n) is not int or not 0 <= n < 1440:
        raise ValueError("Expected a scheduled minute")
    return f"{n//60:02d}:{n%60:02d}"


def _exam(label):
    result = re.fullmatch(r"([A-Z]{3}), DECEMBER (\d\d)TH (\d\d):(\d\d) ([ap]m) - "
                          r"(\d\d):(\d\d) ([ap]m) (.+)",label)
    if not result:
        raise ValueError("Final day or clock needs manual review")
    weekday,day,h1,m1,a1,h2,m2,a2,places = result.groups()
    when = date(2026,12,int(day))
    if "MON TUE WED THU FRI SAT SUN".split()[when.weekday()] != weekday:
        raise ValueError("Inconsistent final day")
    rooms = re.findall(r"[A-Z][a-z]+ \d+",places)
    if not rooms or " ".join(rooms) != places or len(set(rooms)) != len(rooms):
        raise ValueError("Unexpected room label")
    def minutes(h,m,a):
        if not 1 <= int(h) <= 12 or not 0 <= int(m) < 60:
            raise ValueError("Invalid final clock")
        return (int(h)%12 + (12 if a == "pm" else 0))*60 + int(m)
    start, stop = minutes(h1,m1,a1), minutes(h2,m2,a2)
    if start >= stop:
        raise ValueError("Reversed exam")
    return dict(date=when.isoformat(),start=_clock(start),end=_clock(stop),
                duration_minutes=stop-start,rooms=rooms)


def _period(row):
    (meeting,) = row["meetings"]
    return dict(days=meeting["days"],start=_clock(meeting["start"]),
                end=_clock(meeting["end"]),room=meeting["room"],
                first=meeting["first"],last=meeting["last"])


def _panels(data):
    linked = set()
    for panel in data["parents"]:
        parent = panel["main"]
        key = parent["class_number"]
        if (key in linked or parent["course"] not in COURSES or parent["kind"] != "LEC"
                or not panel["children"] or parent["units"] != 4):
            raise ValueError("Review lecture structure")
        linked.add(key)
        for child in panel["children"]:
            if (child["class_number"] in linked or child["course"] != parent["course"]
                    or child["kind"] != "DIS"):
                raise ValueError("Duplicate or inconsistent association")
            linked.add(child["class_number"])
        for r in (parent,*panel["children"]):
            if r["term"] != "Fall 2026" or r["mode"] != "In-Person Instruction":
                raise ValueError("Review term or delivery mode")
            if any(type(r[k]) is not int or r[k] < 0 for k in ("limit","waitlist_limit")):
                raise ValueError("Review reported caps")
        yield panel


def _spaces():
    rows = {r["room"]:(r["maximum"],r["url"]) for r in berkeley.inventory()
            if r["room"] and r["maximum"] and not r["standard_above_maximum"]}
    rows["Birge 50"] = (159,BIRGE)
    rows["Morgan 109"] = (40,"https://classrooms.berkeley.edu/classroom-database/morgan-0109")
    rows["Evans 740"] = (40,"https://math.berkeley.edu/resources/rooms")
    return rows


def meetings():
    """One dated lecture or one child panel interval per CCN. No assumed child dates."""
    data = _load()
    index = {r["ccn"]:r for r in data["historical_index"]}
    catalog = {r["ccn"]:r for r in math.sections() if r["course"] in COURSES}
    spaces = _spaces()
    for panel in _panels(data):
        parent = panel["main"]
        lecture = parent["class_number"]
        old = catalog.pop(lecture)
        original = _period(parent)
        if (old["link"] != parent["url"] or old["course"] != parent["course"]
                or old["section"] != parent["section"] or not old["needs_matching_discussion"]
                or any(old[k] != original[k] for k in ("days","start","end","room"))):
            raise ValueError("Lecture differs from Math schedule")
        for r in (parent,*panel["children"]):
            main = r is parent
            ccn = r["class_number"]
            period = _period(r)
            earlier = index.pop(ccn,None)
            if earlier:
                if (r["url"] != earlier["source"] or any(r[k] != earlier[k] for k in ("course","section"))
                        or any(period[k] != earlier[k] for k in ("days","start","end","room"))):
                    raise ValueError("Indexed discussion differs from the panel")
            room = period["room"]
            seats,room_source = spaces[room]
            slot = booking.slot(period["days"],period["start"],period["end"])
            yield dict(school_id="berkeley.edu",term="2026-fall",checked=CHECKED,
                       key=ccn,ccn=ccn,course=r["course"],section=r["section"],component=r["kind"],
                       parent_ccn=None if main else lecture,lecture_ccn=lecture,
                       occurrence=1,**period,physical_room=room,raw_room=room,
                       nominal_ceiling=seats,combined_nominal_seats=seats,room_source=room_source,
                       approved_room_capacity=None,official_availability=None,actual_seats=None,
                       room_end=slot["room_end"],usual_instruction_start=slot["usual_instruction_start"],
                       section_limit=r["limit"],waitlist_limit=r["waitlist_limit"],
                       limit_over_nominal=max(0,r["limit"]-seats),units_at_course_level=4,fixed_units=4,
                       registration_checked=CHECKED,registration_mode=r["mode"],
                       panel_url=parent["associated_url"],lecture_url=parent["url"],class_url=r["url"],
                       source=parent["url"] if main else parent["associated_url"],
                       retrieved=panel["retrieved" if main else "panel_retrieved"],
                       historical_limit=old["historical_limit"] if main else earlier["limit"] if earlier else None,
                       historical_index=old["indexed"] if main else earlier,
                       registration_rule=math.ENROLL,in_person_attendance_required=None,
                       requires_registration=True,actual_enrollment=None,student_eligibility=None,
                       admission_authorized=None)
    if index or catalog:
        raise ValueError("Unmatched historical discussion or Math lecture")


def enhanced():
    """Add only new child CCNs, keep prior fields and preserve each prior source."""
    additions = {r["ccn"]:r for r in meetings()}
    parents = {}
    for row in gateway.enhanced():
        ccn = row["ccn"]
        if ccn not in additions:
            yield row
            continue
        current = additions.pop(ccn)
        if (current["component"] != "LEC" or any(current[k] != row[k] for k in
                ("course","days","start","end","physical_room","section","fixed_units",
                 "component","historical_limit","combined_nominal_seats"))):
            raise ValueError("Duplicate CCN or inconsistent evidence")
        parents[ccn] = row
        yield {**row,**current,"prior_source":row["source"],"registration_source":current["source"]}
    for current in additions.values():
        parent = parents[current["parent_ccn"]]
        early = current["historical_index"]
        yield dict(current,pool="math",level=parent["level"],staff_keys=[],
                   credit_status="unobserved",verified_staff_availability=None,
                   credit_sources=parent["credit_sources"],units_status="fixed_course_units",
                   units_display=early["units"] if early else None,units_source=parent["registration_source"]
                   or current["lecture_url"],registration_source=current["source"],
                   registration_end=current["end"],historical_parent_ccn=None,
                   historical_dates=[[early["first"],early["last"]]] if early else [],
                   catalog_assessment=parent["catalog_assessment"],department_final=None,
                   space_supplement=None,inconsistent_nominal_seats=False)


def options(course=None):
    """Exactly one Math lecture and one discussion from its own public panel."""
    if course is not None and course not in COURSES:
        raise ValueError("Expected MATH 53 or MATH 54")
    rows = {r["ccn"]:r for r in meetings()}
    for c in rows.values():
        if c["parent_ccn"] is None or course is not None and c["course"] != course:
            continue
        p = rows[c["parent_ccn"]]
        yield dict(course=p["course"],lecture_ccn=p["ccn"],discussion_ccn=c["ccn"],
                   keys=(p["ccn"],c["ccn"]),units=4,source=c["panel_url"],
                   lecture_limit=p["section_limit"],discussion_limit=c["section_limit"],
                   lecture_nominal=p["nominal_ceiling"],discussion_nominal=c["nominal_ceiling"],
                   rule=math.ENROLL,link_basis="official_associated_sections",actual_eligibility=None)


def finals():
    """Final exam rooms come from the final tab, not from the weekly class."""
    rooms = _spaces()
    original = {r["ccn"]:r for r in windows.fixed_exams()
                if r["course"] == "MATH 54" and r["role"] == "final"}
    for panel in _panels(_load()):
        p = panel["main"]
        ccn = p["class_number"]
        exam = _exam(panel["final"])
        old = original.pop(ccn,None)
        if old and any(old[k] != exam[k] for k in ("date","start","end")):
            raise ValueError("Conflicting published final")
        yield dict(**exam,course=p["course"],ccn=ccn,role="final",
                   room=exam["rooms"][0] if len(exam["rooms"]) == 1 else None,
                   room_sources={name:rooms[name][1] for name in exam["rooms"]},
                   room_nominal={name:rooms[name][0] for name in exam["rooms"]},
                   room_split=None,exam_seating_capacity=None,source=p["url"],
                   corroboration=old["source"] if old else None,
                   clock_basis="published",additional_slot=True,checked=CHECKED)
    if original:
        raise ValueError("Missing 54 final")


def fixed_exams():
    """Only the two Mathematics courses. Do not add the old Math 54 finals twice."""
    yield from finals()
    for event in windows.fixed_exams():
        if event["course"] == "MATH 54" and event["role"] != "final":
            yield event


def balances():
    """Check denominators, never assume all seats can be used or all students attend."""
    groups = defaultdict(list)
    for row in meetings():
        groups[row["lecture_ccn"]].append(row)
    for key,(parent,*children) in groups.items():
        total = sum(c["section_limit"] for c in children)
        cap = parent["section_limit"]
        all_present = sum(min(c["section_limit"],c["nominal_ceiling"]) for c in children)
        yield dict(lecture_ccn=key,course=parent["course"],discussions=len(children),
                   lecture_limit=cap,child_limit_sum=total,child_minus_parent=total-cap,
                   registration_bound=min(cap,total),lecture_nominal=parent["nominal_ceiling"],
                   if_all_in_person_bound=min(cap,parent["nominal_ceiling"],all_present),
                   guaranteed_capacity=None,actual_enrollment=None)


def summary():
    rows = list(meetings())
    child = [r for r in rows if r["component"] == "DIS"]
    return dict(checked=CHECKED,ccns=len(rows),lectures=len(rows)-len(child),
                panel_discussions=len(child),distinct_rooms=len({r["room"] for r in rows}),
                direct_date_rows=sum(r["first"] is not None for r in rows),
                panel_child_with_old_index=sum(bool(r["historical_index"]) for r in child),
                changed_limits=sum(r["historical_limit"] not in (None,r["section_limit"]) for r in rows),
                over_nominal={r["ccn"]:r["limit_over_nominal"] for r in rows if r["limit_over_nominal"]},
                finals=len(list(finals())),balances=list(balances()),allocation=None)


def progress_rows():
    yield dict(school_id="berkeley.edu",term="2026-fall",scenario_id="math53_54_associations",
               run_id="berkeley-discussions-v1-20261226",evidence_type="real_partial",
               artifact_path="university/policies/BERKELEY_DISCUSSIONS.md",
               status="reference_only",blocker="seat_authorization_and_attendance_unknown",
               coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(),indent=2))
