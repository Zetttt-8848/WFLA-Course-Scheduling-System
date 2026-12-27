"""Dated, enrollment-preserving comfort bounds and a small-component retimer.

Applicability is checked against the actual options. The proof works only
when each legal clock of an assigned section has invariant teaching dates
and duration, a stable student-visible location and a fixed teaching team.
A physical failure to realize a relaxed optimum is not an optimality proof.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import product
from math import prod
from time import monotonic

from ..campus.audit import _available, _calendar, _expand
from ..campus.protocol import SPEC, digest
from .oracle import require

VERSION = "coordination-welfare-1"
WEIGHTS = {"equal": (1, 1), "student": (2, 1), "instructor": (1, 2)}
VARIANTS = ("reference", "coverage", "protected", *WEIGHTS, "cycle")
C = SPEC["comfort"]


@dataclass(frozen=True)
class Clock:
    option: str
    room: str
    site: str
    dates: tuple
    start: int
    end: int
    effort: int


def _time(deadline):
    if monotonic() > deadline:
        raise TimeoutError("Registered comfort search limit")


def clocks(d, plan):
    """Retain every legal clock in an optimistic physical relaxation.

    Unavailable rooms and instructors are logically impossible. Ignore
    other resource coupling here. The raw campus audit of a matching
    assignment is still necessary for any exact bound.
    """
    cal = _calendar(d["calendar"])
    rooms = {r["id"]: r for r in d["rooms"]}
    instructors = {t["id"]: t for t in d["teachers"]}
    dates = {k: tuple(sorted(_expand(x, cal))) for k, x in d["patterns"].items()}
    sections = {s["id"]: s for s in d["sections"]}
    choices = {k: {x["id"]: x for x in row["options"]} for k, row in sections.items()}
    present = {s: choices[s][k] for s, k in plan["open"].items()}
    inventory = {o["room"] for o in present.values()}
    alternative, baseline, positions = {}, {}, {}
    for sid, old in present.items():
        source = rooms[old["room"]]
        appointments = []
        same_clock = defaultdict(list)
        for item in choices[sid].values():
            rid = item["room"]
            if (rid not in inventory or sorted(item["teachers"]) != sorted(old["teachers"]) or
                    item["capacity"] != old["capacity"]):
                continue
            schedule = dates[item["pattern"]]
            if not schedule or not _available(rooms[rid], schedule, cal) or any(
                    not _available(instructors[t], schedule, cal) for t in item["teachers"]):
                continue
            room = rooms[rid]
            require((room["building"], room["campus"]) == (source["building"], source["campus"]),
                    "A location-changing clock needs a different proof")
            days = tuple(day for day, _, _ in schedule)
            times = {(a, b) for _, a, b in schedule}
            require(len(set(days)) == len(days) and len(times) == 1, "Variable intraday clock")
            (a, b), = times
            value = Clock(item["id"], rid, room["building"], days, a, b, sections[sid]["intensity"])
            if item["id"] == old["id"]:
                baseline[sid] = value
            appointments.append(value)
            same_clock[days, a, b].append(value)
        require(sid in baseline, "Invalid starting appointment")
        x = baseline[sid]
        require(all(t.dates == x.dates and t.end - t.start == x.end - x.start for t in appointments),
                "Daily minutes or meeting dates might change")
        alternative[sid] = tuple(min(group, key=lambda t: (t.option != x.option, t.option))
                                 for group in same_clock.values())
        positions[sid] = tuple(appointments)
    return baseline, alternative, positions


def _roles(plan, review):
    people = {"student": Counter(), "instructor": Counter()}
    for uid in plan["assignments"]:
        row = review["outcomes"][uid]
        require(row["complete"] and row["sections"], "Cannot optimize by removing a student")
        people["student"][tuple(sorted(row["sections"]))] += 1
    for roster in review["taught"].values():
        if roster:
            people["instructor"][tuple(sorted(roster))] += 1
    return people


def _days(sections, clock):
    days = defaultdict(list)
    for sid in sections:
        for when in clock[sid].dates:
            days[when].append(sid)
    return Counter(tuple(sorted(items)) for items in days.values())


def _burden(ids, clock, travel):
    """One teaching day. Values are adjacent high pairs, early classes and long gaps."""
    last = None
    adjacent = early = long = 0
    for x in sorted((clock[key] for key in ids), key=lambda item: item.start):
        early += int(x.start < C["early"])
        if last:
            walk = 0 if last.site == x.site else travel.get(last.site, {}).get(x.site)
            if walk is None or x.start < last.end + walk:
                return None
            rest = x.start - last.end - walk
            adjacent += int(rest <= C["adjacent_gap_minutes"] and
                            min(last.effort, x.effort) >= C["intensity_threshold"])
            long += int(rest > C["long_gap"])
        last = x
    return adjacent, early, long


def _annual(days, clock, travel):
    totals = [0, 0, 0]
    for classes, count in days.items():
        costs = _burden(classes, clock, travel)
        if costs is None:
            return None
        for j, cost in enumerate(costs):
            totals[j] += count * cost
    return tuple(totals)


def _adjacency(people, initial, menus, travel, deadline):
    """Lower-bound every original person's adjacencies under just two of the guards.

    A Cartesian superset of full schedules is searched independently per
    person. Demand can never be removed. If even this relaxation cannot
    reduce any count, the stricter individual protections cannot either.
    """
    result, factors = {}, Counter()
    for role, packages in people.items():
        certified = prior_count = lower = tested = 0
        profiles = []
        for ids, multiplicity in packages.items():
            _time(deadline)
            days = _days(ids, initial)
            for bundle, freq in days.items():
                factors[role, bundle] += freq * multiplicity
            base = _annual(days, initial, travel)
            require(base is not None, "Invalid original day")
            require(prod(len(menus[s]) for s in ids) <= 50000, "Large local projection")
            least = base[0]
            for values in product(*(menus[s] for s in ids)):
                tested += 1
                candidate = dict(zip(ids, values, strict=True))
                score = _annual(days, candidate, travel)
                if score is not None and score[1] <= base[1] and score[2] <= base[2]:
                    least = min(least, score[0])
            peak = max(sum(initial[s].effort * (initial[s].end - initial[s].start) for s in day)
                       for day in days)
            certified += multiplicity * int(least == base[0])
            lower += least * multiplicity
            prior_count += base[0] * multiplicity
            profiles.append([list(ids), multiplicity, peak, base[0], least])
        result[role] = dict(active=sum(packages.values()), bundles=len(packages),
                            exact_adjacent_floor_people=certified, tested_local_combinations=tested,
                            adjacent_original=prior_count, adjacent_floor=lower,
                            peak_invariant=True, profiles=digest(profiles))
    return result, factors


def _components(vertices, edges):
    adjacent = {x: set() for x in vertices}
    for row in edges:
        for x in row:
            adjacent[x].update(row)
    used = set()
    for x in sorted(vertices):
        if x in used:
            continue
        found, todo = set(), {x}
        while todo:
            y = todo.pop()
            if y not in found:
                found.add(y)
                todo.update(adjacent[y] - found)
        used.update(found)
        yield tuple(sorted(found))


def _partitions(menus, factors):
    blocks = list(_components(menus, (ids for _, ids in factors)))
    locations = {sid: group for group in blocks for sid in group}
    terms = defaultdict(list)
    for (role, ids), freq in factors.items():
        terms[locations[ids[0]]].append((role, ids, freq))
    return blocks, terms


def _retime(initial, menus, populations, factors, travel, weights, deadline):
    """Exhaust all connected simultaneous student/faculty day choices.

    The physical room coupling can only raise this lower bound. A selected
    solution still needs to attain it in the complete campus audit.
    """
    student_n = populations["student"]["active"]
    instructor_n = populations["instructor"]["active"]
    blocks, terms = _partitions(menus, factors)
    chosen = {}
    bound = tested = 0
    for group in blocks:
        _time(deadline)
        require(prod(len(menus[s]) for s in group) <= 50000, "Large connected clock problem")
        best = winner = None
        for values in product(*(menus[s] for s in group)):
            tested += 1
            as_map = dict(zip(group, values, strict=True))
            costs = Counter()
            for role, ids, frequency in terms[group]:
                burden = _burden(ids, as_map, travel)
                if burden is None:
                    break
                costs[role] += frequency * (5 * burden[0] + 3 * burden[1] + 4 * burden[2])
            else:
                value = (weights[0] * costs["student"] * instructor_n +
                         weights[1] * costs["instructor"] * student_n)
                keys = tuple(x.option for x in values)
                changes = sum(x.option != initial[s].option for s, x in as_map.items())
                score = (value, costs["instructor"], changes, keys)
                if best is None or score < best:
                    best, winner = score, keys
        require(best is not None, "No eligible clock witnesses")
        bound += best[0]
        chosen.update(zip(group, winner, strict=True))
    return chosen, dict(weights=list(weights), connected_components=len(blocks),
                        largest_component=max(map(len, blocks)), tested=tested,
                        lower_numerator=bound, denominator=student_n * instructor_n)


def _exchange(initial, positions, deadline):
    """Find simultaneous permutations in the four-hall groups at the core time."""
    core = {sid: x for sid, x in initial.items() if x.option == "C-0-0"}
    require(len(core) * 8 == len(initial), "Wrong exchange cohort")
    owner = {x.room: s for s, x in core.items()}
    require(len(owner) == len(core), "Duplicate original room occupation")
    menus = {}
    for sid, old in core.items():
        menus[sid] = [x for x in positions[sid] if x.room in owner and
                      (x.dates, x.start, x.end) == (old.dates, old.start, old.end)]
    groups = _components(core, ((s, owner[x.room]) for s, items in menus.items() for x in items))
    answer = {s: x.option for s, x in initial.items()}
    cycles = tested = prevented = 0
    for group in groups:
        _time(deadline)
        require(len(group) == 4, "Unexpected exchange component")
        best = None
        for choices in product(*(menus[s] for s in group)):
            tested += 1
            if len({x.room for x in choices}) != len(group):
                continue
            if any(x.room == core[s].room for s, x in zip(group, choices, strict=True)):
                continue
            successors = {s: owner[x.room] for s, x in zip(group, choices, strict=True)}
            here, seen = group[0], set()
            while here not in seen:
                seen.add(here)
                here = successors[here]
            if len(seen) != 4:
                continue
            order = tuple(x.option for x in choices)
            if best is None or order < best:
                best = order
        require(best is not None, "No four-room cycle")
        for sid, option in zip(group, best, strict=True):
            x = next(x for x in menus[sid] if x.option == option)
            original = core[owner[x.room]]
            require(x.dates and set(x.dates) & set(original.dates) and
                    original.start < x.end and x.start < original.end,
                    "A unilateral move may not be blocked")
            prevented += 1
            answer[sid] = option
        cycles += 1
    return answer, dict(cycles=cycles, candidate_tuples=tested, individually_blocked=prevented)


def solve(d, plan, review, *, seconds=120):
    """Return appointment dictionaries and conditional lower bounds for all variants."""
    require(review["valid"] and review["K"] == review["N"], "Complete original roster required")
    start = monotonic()
    initial, menus, positions = clocks(d, plan)
    people = _roles(plan, review)
    floor, factors = _adjacency(people, initial, menus, d["travel"], start + seconds)
    require(all(r["exact_adjacent_floor_people"] == r["active"] for r in floor.values()),
            "No proof of individual saturation. Retain as unproved.")
    elapsed = monotonic() - start
    _time(start + seconds)
    positions_by_variant = {"protected": plan["open"].copy()}
    bounds = {"protected": dict(role=floor)}
    timings = {"protected": elapsed}
    for label, weights in WEIGHTS.items():
        now = monotonic()
        positions_by_variant[label], bounds[label] = _retime(
            initial, menus, floor, factors, d["travel"], weights, now + seconds - elapsed)
        timings[label] = elapsed + monotonic() - now
    now = monotonic()
    positions_by_variant["cycle"], bounds["cycle"] = _exchange(initial, positions, now + seconds - elapsed)
    timings["cycle"] = elapsed + monotonic() - now
    return positions_by_variant, bounds, timings
