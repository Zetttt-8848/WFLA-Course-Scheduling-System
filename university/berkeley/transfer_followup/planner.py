"""Construct hypothetical clock and flow choices. No access or capacity grants are inferred."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date
from functools import lru_cache
from itertools import chain
from time import monotonic

from ...policies import berkeley_booking as booking, teaching_dates
from ..econ_grid import evidence
from ..econ_solver import calendar, clock, minute
from ..linked_followup import screen
from ..linked_followup.source import require, sources
from . import matching
from .evidence import additional
from .panel import A, M, X, CFG, NAMES, Arm


@lru_cache(maxsize=200)
def day_index(d):
    return "MTWRFSU"[date.fromisoformat(d).weekday()]


def burden(events):
    """Report event conflicts even for the failed origin. Never admit an invalid proposal."""
    table = defaultdict(list)
    for d, start, stop, place, course, token in events:
        table[d].append((start, stop, place, course, token))
    peak = adjacent = longest = edges = waits = lunches = changes = unique = finish = 0
    faults = Counter()
    for items in table.values():
        items.sort(key=lambda item: (item[0], item[1], item[-1]))
        peak = max(peak, sum(r[1]-r[0] for r in items))
        unique = max(unique, len({r[3] for r in items}))
        previous, streak = None, 0
        free_lunch = []
        for start, end, room, course, label in items:
            if previous:
                left, right, location, _, last = previous
                delay = start-right
                if delay < 0 or (delay < CFG["gap"] and (not room or not location or room != location)):
                    faults[last+">"+label] += 1
                if delay > 10:
                    streak = 0
                changes += int(room != location)
                waits += int(delay >= 90)
                adjacent += int(delay < 20 and min(right-left, end-start) >= 75)
            streak = streak or start
            longest = max(longest, end-streak)
            edges += end-start-max(0, min(1020, end)-max(start, 540))
            finish = max(finish, end)
            free_lunch.append((start, end))
            previous = start, end, room, course, label
        # Longest free intersection with 11:30-14:00.
        gaps = zip([690] + [b for a, b in free_lunch], [a for a, b in free_lunch] + [840], strict=True)
        lunches += int(all(min(b, 840)-max(a, 690) < 30 for a, b in gaps))
    return (peak, adjacent, longest, edges, waits, lunches, changes, len(table), unique, finish), dict(faults)


def deterioration(before, after):
    return tuple(i for i, (a, b) in enumerate(zip(before, after, strict=True)) if b > a)


@lru_cache(maxsize=40)
def base(pair, clocks):
    rows = dict(screen.before_discussions(pair, "lower_reported"))
    for k, t in clocks:
        days = sources()[0][k]["meetings"][0]["days"]
        rows[k] = screen.moved("lower_reported", k, days, t)
    return {k: tuple((d, m.start, m.end, m.place, sources()[0][k]["course"], k)
                     for d in sorted(m.days)) for k, m in rows.items()}


@lru_cache(maxsize=128)
def event_table(pair, clocks, arm):
    old = base(pair, clocks)
    events = dict(old)
    for key, time in ((A, arm.a), (M, arm.m)):
        require(booking.slot(arm.days, clock(time), clock(time+90), sis=False)["standard"],
                "Invalid room block")
        room = "Evans" if key == A and arm.location == "to_evans_648" else "Wheeler"
        events[key] = tuple((d, time+10, time+90, room, course, k)
                            if day_index(d) in arm.days else (d, a, b, r, course, k)
                            for d, a, b, r, course, k in old[key])
    return events


@lru_cache(maxsize=40)
def shared(pair, clocks):
    other = next(t for t in sources()[2] if t.key == X)
    staff = defaultdict(list)
    for k, items in base(pair, clocks).items():
        if k not in (A, M):
            for tag in sources()[1][k]:
                staff[tag].extend(items)
    for key, room, days, start, stop, tags in screen.outside():
        if tags and key != X:
            course = next(h.course for h in sources()[2] if h.key == key)
            for label in tags:
                staff[label].extend((d, start+10, stop, room.rsplit(" ", 1)[0] if room else None,
                                     course, key) for d in days)
    dates = next(t[2] for t in screen.outside() if t[0] == X)
    return staff, other, dates


@lru_cache(maxsize=128)
def staff_data(pair, clocks, arm):
    staff, other, dates = shared(pair, clocks)
    course = event_table(pair, clocks, arm)
    joined = defaultdict(list, {k: list(v) for k, v in staff.items()})
    for k in (A, M):
        for t in sources()[1][k]:
            joined[t].extend(course[k])
    building = "Wheeler" if arm.location == "to_wheeler_150" else "Evans"
    for t in other.credits:
        joined[t].extend((d, other.start+10, other.end+1, building, other.course, X) for d in dates)
    faults = Counter()
    levels = {}
    for tag, rows in joined.items():
        levels[tag], bad = burden(rows)
        faults.update(bad)
    return levels, dict(faults)


@lru_cache(maxsize=32)
def fixed_rooms(pair, clocks):
    records, _, _, _, _, profile = sources()
    taken = defaultdict(list)
    for k, rows in base(pair, clocks).items():
        room = records[k]["meetings"][0]["room"]
        if k not in (A, M):
            for d, a, b, *_ in rows:
                taken[room, d].append((a-10, b, k))
    for k, room, dates, start, stop, _ in screen.outside():
        if k != X:
            for d in dates:
                taken[room, d].append((start, stop, k))
    for k, days, start, end in additional():
        for d in teaching_dates(profile, days):
            taken["Evans 648", d].append((minute(start), minute(end)+int(minute(end)%30 == 29), k))
    return dict(taken)


def room_faults(pair, clocks, arm):
    hold = fixed_rooms(pair, clocks)
    cases = event_table(pair, clocks, arm)
    _, item, days = shared(pair, clocks)
    reservations = [(A, "Evans 648" if arm.location == "to_evans_648" else "Wheeler 150", cases[A]),
                    (M, "Wheeler 150", cases[M]),
                    (X, "Wheeler 150" if arm.location == "to_wheeler_150" else "Evans 648",
                     [(day, item.start+10, item.end+1) for day in days])]
    active = defaultdict(list)
    bad = Counter()
    for code, room, items in reservations:
        for day, a, b, *_ in items:
            for start, end, k in chain(hold.get((room, day), ()), active[room, day]):
                if a-10 < end and start < b:
                    bad["/".join(sorted((k, code)))] += 1
            active[room, day].append((a-10, b, code))
    return dict(bad)


def initial(origin):
    return Arm("MW", 1020, origin.control)


def inspect(origin, arm):
    prior, blocked = staff_data(origin.pair, origin.clocks, initial(origin))
    require(blocked == {X+">"+A: 13}, "Different baseline conflict")
    after, problems = staff_data(origin.pair, origin.clocks, arm)
    worse = [deterioration(v, after[t]) for t, v in prior.items()]
    return dict(rooms=room_faults(origin.pair, origin.clocks, arm), staff=problems,
                staff_guard=sum(bool(d) and min(d) < origin.ceiling for d in worse),
                staff_adverse=sum(map(bool, worse)))


@lru_cache(maxsize=90_000)
def route(pair, clocks, arm, subjects, path):
    classes = event_table(pair, clocks, arm)
    ids = set(path.split("+")) | {evidence()[1][s]["lecture_ccn"] for s in subjects}
    return burden(chain.from_iterable(classes[k] for k in ids))


def network(origin, arm):
    people = Counter((subjects, path) for (_, subjects, _), path
                     in zip(origin.roster, origin.assignments, strict=True)
                     if path and not set(NAMES).isdisjoint(subjects))
    choices = evidence()[1][NAMES[1]]["discussion_ccns"]
    seats = {k: calendar(origin.policy)[k].capacity for name in NAMES
             for k in evidence()[1][name]["discussion_ccns"]}
    old = initial(origin)
    quotas, previous, edges = [], [], []
    for (group, path), n in sorted(people.items()):
        parts = path.split("+")
        idx = group.index(NAMES[1]) if NAMES[1] in group else group.index(NAMES[0])
        first = parts[idx]
        previous.append(first)
        quotas.append(n)
        before, failed = route(origin.pair, origin.clocks, old, group, path)
        require(not failed, "Invalid origin path")
        menus = {}
        for target in choices if NAMES[1] in group else (first,):
            if not seats[target]:
                continue
            parts[idx] = target
            after, blocked = route(origin.pair, origin.clocks, arm, group, "+".join(parts))
            changes = deterioration(before, after)
            if blocked or any(j < origin.ceiling for j in changes):
                continue
            menus[target] = (len(origin.roster)+1) * int(bool(changes)) + int(target != first)
        edges.append(menus)
    return quotas, seats, edges, previous


def plan(origin, arm):
    start = monotonic()
    state = inspect(origin, arm)
    witness = None
    if not (arm.location or state["rooms"] or state["staff"] or state["staff_guard"]):
        witness = matching.solve(*network(origin, arm))
    return dict(veto=state, flow=witness, elapsed=monotonic()-start)
