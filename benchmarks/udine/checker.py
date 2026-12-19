"""Stand-alone ITC 2007 track 3 checker. No dependency on the repair engine."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations
from typing import NamedTuple


class Course(NamedTuple):
    teacher: str
    lectures: int
    min_days: int
    size: int


class Lecture(NamedTuple):
    day: int
    period: int
    course: str
    room: str


@dataclass
class Instance:
    name: str
    days: int
    periods: int
    courses: dict[str, Course]
    rooms: dict[str, int]
    curricula: dict[str, frozenset[str]]
    banned: frozenset[tuple[str, int, int]]


def parse(text, *, extended=False):
    """Read the common UD2 fields of the two pinned file versions."""
    rows = iter(line.split() for line in text.splitlines() if line.strip())

    def take(label=None, count=None):
        row = next(rows, [])
        if not row or (label and row[0] != label) or (count and len(row) != count):
            raise ValueError(f"Bad or missing field {label or ''} {row}")
        return row

    def number(label):
        v = int(take(label + ":", 2)[1])
        if v < 0:
            raise ValueError(f"Negative {label}")
        return v

    name = take("Name:", 2)[1]
    n, m, days, periods, q = map(
        number, ["Courses", "Rooms", "Days", "Periods_per_day", "Curricula"]
    )
    if extended:
        take("Min_Max_Daily_Lectures:", 3)
        b = number("UnavailabilityConstraints")
        other = number("RoomConstraints")
    else:
        b = number("Constraints")

    take("COURSES:", 1)
    courses = {}
    for _ in range(n):
        key, teacher, lectures, min_days, size, *_ = take(count=6 if extended else 5)
        courses[key] = Course(teacher, int(lectures), int(min_days), int(size))
    take("ROOMS:", 1)
    rooms = {}
    for _ in range(m):
        rid, capacity, *_ = take(count=3 if extended else 2)
        rooms[rid] = int(capacity)
    take("CURRICULA:", 1)
    curricula = {}
    for _ in range(q):
        gid, count, *members = take()
        if (
            int(count) != len(members)
            or len(set(members)) != len(members)
            or set(members) - courses.keys()
        ):
            raise ValueError("Invalid curriculum membership")
        curricula[gid] = frozenset(members)
    take("UNAVAILABILITY_CONSTRAINTS:", 1)
    banned = set()
    for _ in range(b):
        key, d, p = take(count=3)
        if key not in courses or not (0 <= int(d) < days and 0 <= int(p) < periods):
            raise ValueError("Invalid course-period ban")
        banned.add((key, int(d), int(p)))
    if extended:
        take("ROOM_CONSTRAINTS:", 1)
        for _ in range(other):
            take(count=2)
    take("END.", 1)
    if (
        next(rows, None) is not None
        or (len(courses), len(rooms), len(curricula), len(banned)) != (n, m, q, b)
        or min(days, periods, n, m) < 1
    ):
        raise ValueError("Duplicate IDs or inconsistent header")
    return Instance(name, days, periods, courses, rooms, curricula, frozenset(banned))


def berlin_plan(text):
    """The specific TU Berlin comp solutions omit the benchmark room prefix r."""
    rows = []
    for line in text.splitlines():
        if line.strip():
            c, r, d, p = line.split()
            rows.append(Lecture(int(d), int(p), c, "r" + r))
    return sorted(rows)


def evaluate(instance, plan):
    """Check lecture counts, time, availability and every unordered overlap pair.

    Score components are meaningful for feasible plans. Room capacity is a
    soft term here, and checked separately for the stricter repair experiment.
    """
    counts = Counter()
    days = defaultdict(set)
    by_slot = defaultdict(list)
    room_sets = defaultdict(set)
    room_count = Counter()
    memberships = defaultdict(set)
    occupied = defaultdict(set)
    for group, members in instance.curricula.items():
        for key in members:
            memberships[key].add(group)
    issues = []
    overflow = 0
    overflow_events = 0
    for d, p, key, r in plan:
        if key not in instance.courses or r not in instance.rooms:
            raise ValueError("Unknown course or room in solution")
        if not (0 <= d < instance.days and 0 <= p < instance.periods):
            raise ValueError("Unknown period in solution")
        if (key, d, p) in instance.banned:
            issues.append(f"Availability {key} {d} {p}")
        counts[key] += 1
        by_slot[d, p].append(key)
        room_count[r, d, p] += 1
        days[key].add(d)
        room_sets[key].add(r)
        shortage = max(0, instance.courses[key].size - instance.rooms[r])
        overflow += shortage
        overflow_events += int(shortage > 0)
        for group in memberships[key]:
            occupied[group, d].add(p)
    short_days = 0
    variation = 0
    for key, c in instance.courses.items():
        if counts[key] != c.lectures:
            issues.append(f"Lecture count {key}")
        short_days += max(0, c.min_days - len(days[key]))
        variation += max(0, len(room_sets[key]) - 1)
    for (d, p), keys in by_slot.items():
        for a, b in combinations(keys, 2):
            if (
                a == b
                or instance.courses[a].teacher == instance.courses[b].teacher
                or memberships[a] & memberships[b]
            ):
                issues.append(f"Conflict {a} {b} {d} {p}")
    for (r, d, p), count in room_count.items():
        issues.extend([f"Room occupancy {r} {d} {p}"] * (count - 1))
    isolated = sum(
        p - 1 not in slots and p + 1 not in slots for slots in occupied.values() for p in slots
    )
    terms = dict(
        capacity=overflow, days=5 * short_days, compactness=2 * isolated, stability=variation
    )
    return dict(
        issues=issues,
        capacity_shortfall_events=overflow_events,
        terms=terms,
        score=sum(terms.values()),
    )
