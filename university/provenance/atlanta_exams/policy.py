"""Small, transparent exam-conflict routing and conditional repair for one portfolio.

The caller supplies authorized alternatives explicitly. The public matrix does
not grant that authorization. No student, faculty or room eligibility is inferred.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, replace
from datetime import date
from itertools import combinations, product
from math import prod
import re

from ..relocations.review import require


def minute(s):
    require(re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", s), "Invalid time")
    return 60 * int(s[:2]) + int(s[-2:])


def interval(slot):
    d, raw = slot.split(" ")
    start, end = raw.split("-")
    day = date.fromisoformat(d)
    a, b = minute(start), minute(end)
    require(a < b and day.isoformat() == d, "Invalid time interval")
    return day, a, b


@dataclass(frozen=True)
class Exam:
    key: str
    course: str
    kind: str
    slot: str

    def __post_init__(self):
        require(self.kind in ("regular", "common", "nonstandard"), "Unknown resolution category")
        require(re.fullmatch(r"[A-Za-z0-9_-]{1,32}", self.key)
                and re.fullmatch(r"[A-Z]{2,8} \d{4}", self.course), "Use non-identifying exam IDs")
        interval(self.slot)


def _owner(a, b):
    if a.kind == b.kind == "common":
        return None, "both_common_departments"
    if "common" in (a.kind, b.kind):
        if "nonstandard" in (a.kind, b.kind):
            return None, "overlapping_priority_rules"
        return (a.key if a.kind == "common" else b.key), "common_department"
    if a.kind != b.kind:
        return (a.key if a.kind == "nonstandard" else b.key), "nonstandard_yields"
    first, second = sorted((a, b), key=lambda e: int(e.course.split()[-1]))
    if first.course.split()[-1] == second.course.split()[-1]:
        return None, "equal_course_numbers"
    kind = "lower_nonstandard" if a.kind == "nonstandard" else "lower_regular_option"
    return first.key, kind


def audit(exams):
    """Check one portfolio. Ownership of a resolution does not imply permission to move it."""
    ordered = sorted(exams, key=lambda e: (e.slot, e.key))
    require(len(ordered) == len({e.key for e in ordered}), "Exam IDs must be distinct")
    clock = {e.key: interval(e.slot) for e in ordered}
    days = Counter(clock[e.key][0] for e in ordered)
    problems, daily, routes, unresolved = [], [], set(), []
    for a, b in combinations(ordered, 2):
        d, start, end = clock[a.key]
        other, begin, finish = clock[b.key]
        if d != other or max(start, begin) >= min(end, finish):
            continue
        owner, reason = _owner(a, b)
        if owner is None:
            unresolved.append(reason)
        else:
            routes.add(owner)
        problems.append(dict(date=str(d), pair=[a.key, b.key], route=reason, owner=owner))
    for day, count in sorted(days.items()):
        if count <= 2:
            continue
        affected = [e.key for e in ordered if clock[e.key][0] == day]
        unambiguous = count == 3 and not any(p["date"] == str(day) for p in problems)
        middle = affected[1] if unambiguous else None
        if middle:
            routes.add(middle)
        else:
            unresolved.append("review_multiple_exams")
        daily.append(dict(date=str(day), count=count, order=affected, middle=middle))
    minutes = Counter()
    for d, start, end in clock.values():
        minutes[d] += end - start
    gaps = [clock[b.key][1] - clock[a.key][2] for a, b in zip(ordered, ordered[1:])
            if clock[a.key][0] == clock[b.key][0]]
    return dict(count=len(ordered), overlaps=problems, over_daily_limit=daily, routed=sorted(routes),
                unresolved=unresolved, max_per_day=max(days.values(), default=0),
                days_with_two_or_more=sum(n >= 2 for n in days.values()),
                scheduled_minutes=sum(minutes.values()), max_minutes_one_day=max(minutes.values(), default=0),
                minimum_same_day_gap=min(gaps, default=None),
                satisfies_time_rules=not problems and not daily)


def _loss(events, choice):
    moved = {e.key: choice[e.key] for e in events if e.slot != choice[e.key]}
    shift = 0
    for e in events:
        day, start, _ = interval(e.slot)
        other, begin, _ = interval(choice[e.key])
        shift += abs(1440 * (other - day).days + begin - start)
    return len(moved), shift, tuple(sorted(moved.items()))


def alternative_plan(exams, allowed, *, blackout=(), search_limit=5000):
    """Evaluate an explicit alternative set without inferring approval or creating resources.

    The lower-course-number option is used for two regular exams only when
    the caller has supplied that alternative. Other remedies need review.
    """
    events = tuple(exams)
    current = audit(events)
    ids = {e.key for e in events}
    require(isinstance(allowed, dict) and set(allowed) <= ids and type(search_limit) is int
            and search_limit > 0, "Invalid alternative list")
    result = dict(before=current, after=None, moves=[], examined=0, official_approval=None,
                  room_available=None, staff_available=None, affected_people=None)
    if current["satisfies_time_rules"]:
        return dict(**result, state="no_time_conflict")
    if current["unresolved"]:
        return dict(**result, state="review_priority")
    forbidden = [interval(s) for s in blackout]
    alternatives = []
    for e in events:
        options = {e.slot}
        old = interval(e.slot)
        if e.key in current["routed"]:
            for slot in allowed.get(e.key, ()):
                day, begin, end = interval(slot)
                require(end - begin == old[2] - old[1], "Do not shorten or extend an exam")
                require(not any(day == other and max(begin, a) < min(end, b) for other, a, b in forbidden),
                        "Proposed examination during a protected period")
                options.add(slot)
        alternatives.append(sorted(options))
    if prod(map(len, alternatives)) > search_limit:
        return dict(**result, state="search_limit")
    best = None
    for placement in product(*alternatives):
        proposal = tuple(replace(e, slot=s) for e, s in zip(events, placement, strict=True))
        result["examined"] += 1
        after = audit(proposal)
        if not after["satisfies_time_rules"]:
            continue
        choice = {e.key: e.slot for e in proposal}
        key = _loss(events, choice)
        if best is None or key < best[0]:
            best = key, after
    if best is None:
        return dict(**result, state="no_resolution_in_supplied_alternatives")
    key, result["after"] = best
    selected = dict(key[2])
    result["moves"] = [dict(key=e.key, prior=e.slot, candidate=selected[e.key])
                       for e in events if e.key in selected]
    return dict(**result, state="conditional_plan", total_absolute_shift_minutes=key[1])
