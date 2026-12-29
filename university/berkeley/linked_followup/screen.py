"""Screen the complete clock product. A blank discussion retains its room."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import replace
from functools import lru_cache
from itertools import product

from ...campus.protocol import digest
from ...policies import berkeley_booking as book, teaching_dates, berkeley_room_audit
from ..econ_solver import calendar, clock
from .. import retime_grid
from .source import (CFG, CONTROL, DESIGN, DISC, METRICS, THEORY, VARIABLE, exams,
                     pairs, require, sources)


def base_start(k):
    return sources()[0][k]["meetings"][0]["start"]


def fixed_discussions():
    return {k: base_start(k) for k in DISC}


def choices():
    return {k: tuple(book.ANY[60 if k == "21874" else 90]) for k in DISC}


@lru_cache(maxsize=6)
def lectures(pair):
    require(pair in pairs(), "Unknown clock pair")
    tag, right = pair.split("__")
    left = retime_grid.design()[tag + "__posted"]["pair"][0]
    minute = int(right[2:4]) * 60 + int(right[4:])
    m = retime_grid.design()[tag + "__posted"]["pair"][1]
    require(exams.guide_group(m["course"], "MW", minute) == exams.COMMON[m["course"]]
            and m["ccn"] == METRICS and left["ccn"] == THEORY, "Check the common exam")
    return {THEORY: (left["days"], left["start"]), METRICS: ("MW", minute)}, {
        **sources()[4], THEORY: left["final"]}


@lru_cache(maxsize=128)
def moved(policy, k, days, start):
    old = calendar(policy)[k]
    data, _, _, _, _, profile = sources()
    record, = data[k]["meetings"]
    length = old.end - old.begin
    dates = frozenset(d for d in teaching_dates(profile, days)
                      if record["first"] <= d <= record["last"])
    require(k in VARIABLE and len(dates) == len(old.days) and len(days) == len(record["days"])
            and old.start == old.begin + 10, "Changed frequency or dated minutes")
    return replace(old, days=dates, begin=start, start=start + 10, end=start + length)


@lru_cache(maxsize=12)
def before_discussions(pair, policy):
    base = dict(calendar(policy))
    for key, (days, start) in lectures(pair)[0].items():
        base[key] = moved(policy, key, days, start)
    return base


@lru_cache(maxsize=1)
def outside():
    _, _, holds, tests, _, profile = sources()
    spans = []
    for h in holds:
        days = frozenset(d for d in teaching_dates(profile, h.days)
                         if not h.first or h.first <= d <= h.last)
        end = h.end + int(h.end % 30 == 29)
        require(days and h.start < end, "Invalid outside hold")
        spans.append((h.key, h.room, days, h.start, end, h.credits))
    spans.extend((x.key, room, {x.day}, x.start, x.end, ())
                 for x in tests for room in x.places)
    return tuple(spans)


def clash(days, start, end, dates, a, b):
    return max(start, a) < min(end, b) and not days.isdisjoint(dates)


def fixed_conflicts(k, m, events):
    reasons = []
    for j, q in events.items():
        if j in VARIABLE:
            continue
        if q.room == m.room and clash(m.days, m.begin, m.end, q.days, q.begin, q.end):
            reasons.append("room/" + j)
    for key, room, dates, a, b, _ in outside():
        if room and room == m.room and clash(m.days, m.begin, m.end, dates, a, b):
            reasons.append("hold/" + key)
    return reasons


@lru_cache(maxsize=1)
def independence():
    # The six relevant rooms are distinct and no credited teacher occurs in
    # two changed sections. Thus the cartesian product has unary vetoes.
    events = calendar(DESIGN["room_policy"][0])
    credits = [r for k in VARIABLE for r in events[k].credits]
    require(len({events[k].room for k in VARIABLE}) == len(VARIABLE)
            and len(credits) == len(set(credits)) == 2
            and all(not events[k].credits for k in DISC)
            and not any(set(tags) & set(credits) for *_, tags in outside())
            and all(not (set(m.credits) & set(credits)) for k, m in events.items() if k not in VARIABLE),
            "Recheck dependencies among clock choices")
    require(all(not r["matched_other_scheduled"] for r in berkeley_room_audit.staff()),
            "New teaching credit")
    return True


@lru_cache(maxsize=1)
def rejected():
    independence()
    policy = DESIGN["room_policy"][0]
    events = calendar(policy)
    bad = {}
    for k, starts in choices().items():
        days = sources()[0][k]["meetings"][0]["days"]
        for minute in starts:
            m = moved(policy, k, days, minute)
            pattern = book.slot(days, clock(minute), clock(m.end), sis=False)
            reasons = fixed_conflicts(k, m, events)
            if pattern["standard"] is not True:
                reasons.append("nonstandard")
            if k == "21874" and pattern["priority_prime"]:
                reasons.append("prime")
            if reasons:
                bad[k, minute] = tuple(sorted(reasons))
    return bad


def admitted():
    return {k: tuple(t for t in starts if (k, t) not in rejected()) for k, starts in choices().items()}


@lru_cache(maxsize=6)
def lecture_veto(pair):
    independence()
    tags, current = lectures(pair)
    events = before_discussions(pair, DESIGN["room_policy"][0])
    reasons = []
    for k, (days, start) in tags.items():
        m = events[k]
        pattern = book.slot(days, clock(start), clock(m.end), sis=False)
        if pattern["standard"] is not True:
            reasons.append(k + ":nonstandard")
        reasons.extend(k + ":" + why for why in fixed_conflicts(k, m, events))
        current_test = current[k]
        for j, other in current.items():
            if k != j and other and retime_grid.overlap(current_test, other):
                if set(current_test["rooms"]) & set(other["rooms"]):
                    reasons.append(k + ":exam_room/" + j)
                if set(m.credits) & set(events[j].credits):
                    reasons.append(k + ":exam_teacher/" + j)
        for test in sources()[3]:
            if (test.day == current_test["date"] and test.start < current_test["end"]
                    and current_test["start"] < test.end and set(current_test["rooms"]) & set(test.places)):
                reasons.append(k + ":external_exam/" + test.key)
    return tuple(sorted(reasons))


def product_rows(pair):
    failures = rejected()
    lecture = lecture_veto(pair)
    for times in product(*choices().values()):
        reasons = list(lecture)
        for k, t in zip(DISC, times, strict=True):
            reasons.extend(k + ":" + q for q in failures.get((k, t), ()))
        yield times, tuple(sorted(reasons))


@lru_cache(maxsize=1)
def preflight():
    panels = {}
    for pair in pairs():
        all_rows = list(product_rows(pair))
        by_reason = Counter(r for _, reasons in all_rows for r in reasons)
        clear = sum(not why for _, why in all_rows)
        panels[pair] = dict(total=len(all_rows), retained=clear,
                            rejected=len(all_rows) - clear, counts=dict(sorted(by_reason.items())),
                            lecture=list(lecture_veto(pair)), ordered_digest=digest(all_rows))
    require(sum(x["total"] for x in panels.values()) == 20412 and not lecture_veto(CONTROL)
            and all(t in admitted()[k] for k, t in fixed_discussions().items()),
            "Unexpected screen or lost fixed control")
    return panels


@lru_cache(maxsize=3)
def shared_conflicts(gap):
    """Check additional printed staff matches against fixed rows, including travel."""
    independence()
    by = defaultdict(list)
    for key, m in calendar(DESIGN["room_policy"][0]).items():
        for tag in m.credits:
            for day in m.days:
                by[tag, day].append((m.start, m.end, m.place, key))
    for key, room, dates, a, b, tags in outside():
        for tag in tags:
            for d in dates:
                by[tag, d].append((a + 10, b, room.rsplit(" ", 1)[0] if room else None, key))
    conflicts = Counter()
    for spans in by.values():
        spans.sort()
        for (a, b, r, k), (c, d, q, j) in zip(spans, spans[1:]):
            require((r and q) or c - b >= gap, "Unknown short transfer")
            if c < b or (q != r and c - b < gap):
                require(k not in VARIABLE and j not in VARIABLE, "Unexpected dynamic staff conflict")
                conflicts[k + ">" + j] += 1
    return dict(conflicts)
