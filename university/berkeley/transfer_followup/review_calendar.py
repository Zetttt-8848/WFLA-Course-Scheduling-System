"""Rebuild dates, all identified staff commitments and room collisions from raw fields."""
from __future__ import annotations

from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations

from ...campus.protocol import digest
from ..econ_check import stats
from ..linked_followup import calendar_check as cc
from ..linked_followup.source import VARIABLE, exams, require, sources
from .evidence import additional
from .panel import A, M, X, MEASURES, Arm


def reference(origin):
    return Arm("MW", 1020, origin.control)


def measurements(items, enforce=True):
    """Measure an invalid reference only for burden, preserving its independent conflict record."""
    result = stats(items, 15 if enforce else 0)
    if result is not None:
        result["latest_finish"] = max(entry[2] for entry in items)
    return result


def guards(mode):
    require(mode in ("fixed", "personal", "edge_guard"), "Unknown mode")
    return cc.protected("edge_guard" if mode == "fixed" else mode)


@lru_cache(maxsize=40)
def original(pair, clocks):
    return cc.rebuild(pair, dict(clocks))


@lru_cache(maxsize=128)
def timetable(pair, clocks, arm):
    require(arm.days in ("MW", "W") and all(t in (1020, 1110, 1200) for t in (arm.a, arm.m)),
            "Nonstandard start")
    source = original(pair, clocks)
    current = dict(source)
    on_wednesday = set(cc.dates("W", None, None))
    for key, start in ((M, arm.m), (A, arm.a)):
        future = []
        for normal, revised in zip(source[key], cc.times(key, start), strict=True):
            d, a, b, _, c = normal
            require(d == revised[0] and b-a == revised[2]-revised[1] == 80, "Changed contact")
            pick = revised if arm.days == "MW" or d in on_wednesday else normal
            if arm.location == "to_evans_648" and key == A:
                pick = (*pick[:3], "Evans", c)
            future.append(pick)
        current[key] = tuple(future)
    require(len(on_wednesday) == 13 and len(current[A]) == len(current[M]) == 26, "Wrong term")
    require(set(k for k in current if current[k] != source[k]) <= {A, M}, "Changed other clock")
    for key, group in ((A, 19), (M, 3)):
        require(all(exams.guide_group(sources()[0][key]["course"], "MW", start-10) == group
                    for _, start, *_ in current[key])
                and cc.lecture_data(pair)[1][key] == sources()[4][key], "Changed posted final")
    cc.check_exams(pair)
    return current


@lru_cache(maxsize=40)
def other_users(pair, clocks):
    holds = defaultdict(list)
    for (d, room), items in cc.fixed_usage().items():
        if room in ("Evans 648", "Wheeler 150"):
            for start, end, name in items:
                if name not in ("room/"+A, "hold/"+X):
                    holds[d, room].append((start, end, name.split("/", 1)[1], False))
    for k in VARIABLE:
        if k != M:
            room = sources()[0][k]["meetings"][0]["room"]
            for d, a, b, *_ in original(pair, clocks)[k]:
                holds[d, room].append((a-10, b, k, False))
    for key, days, first, last in additional():
        left, right = [int(t[:2])*60+int(t[3:]) for t in (first, last)]
        for d in cc.dates(days, None, None):
            holds[d, "Evans 648"].append((left, cc.upper(right), key, False))
    return dict(holds)


def room_check(pair, clocks, arm):
    seen = defaultdict(list)
    classes = timetable(pair, clocks, arm)
    for key in (A, M):
        room = "Evans 648" if key == A and arm.location == "to_evans_648" else "Wheeler 150"
        for d, start, end, *_ in classes[key]:
            seen[d, room].append((start-10, end, key, True))
    external, = [r for r in sources()[2] if r.key == X]
    location = "Wheeler 150" if arm.location == "to_wheeler_150" else external.room
    for d in cc.dates(external.days, external.first, external.last):
        seen[d, location].append((external.start, cc.upper(external.end), X, True))
    problems = Counter()
    for key, events in seen.items():
        events.extend(other_users(pair, clocks).get(key, []))
        for (a, b, name, x), (c, d, target, y) in combinations(events, 2):
            if (x or y) and max(a, c) < min(b, d):
                problems["/".join(sorted([name, target]))] += 1
    return dict(problems)


@lru_cache(maxsize=160)
def joined(pair, clocks, arm):
    core = cc.teacher_rows(timetable(pair, clocks, arm))
    bad = Counter()
    metrics = {}
    teaching = {}
    links = []
    for label, items in core.items():
        schedule = list(items)
        for item in cc.shared().get(label, ()):
            if item[-1] == X and arm.location == "to_wheeler_150":
                item = (*item[:3], "Wheeler", *item[4:])
            schedule.append(item)
        schedule.sort(key=lambda x: (x[0], x[1], x[2], x[-1]))
        for left, right in zip(schedule, schedule[1:]):
            if left[0] != right[0]:
                continue
            pause = right[1] - left[2]
            if pause < 0 or (pause < 15 and (not left[3] or not right[3] or left[3] != right[3])):
                bad[left[-1]+">"+right[-1]] += 1
            if (left[-1], right[-1]) == (X, A):
                links.append((left[0], pause, left[3] != right[3]))
        # Infeasible origin metrics serve as descriptions only. Every clock is checked above.
        raw = [q[:5] for q in schedule]
        metrics[label] = measurements(raw, enforce=False)
        teaching[label] = sum(v[2]-v[1] for v in raw)
        if not bad:
            require(measurements(raw) == metrics[label], "Unchecked transfer")
    require(len(links) == 13 and len({q[0] for q in links}) == 13
            and len(set(v[1:] for v in links)) == 1, "Inconsistent transfer")
    require(not any(q is None for q in metrics.values()), "Overlapping label")
    return metrics, dict(bad), teaching, links[0][1:]


def evaluate(origin, arm):
    pair, clocks = origin.pair, origin.clocks
    old, conflict, before, old_walk = joined(pair, clocks, reference(origin))
    require(conflict == {"21966/1>21898": 13} and old_walk == (10, True), "Wrong 15-minute case")
    new, faults, after, (pause, crossing) = joined(pair, clocks, arm)
    require(before == after, "Teacher changed or contact load drifted")
    higher = {t: {q for q in MEASURES if old[t][q] < new[t][q]} for t in old}
    veto = dict(rooms=room_check(pair, clocks, arm), staff=faults,
                staff_guard=sum(bool(k.intersection(guards(origin.mode))) for k in higher.values()),
                staff_adverse=sum(bool(k) for k in higher.values()))
    if not faults:
        old_core = cc.teacher_rows(original(pair, clocks))
        new_core = cc.teacher_rows(timetable(pair, clocks, arm))
        a, b = cc.staff_stats(old_core, 15), cc.staff_stats(new_core, 15)
        require(all(a[t][q] >= b[t][q] for t in a for q in guards(origin.mode)),
                "Undergraduate-only staff guard")
    facts = dict(gap_min=pause, interbuilding=crossing, teacher_changes=sum(old[t] != new[t] for t in old),
                 late_staff=sum(old[t]["latest_finish"] < new[t]["latest_finish"] for t in old),
                 gap_staff=sum(old[t]["long_gaps"] < new[t]["long_gaps"] for t in old),
                 long_gap_delta=sum(new[t]["long_gaps"]-old[t]["long_gaps"] for t in old),
                 exams=digest(cc.lecture_data(pair)[1]))
    return veto, facts, [(old[k], new[k], 1) for k in sorted(old)]
