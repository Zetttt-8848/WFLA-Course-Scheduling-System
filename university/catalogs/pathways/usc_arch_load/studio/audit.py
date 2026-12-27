"""Read the two weekly time strings directly and enumerate order-preserving shift differences."""
from __future__ import annotations

from collections import Counter, defaultdict
from itertools import combinations, product
import re

from ....model import read_json
from ....verify import require
from ...reach15 import fall, ordinal
from . import evidence

WEEK = re.compile(r"(Tue|Thu), (\d{1,2}):(\d{2})(?: ([ap]m))?-(\d{1,2}):(\d{2}) ([ap]m)")


def _read(text):
    parts = list(WEEK.finditer(text))
    require(len(parts) == 2 and " ".join(p[0] for p in parts) == text, "unexpected weekly pattern")
    def clock(hour, minute, marker):
        require(1 <= int(hour) <= 12 and 0 <= int(minute) < 60, "bad 12-hour value")
        return 60 * (int(hour)%12 + 12*(marker == "pm")) + int(minute)
    slots = {}
    for p in parts:
        day, h1, m1, a1, h2, m2, a2 = p.groups()
        left, right = clock(h1,m1,a1 or a2), clock(h2,m2,a2)
        require(day not in slots and 0 <= left < right < 1440, "duplicate or invalid meeting")
        slots[day] = (left,right)
    return slots


def reconstruct(lookup):
    def render(value):
        h, m = divmod(value, 60)
        return f"{h:02d}:{m:02d}"
    ids = {"ARCH 215":"11215", "ARCH 313":"11224"}
    meetings = {}
    for code, key in ids.items():
        section, = lookup[code]
        require(section["section"] == key and section["units"] == "3.0" and
                section["component"] == "Lecture" and section["clearance_icon"] is True, "section identity")
        meetings[code] = _read(section["schedule"])
    days = []
    for day in ("Tue","Thu"):
        a,b = sorted(meetings, key=lambda course: meetings[course][day][0])
        start1,end1 = meetings[a][day]
        start2,end2 = meetings[b][day]
        require(end1 <= start2 and end1-start1 == end2-start2 == 80, "order or duration changed")
        days.append(dict(day=day, first=a, first_start=render(start1), first_end=render(end1), second=b,
                         next_start=render(start2), next_end=render(end2), gap=start2-end1))
    require(days[0]["first"] == days[1]["second"] and days[1]["first"] == days[0]["second"],
            "not an opposite order")
    return days


def enumerate_case(gaps, row):
    a,b = gaps
    first = row["tue_minutes"] + row["tue_overrun"]
    second = row["thu_minutes"] + row["thu_overrun"]
    # A shift outside this inclusive range would reverse or overlap one day even for zero travel.
    shifts = list(range(-a,b+1))
    possible = [k for k in shifts if a+k >= first and b-k >= second]
    require(row["current_windows_sufficient"] is (0 in possible) and
            row["rigid_order_impossible"] is (not possible) and
            row["minimum_relative_shift_bound"] == min(map(abs,possible), default=None),
            "unexpected projection under fixed weekly order")
    lo,hi = row["necessary_delta_min"],row["necessary_delta_max"]
    require((lo,hi) == (first-a,b-second) and possible == list(range(lo,hi+1)) and
            row["combined_deficit"] == max(0,first+second-a-b),
            "shift interval differs from enumeration")
    require([row["tue_margin"],row["thu_margin"]] == [a-first,b-second], "incorrect signed margins")
    require(all(row[name] is None for name in ("confirmed_transfer","approved_move","recovery","pass_95")),
            "an unverified move or outcome was recorded")


def verify(summary, lines, cases):
    known = read_json(ordinal.LOADS)
    facts = read_json(evidence.INPUT)
    archive = read_json(fall.ARCH)
    lookup = {p["course"]:p["rows"] for p in archive["records"]}
    labels = {"BArch", "BSAS"}
    require(len(lines) == summary["line_count"] == 74 and {r["degree"] for r in lines} == labels,
            "missing course lines")
    expected = [(item["degree"],r) for item in facts for r in item["lines"]]
    by_status = Counter()
    timed = defaultdict(list)
    for (degree,record), selected in zip(expected,lines,strict=True):
        require(selected["degree"] == degree and all(selected[k] == v for k,v in record.items()),
                "source misalignment")
        original = record["course"]
        code = "ARCH " + original["printed"].upper() if original else None
        sections = [r["section"] for r in lookup.get(code,[])]
        require(selected["code"] == code and selected["sections"] == sections,
                "incorrect course or omitted section")
        # Rebuild the timing screen without using its reason labels.
        candidate = False
        if (original and original["title_match"] and original["index_number"] and not record["choice"] and
                original["printed"].upper() == str(original["index_number"]).upper() and len(sections) == 1 and
                int(original["printed"][:3]) < 500):
            single, = lookup[code]
            candidate = (record["minimum"] == record["maximum"] == original["index_units"] == float(single["units"])
                         and single["schedule"] != "TBA")
        require(candidate == (selected["status"] == "screen_weekly_order"), "pair screen changed")
        if candidate:
            timed[degree,record["year"],record["semester"]].append(code)
        by_status[selected["status"]] += 1
    require(by_status == summary["status_counts"], "screen counts")
    required_pairs = [(key,duo) for key,group in timed.items() for duo in combinations(sorted(group),2)]
    actual_pairs = [((p["degree"],p["year"],p["semester"]),tuple(p["codes"])) for p in summary["pairs"]]
    require(Counter(required_pairs) == Counter(actual_pairs), "course pair selection changed")
    for plan in known:
        if plan["degree"] not in labels:
            continue
        for term in plan["terms"]:
            items = [r for r in lines if (r["degree"],r["year"],r["semester"]) ==
                     (plan["degree"],term["year"],term["semester"])]
            for k,field in enumerate(("minimum","maximum")):
                require(sum(m[field] for m in items) == sum(g[k]*g[2] for g in term["unit_groups"]),
                        "semester units altered")
            if (term["year"], term["semester"]) == (3,1):
                for n in ("215","313","314"):
                    source, = [m for m in items if m["code"] == "ARCH "+n]
                    require(source["course"]["title_match"] and source["course"]["index_number"] == n and
                            source["minimum"] == source["maximum"] == source["course"]["index_units"] == 3,
                            "original course correspondence missing")
    require(sum(r["component"] == "Discussion" and r["schedule"] == "TBA" for r in lookup["ARCH 314"]) == 4,
            "discussion count changed")
    pending = summary["unresolved_components"]
    require(pending["general_rule"] == {"Lecture":1, "Discussion":1} and pending["lecture"] == ["11225"] and
            set(pending["pending_discussions"]) == {"11221","11222","11228","11231"} and
            all(pending[k] is None for k in ("verified_combinations","discussion_attendance_time",
            "component_completion")), "incomplete or assumed registration bundle")
    observed = reconstruct(lookup)
    require(observed == summary["common_order_observations"], "independent timing contradiction")
    reverse = [p for p in summary["pairs"] if p["opposite_order"]]
    require(len(reverse) == 2 and {p["degree"] for p in reverse} == labels and
            all(p["meetings"] == observed for p in reverse), "misattributed reversal")
    require(all(summary[k] is None for k in ("sample_season","observed_walk","route_clearance","co_enrollment",
            "seat_availability","instructor_load","whole_student_load","absolute_schedule_feasibility","pass_95")),
            "unverified outcome")
    gaps = [d["gap"] for d in observed]
    required = {(a,b,c,d) for a,b in product(range(0,21,5), repeat=2)
                for c,d in product((0,1,5), repeat=2) if (c == d or min(c,d) == 0)}
    actual = {(r["tue_minutes"],r["thu_minutes"],r["tue_overrun"],r["thu_overrun"]) for r in cases}
    require(required == actual and len(cases) == len(required) == 175, "scenario selection changed")
    for item in cases:
        enumerate_case(gaps,item)
