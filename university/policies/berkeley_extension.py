"""Combine additional UC Berkeley Fall 2026 Physics and DATA registration facts.

Only the frozen public projections are read. Preserve all absence and linkage
flags, and do not export enrollment counts or map a 999 marker to a lab time.
"""
from __future__ import annotations

from collections import Counter,defaultdict
from datetime import timedelta
from itertools import combinations
import json

from ..census.faculty_detail.extension import berkeley_data as data, berkeley_physics as physics
from . import berkeley, berkeley_catalog as catalog, berkeley_exams as exams, berkeley_staff as staff

TERM = "Fall 2026"


PHYSICS_POLICY = "https://physics.berkeley.edu/academics/enrollment"
CATALOG = {
    "PHYSICS 7A":("1184911",4),
    "PHYSICS 7B":("1184921",4),
    "PHYSICS 8A":("1184951/overview-aoYks",4),
    "PHYSICS 8B":("1184971/overview-aoYks",4),
    "DATA C8":("1245674/overview-aoYks",4),
    "DATA C88C":("1253642/overview-aoYks",3),
}


def _url(course):
    return "https://undergraduate.catalog.berkeley.edu/courses/"+CATALOG[course][0]


def course_rules():
    rules = {
        "PHYSICS 7A":dict(prior=[["MATH 51"],["MATH 52"]],concurrent_allowed="MATH 52",
                           high_school_physics=True,discussion_hours=1),
        "PHYSICS 7B":dict(prior=[["PHYSICS 7A"],["MATH 51"],["MATH 52"],["MATH 53"]],
                           concurrent_allowed="MATH 53",discussion_hours=2),
        "PHYSICS 8A":dict(prior=[["MATH 51","MATH 10A","MATH 16A"]],equivalent_or_permission=True,discussion_hours=2),
        "PHYSICS 8B":dict(prior=[["PHYSICS 8A"]],equivalent_allowed=True,discussion_hours=2),
        "DATA C8":dict(connector_course_encouraged=True,no_credit_after=["COMPSCI 8","DATA 8"]),
        "DATA C88C":dict(no_credit_after=["COMPSCI 61A"]),
    }
    for code,record in rules.items():
        if code.startswith("PHYSICS"):
            record.update(source_policy=PHYSICS_POLICY,conflict_allowed=False,
                          required_components=["LEC","LAB","DIS"],generic_first_component="LEC",
                          registration_note_entry="LAB",verify_workflow=True,
                          prerequisite_enforcement="strict",equivalence_review=True)
        yield dict(record,course=code,units=CATALOG[code][1],source=_url(code),checked=catalog.CHECKED)


def concurrent_math(*,include_extrapolated=False):
    """Test the explicitly permitted concurrent calculus lecture against all three physics parts.

    Math discussion registration and exam coverage remain unknown. No inference of eligibility.
    """
    rules = {rule["course"]:rule["concurrent_allowed"] for rule in course_rules() if "concurrent_allowed" in rule}
    rows = list(staff.meetings())
    additions = {item["ccn"]:item for item in new_meetings()}
    for option in physics_options(include_extrapolated=include_extrapolated):
        if option["course"] not in rules:
            continue
        for m in rows:
            if m["course"]!=rules[option["course"]] or m["component"]!="LEC":
                continue
            cuts = []
            for key in option["keys"]:
                item = additions[key]
                days = "".join(d for d in m["days"] if d in item["days"])
                minutes = exams._intersection(item,m)
                if minutes and days:
                    cuts.append(dict(physics_key=key,component=item["component"],days=days,minutes=minutes))
            yield dict(physics_course=option["course"],keys=option["keys"],basis=option["basis"],
                       math_course=m["course"],math_key=m["key"],lecture_cuts=cuts,
                       math_discussion_verified=None,eligibility=None)


def _hhmm(minutes):
    if type(minutes) is not int or not 0<=minutes<1440:
        raise ValueError("Check local campus minute")
    return f"{minutes//60:02}:{minutes%60:02}"


def _dates(module):
    raw = module.read(module.FILE)
    return {x["url"]:x["accessed_utc"] for x in raw["sources"].values()}


def _data():
    for row in data.registration_options():
        if row["lecture"]["term"]==TERM:
            if not row["group"].startswith("fall-") or row["shared_registration"]["term"]!=TERM:
                raise ValueError("Check registration term")
            yield row


def data_routes():
    """One option per registration lecture. Lab allocation remains entirely unknown."""
    for option in _data():
        parent = option["lecture"]
        flag = option["shared_registration"]
        if flag["section"]!="999L" or any(t["start"] is not None for t in flag["meetings"]):
            raise ValueError("Review the shared registration marker")
        yield dict(course=parent["course"],lecture=parent["class_number"],section=parent["section"],
                   source=parent["url"],mode=parent["mode"],marker=flag["class_number"],
                   marker_source=flag["url"],units_once=parent["units"],
                   lecture_limit=parent["limit"],shared_marker_limit=flag["limit"],rules=option["rules"],
                   actual_lab=None,complete_time_coverage=False,confirmed_seats=None)


def excluded():
    """Two distinct DATA markers plus two zero-limit STAT aliases do not add supply."""
    seen = set()
    for r in data_routes():
        if r["marker"] in seen:
            continue
        seen.add(r["marker"])
        yield dict(course=r["course"],ccn=r["marker"],reason="untimed_shared_marker",
                   limit=r["shared_marker_limit"],source=r["marker_source"])
    facts = data.read(data.FILE)["facts"]
    for r in [facts["fall-stat-c8"]["class"],*facts["fall-stat-c8 panel"]]:
        if r["term"]!=TERM or r["course"]!="STAT C8" or r["limit"]!=0 or r["meetings"]:
            raise ValueError("Review STAT C8 alias")
        yield dict(course=r["course"],ccn=r["class_number"],reason="zero_limit_alias",
                   limit=r["limit"],source=r["url"])


def new_meetings():
    additions = {t["room"]:t["nominal_ceiling"] for t in staff.rooms()}
    inventory = defaultdict(list)
    for t in berkeley.inventory():
        if t["room"]:
            inventory[t["room"]].append(t)
    for room,refs in inventory.items():
        if len(refs)==1 and not refs[0]["standard_above_maximum"]:
            additions.setdefault(room,refs[0]["maximum"])
    for pool,module,items in (
        ("physics",physics,physics.class_rows()),("data",data,(row["lecture"] for row in _data())),
    ):
        dates = _dates(module)
        for row in items:
            ccn = row["class_number"]
            if row["term"]!=TERM or row["section"].startswith("999") or not row["meetings"]:
                raise ValueError("Wrong scope")
            for index,t in enumerate(row["meetings"],1):
                if not t["days"] or t["start"]>=t["end"] or not t["first"]<=t["last"]:
                    raise ValueError("Unusable meeting")
                room = t["room"]
                if row["mode"]=="Online":
                    if room!="Internet/Online":
                        raise ValueError("Check online location")
                    room = None
                elif row["mode"]!="In-Person Instruction":
                    raise ValueError("New modality")
                yield dict(key=ccn,occurrence=index,ccn=ccn,course=row["course"],section=row["section"],
                           component=row["kind"],days=t["days"],start=_hhmm(t["start"]),end=_hhmm(t["end"]),
                           nominal_ceiling=additions.get(room),source=row["url"],school_id="berkeley.edu",
                           term="2026-fall",pool=pool,staff_keys=[],credit_status="not_compared",
                           physical_room=room,raw_room=t["room"],registration_end=_hhmm(t["end"]),
                           units_display=row["units"],units_source=row["url"],registration_source=row["url"],
                           historical_limit=row["limit"],historical_dates=[[t["first"],t["last"]]],
                           historical_parent_ccn=row.get("lecture_number",ccn),official_availability=None,
                           approved_room_capacity=None,verified_staff_availability=None,
                           level="Undergraduate",fixed_units=CATALOG[row["course"]][1],units_status="fixed_course_units",
                           department_final=None,catalog_assessment="written_exam",credit_sources=[_url(row["course"])],
                           registration_checked=dates[row["url"]],registration_mode=row["mode"])


def meetings():
    """P63 schema. All original rows retain their old keys and public attributes."""
    seen = set()
    for row in catalog.meetings():
        seen.add(row["key"])
        yield dict(row,registration_checked=None,registration_mode=None)
    for row in new_meetings():
        if row["key"] in seen:
            raise ValueError("Duplicate CCN across sources or within additional single-meeting cases")
        seen.add(row["key"])
        yield row


def physics_options(*,include_extrapolated=False):
    """Default to the explicit 104A–104B–001 trio in each course, no other matching inferred."""
    index = {t["ccn"]:t for t in new_meetings() if t["pool"]=="physics"}
    for obj in physics.conditional_bundles():
        if obj["mapping_basis"] not in ("explicit_example","same_digits_extrapolation"):
            raise ValueError("Review new linkage basis")
        if not include_extrapolated and obj["mapping_basis"]!="explicit_example":
            continue
        keys = tuple(obj[k] for k in ("lecture","lab","discussion"))
        items = [index[k] for k in keys]
        if any(r["course"]!=obj["course"] or r["historical_parent_ccn"]!=keys[0] for r in items):
            raise ValueError("Invalid lecture association")
        if [r["component"] for r in items]!=["LEC","LAB","DIS"]:
            raise ValueError("Check physics component ordering")
        if obj["mapping_basis"]=="explicit_example" and [r["section"] for r in items]!=["001","104A","104B"]:
            raise ValueError("The note names only one example")
        if any(r["units_display"]!=obj["units_once"] for r in items):
            raise ValueError("Review different credit displays")
        yield dict(course=obj["course"],keys=list(keys),source=obj["source"],entry=obj["entry"],
                   basis=obj["mapping_basis"],missing_rooms=[item["key"] for item in items if not item["physical_room"]],
                   units_once=obj["units_once"],section_limits=[t["historical_limit"] for t in items],
                   weekly_overlap=any(set(a["days"]) & set(b["days"]) and exams._intersection(a,b)
                                      for a,b in combinations(items,2)),registration_authorized=None,
                   confirmed_capacity=None)


def _physics_exams():
    raw = physics.read(physics.FILE)
    for key in physics.URLS:
        item = raw["facts"][key]
        row,conditions = item["class"],item["rules"]
        if row["term"]!=TERM:
            raise ValueError("Wrong semester")
        for n,(day,a,b) in enumerate(conditions["midterm_windows"],1):
            yield dict(keys=[row["class_number"]],courses=[row["course"]],course=row["course"],
                       event_id="physics-"+key+"-"+str(n),role="midterm_"+str(n),date=day,
                       start=_hhmm(a),end=_hhmm(b),room=None,source=row["url"],alternative=None,
                       source_kind="registration_note",tentative=conditions["tentative_midterms"],
                       derived_day=False)


def _data_exams():
    rows = defaultdict(list)
    for r in data_routes():
        rows[r["course"]].append(r)
    for label,options in sorted(rows.items()):
        rules = options[0]["rules"]
        if any(r["rules"]["final_exam"]!=rules["final_exam"] for r in options):
            raise ValueError("The two modes have different exams")
        primary,alt = rules["final_exam"]
        if primary[0]!=alt[0]:
            raise ValueError("Check alternate date")
        offset = {"finals_week_T":1,"finals_week_W":2}[primary[0]]
        day = (exams.FIRST_FINAL+timedelta(days=offset)).isoformat()
        first,last = _hhmm(primary[1]),_hhmm(primary[2])
        if not exams._period(day,first,last):
            raise ValueError("Unrecognized finals grid")
        yield dict(keys=sorted(r["lecture"] for r in options),courses=[label],course=label,
                   event_id=label+"-final",role="final",date=day,start=first,end=last,
                   source=options[0]["source"],other_sources=[r["source"] for r in options[1:]],
                   grid_source=exams.GRID,room=None,source_kind="finals_weekday_and_grid",
                   derived_day=True,tentative=None,
                   alternative=dict(date=day,start=_hhmm(alt[1]),end=_hhmm(alt[2]),
                                    condition=rules["alternate_final_restricted_to"],authorized=None))


def fixed_exams(*,include_tentative=False,include_derived=False):
    """Keep explicitly tentative PHYSICS dates and DATA grid projections opt-in."""
    for row in exams.fixed_exams():
        yield dict(row,source_kind="previous_exam_layer",derived_day=False,tentative=None)
    for row in _physics_exams():
        if not row["tentative"] or include_tentative:
            yield row
    if include_derived:
        yield from _data_exams()


def exam_cuts(*,include_tentative=False,include_derived=False):
    """Count new cross-course primary overlaps only; earlier P65 pairs are not repeated."""
    events = fixed_exams(include_tentative=include_tentative,include_derived=include_derived)
    for a,b in combinations(events,2):
        if a["source_kind"]==b["source_kind"]=="previous_exam_layer":
            continue
        if set(a["courses"]) & set(b["courses"]) or a["date"]!=b["date"]:
            continue
        cut = exams._intersection(a,b)
        if cut:
            yield dict(date=a["date"],left=a["event_id"],right=b["event_id"],
                       left_keys=a["keys"],right_keys=b["keys"],minutes=cut,
                       tentative_involved=bool(a["tentative"] or b["tentative"]),
                       derived_involved=a["derived_day"] or b["derived_day"],actual_overlap=None)


def summary():
    items = list(meetings())
    rooms = list(staff.rooms(items))
    options = list(physics_options(include_extrapolated=True))
    expanded = list(fixed_exams(include_tentative=True,include_derived=True))
    return dict(timed_ccns=len({x["ccn"] for x in items if x["ccn"]}),
                meetings=len(items),by_pool=dict(Counter(r["pool"] for r in items)),
                rooms=len(rooms),with_nominal_ceiling=sum(r["nominal_ceiling"] is not None for r in rooms),
                cross_pool_rooms=sum(s["across_pools"] for s in rooms),
                overlap_pairs=len(list(staff.overlaps(items))),
                cross_pool_turnovers=sum(s["cross_pool"] for s in staff.turnovers(items)),
                missing_physics_rooms=sum(x["pool"]=="physics" and not x["physical_room"] for x in items),
                physics_linkage=dict(Counter(r["basis"] for r in options)),
                physics_weekly_overlaps=sum(r["weekly_overlap"] for r in options),
                excluded=dict(Counter(t["reason"] for t in excluded())),
                data_routes=len(list(data_routes())),events_including_optional=len(expanded),
                tentative=sum(r["tentative"] is True for r in expanded),
                derived=sum(r["derived_day"] for r in expanded),
                additional_default_pairs=len(list(exam_cuts())),
                additional_pairs_with_options=len(list(exam_cuts(include_tentative=True,include_derived=True))))


def progress_rows():
    yield dict(school_id="berkeley.edu",term="2026-fall",scenario_id="berkeley_separate_registrations",
               run_id="berkeley-extension-v1-20261226",evidence_type="real_partial",status="reference_only",
               artifact_path="university/policies/BERKELEY_EXTENSION.md",
               blocker="shared_markers_and_unconfirmed_physics_links",coverage=summary())


if __name__=="__main__":
    print(json.dumps(summary(),indent=2))
