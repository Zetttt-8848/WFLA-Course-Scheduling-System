"""Fall 2026 Berkeley Economics. Department-level observations, independent of models."""
from __future__ import annotations

from collections import Counter,defaultdict
from itertools import combinations
import json
from pathlib import Path

from . import berkeley, berkeley_space, berkeley_econ_source as src, load_profiles, teaching_dates

CHECKED = "2026-12-26"
INDEX = Path(__file__).with_name("berkeley-econ-index.json")
ENROLL = src.BASE+"/courses/course-enrollment-policies"
LIMIT = src.BASE+"/resources/teaching/enrollment-management"
GIANNINI = "https://are.berkeley.edu/are-room-reservations/421-giannini"
# Catalog course-number key, not evidence of standing. The level here is supplied
# explicitly in each row. Apply Phase I only to identified upper-division courses.
EXCEPTIONS = {"100A","100B","101A","101B","140","141"}
UAB = {"111","117","121","209","213","217","229","233","309","329"}


def _load():
    data = json.loads(src.FILE.read_text("utf8"))
    src.verify(data["offerings"],data["pages"])
    return data


def indexed():
    """Class Search public index snapshots; age as reported, precise date unavailable."""
    data = json.loads(INDEX.read_text("utf8"))
    rows = {r["ccn"]:r for r in _load()["offerings"]}
    seen = set()
    for item in data["records"]:
        ccn = item["ccn"]
        if ccn in seen or not item["ccn_url"].startswith("https://classes.berkeley.edu/"):
            raise ValueError("Check index source or duplicate CCN")
        seen.add(ccn)
        r = rows[ccn]
        if any(item[k] != r[k] for k in ("course","section","component","days","start","end","room","units")):
            raise ValueError("Review indexed time, component, units or room")
        yield dict(item,source=item["ccn_url"],term="2026-fall",first="2026-08-26",last="2026-12-11",
                   status="historical_search_index",checked=data["checked"],seat_available=None,
                   current_enrollment=None, current_limit=None, shared_capacity=None)


def rooms():
    """Names are exact. Never transfer capacities between buildings with similar names."""
    inventory = defaultdict(list)
    older = {r["room"]:r for r in berkeley_space.rooms()}
    for row in berkeley.inventory():
        if row["room"]:
            inventory[row["room"]].append(row)
    labels = {r["room"] for r in _load()["offerings"] if r["room"] and r["room"]!="Internet/Online"}
    for name in sorted(labels):
        room = older.get(name)
        maximum,kind,source = None,"unmatched",None
        issues = []
        if room:
            maximum,kind = room["nominal_ceiling"],"berkeley_space"
            issues.extend(room["issues"])
            source = room
        elif len(inventory[name])==1:
            source = inventory[name][0]
            kind = "odac"
            if source["standard_above_maximum"]:
                issues.append("odac_standard_exceeds_maximum")
            else:
                maximum = source["maximum"]
        elif name.startswith("Undergrad Academic Bldg ") and name.split()[-1] in UAB:
            kind,maximum = "rtl",32
            source = dict(url="https://classrooms.berkeley.edu/uab-"+name.split()[-1],
                          last_refreshed="2026-06",seats=32)
        elif name=="Giannini 241":
            kind,maximum = "department",41
            source = dict(url=GIANNINI,seats=41)
        elif inventory[name]:
            issues.append("ambiguous_odac")
        yield dict(room=name,basis=kind,evidence=source,checked=CHECKED,nominal_ceiling=maximum,
                   issues=issues,authorized_limit=None,available=None)


def phase(course,level):
    if level!="Undergraduate":
        return None
    token = course.split()[1]
    if token in EXCEPTIONS:
        return "exempt_from_upper_division_major_filter"
    number = int("".join(c for c in token if c.isdigit()))
    return "declared_major_rule_review_exceptions" if 100<=number<200 else None


def sections():
    data = _load()
    history = {r["ccn"]:r for r in indexed()}
    spaces = {r["room"]:r for r in rooms()}
    calendar = load_profiles()["berkeley.edu"]
    for r in data["offerings"]:
        source = data["pages"][r["page"]-1]
        room = spaces.get(r["room"],{})
        ref = history.get(r["ccn"])
        limit = ref["indexed_capacity"] if ref else None
        maximum = room.get("nominal_ceiling")
        if not r["days"]:
            state = "unscheduled_or_unknown"
        elif not r["room"]:
            state = "time_only"
        else:
            state = "online_time" if r["room"]=="Internet/Online" else "physical_time"
        yield dict(r,school_id="berkeley.edu",term="2026-fall",state=state,source=source["url"],
                   retrieved=source["retrieved"],detail=src.detail(r),indexed=ref,
                   physical_room=r["room"] if state=="physical_time" else None,
                   nominal_ceiling=maximum, historical_limit=limit,
                   historical_limit_above_room=(limit>maximum if None not in (limit,maximum) else None),
                   first=ref["first"] if ref else None,last=ref["last"] if ref else None,
                   regular_dates=teaching_dates(calendar,r["days"]) if ref else None,
                   phase_one=phase(r["course"],r["level"]), registration_source=ENROLL,
                   section_max=None,availability=None,teacher_id=None,registration_package=None)


def options():
    """One candidate per displayed DIS. No-DIS courses are explicitly partial."""
    groups = defaultdict(list)
    for r in sections():
        if r["level"]=="Undergraduate":
            groups[r["course"]].append(r)
    for course,group in groups.items():
        lectures = [r for r in group if r["component"]=="LEC"]
        discussions = [r for r in group if r["component"]=="DIS"]
        if not lectures and not discussions:
            continue
        if len(lectures)!=1:
            raise ValueError("Review lecture linkage")
        anchor, = lectures
        for d in discussions or [None]:
            items = [anchor,d] if d else [anchor]
            if any(not r["days"] for r in items):
                raise ValueError("Review missing candidate clock")
            if d and d["units"]!=anchor["units"]:
                raise ValueError("Review course credits")
            overlap = d is not None and _intersect(anchor,d)
            caps = [r["historical_limit"] for r in items]
            yield dict(course=course,lecture_ccn=anchor["ccn"],discussion_ccn=d["ccn"] if d else None,
                       ids=tuple(r["ccn"] for r in items), units_once=anchor["units"],phase_one=anchor["phase_one"],
                       basis="same_course_single_lecture" if d else "no_discussion_shown",
                       role_rule=ENROLL, weekly_overlap=bool(overlap), official_link=None,
                       historical_pair_bound=min(caps) if d and None not in caps else None,
                       seat_available=None,actual_capacity=None)


def _intersect(a,b):
    return (set(a["days"]).intersection(b["days"]) and max(a["start"],b["start"])<min(a["end"],b["end"]))


def concurrent():
    grouped = defaultdict(list)
    for r in sections():
        if r["physical_room"]:
            grouped[r["physical_room"]].append(r)
    for room,rows in grouped.items():
        for a,b in combinations(rows,2):
            if _intersect(a,b):
                yield dict(ccns=(a["ccn"],b["ccn"]),room=room,
                           days="".join(day for day in a["days"] if day in b["days"]),
                           start=max(a["start"],b["start"]),end=min(a["end"],b["end"]),
                           shared_occupancy=None,confirmed_conflict=None)


def summary():
    rows = list(sections())
    cases = list(indexed())
    combos = list(options())
    spaces = list(rooms())
    ug = [r for r in rows if r["level"]=="Undergraduate"]
    pair = [r for r in combos if r["discussion_ccn"]]
    return dict(school_id="berkeley.edu",term="2026-fall",checked=CHECKED,
                pages=[p["rows"] for p in _load()["pages"]],distinct_ccns=len(rows),
                distinct_course_codes=len({r["course"] for r in rows}),
                state=dict(Counter(r["state"] for r in rows)),
                undergraduate_ccns=len(ug), undergraduate_course_codes=len({r["course"] for r in ug}),
                undergraduate_components=dict(Counter(r["component"] for r in ug)),
                nominal_rooms=sum(r["nominal_ceiling"] is not None for r in spaces), rooms=len(spaces),
                ccns_with_nominal_room=sum(r["nominal_ceiling"] is not None for r in rows),
                ug_ccns_with_nominal_room=sum(r["nominal_ceiling"] is not None for r in ug),
                simultaneous_room_pairs=len(list(concurrent())),indexed_ccns=len(cases),
                indexed_ug_components=dict(Counter(r["component"] for r in ug if r["indexed"])),
                historical_limit_above_room=[r["ccn"] for r in rows if r["historical_limit_above_room"]],
                courses_with_discussion=len({r["course"] for r in pair}),lecture_discussion_pairs=len(pair),
                weekly_disjoint_pairs=sum(not r["weekly_overlap"] for r in pair),
                candidates_with_two_historical_limits=sum(r["historical_pair_bound"] is not None for r in pair),
                lectures_without_discussion_records=len(combos)-len(pair),confirmed_registration=None,
                policies=[ENROLL,LIMIT])


def progress_rows():
    yield dict(school_id="berkeley.edu",term="2026-fall",scenario_id="economics_course_offerings",
               run_id="berkeley-econ-v1-20261226",evidence_type="real_partial",status="reference_only",
               artifact_path="university/policies/BERKELEY_ECON.md",
               blocker="partial_historical_limits_and_unverified_booking_pairs", coverage=summary())


if __name__=="__main__":
    print(json.dumps(summary(),indent=2))
