"""Keep every sample line and all section references before screening for opposite orders."""
from __future__ import annotations

from collections import Counter, defaultdict
from decimal import Decimal
from itertools import combinations

from ....verify import require
from ...reach15 import fall
from . import evidence

DAYS = dict(zip("MTWRF", ("Mon", "Tue", "Wed", "Thu", "Fri"), strict=True))


def classify(row, course, sections):
    """Do not infer missing suffixes, undergraduate permissions, or component pairings."""
    if not course:
        return "excluded_course_target" if row.get("excluded_printed_number") else "outside_link_scope"
    if course["index_number"] is None:
        return "index_entry_missing"
    if course["printed"].upper() != str(course["index_number"]).upper():
        return "number_difference"
    if not course["title_match"]:
        return "title_needs_review"
    if row["choice"] or row["minimum"] != row["maximum"]:
        return "unresolved_option"
    if row["minimum"] != course["index_units"]:
        return "index_units_differ"
    if not sections:
        return "no_exact_fall_number"
    if int(course["printed"][:3]) >= 500:
        return "graduate_permission_unknown"
    if len(sections) != 1:
        return "several_rows"
    single, = sections
    if Decimal(single["units"]) != row["minimum"]:
        return "display_units_differ"
    if single["schedule"] == "TBA":
        return "no_time"
    return "screen_weekly_order"


def course_lines(plans, lookup):
    result = []
    for degree in plans:
        for row in degree["lines"]:
            c = row["course"]
            code = "ARCH " + c["printed"].upper() if c else None
            sections = lookup.get(code, {}).get("rows", [])
            result.append(dict(**row, degree=degree["degree"], code=code,
                               sections=[s["section"] for s in sections],
                               status=classify(row,c,sections)))
    return result


def weekly(section):
    times = {}
    for meeting in fall.schedule.intervals(section["schedule"]):
        start, end = meeting["start"], meeting["end"]
        require(meeting["days"] and start and end and fall.minutes(start) < fall.minutes(end),
                "missing or reversed meeting")
        for day in meeting["days"]:
            require(day in DAYS and day not in times, "unexpected repeat or weekend")
            times[day] = (start.zfill(5),end.zfill(5))
    require(times, "empty weekly display")
    return times


def shared_days(left, right, lookup):
    observed = []
    slots = {}
    for item in (left, right):
        section, = lookup[item["code"]]["rows"]
        slots[item["code"]] = weekly(section)
    for day, name in DAYS.items():
        if not all(day in schedule for schedule in slots.values()):
            continue
        first, second = sorted(slots, key=lambda code: (slots[code][day], code))
        first_start, first_end = slots[first][day]
        next_start, next_end = slots[second][day]
        gap = fall.minutes(next_start) - fall.minutes(first_end)
        observed.append(dict(day=name, first=first, first_start=first_start, first_end=first_end,
                             second=second, next_start=next_start, next_end=next_end, gap=gap))
    return observed


def scan(lines, lookup):
    """Every pair with exactly one fully specified timing row in the same sample position."""
    groups = defaultdict(list)
    for row in lines:
        if row["status"] == "screen_weekly_order":
            groups[row["degree"],row["year"],row["semester"]].append(row)
    pairs = []
    for (degree,year,semester), group in groups.items():
        for left,right in combinations(sorted(group,key=lambda r:r["code"]),2):
            require(left["code"] != right["code"] and left["sections"] != right["sections"],
                    "overlapping course identity")
            observations = shared_days(left,right,lookup)
            opposite = len({x["first"] for x in observations if x["gap"] >= 0}) == 2
            pairs.append(dict(degree=degree, year=year, semester=semester, codes=[left["code"],right["code"]],
                              meetings=observations, opposite_order=opposite))
    return pairs


def witness(lines, pairs, lookup):
    rows = [p for p in pairs if p["opposite_order"]]
    require(len(rows) == 2 and {p["degree"] for p in rows} == set(evidence.DEGREES) and
            rows[0]["meetings"] == rows[1]["meetings"] and
            all((p["year"],p["semester"],p["codes"]) == (3,1,["ARCH 215","ARCH 313"]) for p in rows),
            "recheck course pairing across samples")
    days = rows[0]["meetings"]
    require([(p["day"],p["first"],p["second"],p["gap"]) for p in days] ==
            [("Tue","ARCH 313","ARCH 215",10),("Thu","ARCH 215","ARCH 313",10)],
            "changed class order or window")
    for code in rows[0]["codes"]:
        single, = lookup[code]["rows"]
        require(single["place_display"] == "sign_in" and single["clearance_icon"] and
                single["component"] == "Lecture" and single["units"] == "3.0",
                "rooms, permissions or sections changed")
    companion = [r for r in lines if r["year"] == 3 and r["semester"] == 1 and r["code"] == "ARCH 314"]
    records = lookup["ARCH 314"]["rows"]
    require(len(companion) == 2 and all(r["status"] == "several_rows" for r in companion)
            and len(records) == 5 and sum(r["component"] == "Discussion" and r["schedule"] == "TBA"
            for r in records) == 4, "unresolved companion components changed")
    return days


def review():
    archive, lookup = fall.archive()
    lines = course_lines(evidence.verify(),lookup)
    pairs = scan(lines,lookup)
    observations = witness(lines,pairs,lookup)
    linked = [r for r in lines if r["course"]]
    ids = [section for row in lines for section in row["sections"]]
    components = lookup["ARCH 314"]["rows"]
    pending = dict(course="ARCH 314", guide=fall.schedule.GUIDE, general_rule={"Lecture":1,"Discussion":1},
                   lecture=[r["section"] for r in components if r["component"] == "Lecture"],
                   pending_discussions=[r["section"] for r in components if r["component"] == "Discussion"],
                   verified_combinations=None, discussion_attendance_time=None, component_completion=None)
    return dict(checked="2026-12-27", school="usc.edu", programs=list(evidence.DEGREES),
                plan_edition="2026-27", source=fall.SOURCE, fall_observed=archive["retrieved"],
                line_count=len(lines), linked_lines=len(linked), distinct_printed_codes=len({r["code"] for r in linked}),
                lines_matching_fall=sum(bool(r["sections"]) for r in linked), distinct_sections=len(set(ids)),
                status_counts=dict(sorted(Counter(r["status"] for r in lines).items())),
                pairs=pairs, common_order_observations=observations, unresolved_components=pending, sample_season=None,
                observed_walk=None, route_clearance=None, co_enrollment=None, seat_availability=None,
                instructor_load=None, whole_student_load=None, absolute_schedule_feasibility=None, pass_95=None), lines
