"""Protected retiming with fixed bookings, dated workloads and individual daily guards.

A factor is a finite table of jointly permitted options for a person's day
or for two appointments sharing a room. All-zero option indices reproduce
the complete source allocation. No target or comparison schedule is used.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
from itertools import combinations, product
from math import prod
from time import monotonic

from ..campus.audit import _calendar, _expand, _available
from ..campus.protocol import SPEC, cohort, digest
from .oracle import require

ID = "coordination-protected-clocks-1"
MAX_DAY = 4096
MAX_COMPONENT = 1_000_000
C = SPEC["comfort"]
ZERO = (0, 0, 0, 0)
COSTS = ("adjacent_high", "early", "long_gaps", "gap_minutes")
CONTROL = (*COSTS, "longest_run", "fragmented_gaps", "late", "unpopular", "missed_meals")


@dataclass(frozen=True)
class Appointment:
    option: str
    room: str
    site: str
    intensity: int
    slots: dict


@dataclass
class Factor:
    sections: tuple
    costs: dict


def _check(deadline):
    if monotonic() >= deadline:
        raise TimeoutError("Protected retiming could not be completed within the budget")


def _physical(item):
    return {k: v for k, v in item.items() if k not in ("id", "pattern")}


def _classes(doc, source, review):
    people = cohort(doc)[0]
    return [(people[u], x["sections"]) for u, x in review["outcomes"].items()] + [
        (t, review["taught"][t["id"]]) for t in doc["teachers"]
    ]


def _domain(doc, source, review, people, deadline):
    require("history" not in doc and not doc.get("seat_expansion") and review["valid"] and
            review["K"] == review["N"] > 0 and source["input_hash"] == digest(doc),
            "Use a complete pre-term schedule on original resources")
    rooms = {x["id"]: x for x in doc["rooms"]}
    fixed = {s for p, ids in people if "available" in p or p.get("unavailable") for s in ids}
    calendar = _calendar(doc["calendar"])
    periods = {k: tuple(sorted(_expand(rows, calendar))) for k, rows in doc["patterns"].items()}
    choices = {}
    for section in doc["sections"]:
        _check(deadline)
        sid = section["id"]
        if sid not in source["open"]:
            continue
        require(section.get("status", "scheduled") == "scheduled" and not section.get("history_finished"),
                "Unsupported physical delivery")
        prior, = [o for o in section["options"] if o["id"] == source["open"][sid]]
        room = rooms[prior["room"]]
        start = periods[prior["pattern"]]
        require(start and len({d for d, _, _ in start}) == len(start), "Expected one session per date")
        lengths = [(d, b-a) for d, a, b in start]
        seen, menu = set(), []
        for offered in [prior, *sorted(section["options"], key=lambda o: o["id"])]:
            if _physical(offered) != _physical(prior):
                continue
            times = periods[offered["pattern"]]
            if times in seen or [(d, b-a) for d, a, b in times] != lengths:
                continue
            if not _available(room, times, calendar):
                continue
            seen.add(times)
            menu.append(Appointment(offered["id"], room["id"], room["building"], section["intensity"],
                                    {d: (a, b) for d, a, b in times}))
            if sid in fixed or section.get("locked"):
                break
        require(menu and menu[0].option == prior["id"], "Invalid prior appointment")
        choices[sid] = tuple(menu)
    require(choices.keys() == source["open"].keys(), "Missing prior opening")
    return choices


def _meal(busy):
    start, end, length = C["meal"]
    cursor = start
    for left, right in sorted(busy):
        if right <= cursor:
            continue
        if min(end, left) - cursor >= length:
            return 0
        cursor = max(cursor, right)
    return int(end - cursor < length)


def _daily(ordered, day, travel, avoid):
    """Evaluate a fixed chronological order. Invalid walks and reversals are forbidden."""
    last = None
    occupied = []
    counts = Counter()
    running = 0
    for choice in ordered:
        a, b = choice.slots[day]
        if last is not None:
            origin, until, previous = last
            move = 0 if origin == choice.site else travel.get(origin, {}).get(choice.site)
            if move is None or a < until + move:
                return None
            if move:
                occupied.append((until, until + move))
            gap = a - until - move
            counts["gap_minutes"] += gap
            counts["fragmented_gaps"] += 0 < gap < 30
            counts["long_gaps"] += gap > C["long_gap"]
            if gap <= C["adjacent_gap_minutes"]:
                counts["adjacent_high"] += min(choice.intensity, previous) >= C["intensity_threshold"]
            else:
                running = 0
        running += b-a
        counts["longest_run"] = max(counts["longest_run"], running)
        early, late = a < C["early"], b > C["late"]
        counts["early"] += early
        counts["late"] += late
        counts["unpopular"] += early or late or avoid
        last = choice.site, b, choice.intensity
        occupied.append((a, b))
    counts["missed_meals"] = _meal(occupied)
    return tuple(counts[k] for k in CONTROL)


def _person_days(people, menus, deadline):
    repeated = Counter((tuple(sorted(ids)), tuple(sorted(p.get("preferences", {}).get("avoid_days", ()))))
                       for p, ids in people)
    factors = Counter()
    for (ids, avoid), n in repeated.items():
        _check(deadline)
        days = defaultdict(list)
        for sid in ids:
            for day in menus[sid][0].slots:
                days[day].append(sid)
        for day, body in days.items():
            if any(len(menus[s]) > 1 for s in body):
                sequence = tuple(sorted(body, key=lambda s: menus[s][0].slots[day]))
                ignored = "MTWRFSU"[date.fromisoformat(day).weekday()] in avoid
                factors[sequence, day, ignored] += n
    return factors


def _combine(book, ids, values):
    """Intersect constraints with the same scope and sum their protected costs."""
    require((0,) * len(ids) in values, "Lost originally valid clock combination")
    if ids in book:
        old = book[ids]
        book[ids] = {x: tuple(a+b for a, b in zip(old[x], v, strict=True))
                     for x, v in values.items() if x in old}
    else:
        book[ids] = values


def _factors(menus, people, travel, deadline, day_limit):
    book = {}
    info = Counter()
    days = _person_days(people, menus, deadline)
    for (sequence, day, avoid), multiplier in days.items():
        _check(deadline)
        ids = tuple(sorted(s for s in sequence if len(menus[s]) > 1))
        count = prod(len(menus[s]) for s in ids)
        info["days"] += 1
        info["represented_days"] += multiplier
        if count > day_limit:
            # Keep the baseline feasible everywhere and prevent any attempted
            # change involving a profile outside the published table limit.
            info["frozen_days"] += 1
            for s in ids:
                _combine(book, (s,), {(0,): ZERO})
            continue
        previous = _daily([menus[s][0] for s in sequence], day, travel, avoid)
        require(previous is not None, "Invalid starting itinerary")
        rows = {}
        for row in product(*(range(len(menus[s])) for s in ids)):
            _check(deadline)
            info["tested"] += 1
            selected = dict(zip(ids, row, strict=True))
            values = _daily([menus[s][selected.get(s, 0)] for s in sequence], day, travel, avoid)
            if values is None or any(a > b for a, b in zip(values, previous, strict=True)):
                info["rejected"] += 1
                continue
            rows[row] = tuple((values[i]-previous[i]) * multiplier for i in range(len(COSTS)))
        _combine(book, ids, rows)
    by_room = defaultdict(list)
    for sid, menu in menus.items():
        by_room[menu[0].room].append(sid)
    for group in by_room.values():
        for x, y in combinations(sorted(group), 2):
            _check(deadline)
            shared = sorted(menus[x][0].slots.keys() & menus[y][0].slots.keys())
            ids = tuple(s for s in (x, y) if len(menus[s]) > 1)
            if not shared or not ids:
                continue
            rows = {}
            for i, j in product(range(len(menus[x])), range(len(menus[y]))):
                info["room_pairs"] += 1
                a, b = menus[x][i], menus[y][j]
                if any(a.slots[d][0] < b.slots[d][1] and b.slots[d][0] < a.slots[d][1] for d in shared):
                    info["room_rejected"] += 1
                    continue
                rows[tuple(v for s, v in ((x, i), (y, j)) if s in ids)] = ZERO
            if len(rows) < len(menus[x]) * len(menus[y]):
                _combine(book, ids, rows)
    info["tables"] = len(book)
    stats = {name: info[name] for name in ("days", "represented_days", "frozen_days", "tested", "rejected",
                                            "room_pairs", "room_rejected", "tables")}
    return [Factor(ids, table) for ids, table in sorted(book.items())], stats


def _restrict(menus, tables, deadline):
    """Remove options that fail a single mandatory table, to a fixed point."""
    domains = {s: set(range(len(m))) for s, m in menus.items() if len(m) > 1}
    changed = True
    while changed:
        changed = False
        for table in tables:
            _check(deadline)
            ids = table.sections
            rows = {row: values for row, values in table.costs.items()
                    if all(v in domains[s] for v, s in zip(row, ids, strict=True))}
            table.costs = rows
            for i, s in enumerate(ids):
                retained = {k[i] for k in rows}
                require(0 in retained, "Propagation removed the original clock")
                if retained != domains[s]:
                    domains[s] = retained
                    changed = True
    reduced = {}
    for table in tables:
        keep = [i for i, s in enumerate(table.sections) if len(domains[s]) > 1]
        if keep:
            ids = tuple(table.sections[i] for i in keep)
            values = {tuple(row[i] for i in keep): costs for row, costs in table.costs.items()}
            _combine(reduced, ids, values)
        else:
            require(list(table.costs.values()) == [ZERO], "Constant profile changed")
    remaining = {s: sorted(v) for s, v in domains.items() if len(v) > 1}
    return remaining, [Factor(k, rows) for k, rows in sorted(reduced.items())]


def _blocks(domains, tables):
    graph, incidence = {s: set() for s in domains}, defaultdict(list)
    for table in tables:
        head, *rest = table.sections
        incidence[head].append(table)
        for s in rest:
            graph[head].add(s)
            graph[s].add(head)
    seen = set()
    for sid in sorted(domains):
        if sid in seen:
            continue
        group, todo = set(), [sid]
        while todo:
            current = todo.pop()
            if current not in group:
                group.add(current)
                todo.extend(graph[current] - group)
        seen.update(group)
        ids = tuple(sorted(group))
        yield ids, [table for key in ids for table in incidence[key]]


def _best(group, factors, domains, deadline, limit):
    count = prod(len(domains[s]) for s in group)
    zero = (0,) * len(group)
    if count > limit:
        return zero, (*ZERO, 0), dict(products=count, tested=0, accepted=0, fixed=True)
    order = {s: i for i, s in enumerate(group)}
    values = [(tuple(order[s] for s in table.sections), table.costs) for table in factors]
    winner, best = zero, (*ZERO, 0)
    valid = 0
    for row in product(*(domains[s] for s in group)):
        _check(deadline)
        totals = list(ZERO)
        for indices, matrix in values:
            cost = matrix.get(tuple(row[i] for i in indices))
            if cost is None:
                break
            for k in range(len(ZERO)):
                totals[k] += cost[k]
        else:
            valid += 1
            score = (*totals, sum(k != 0 for k in row))
            if score < best:
                winner, best = row, score
    require(valid > 0, "Original timetable is absent from a component")
    return winner, best, dict(products=count, tested=count, accepted=valid, fixed=False)


def solve(doc, source, verified, *, seconds=120, day_limit=MAX_DAY, component_limit=MAX_COMPONENT):
    """Retain source identities. A restricted or incomplete exploration never rules out other schedules."""
    started = monotonic()
    require(type(day_limit) is type(component_limit) is int and 1 <= day_limit <= MAX_DAY
            and 1 <= component_limit <= MAX_COMPONENT and seconds <= 120, "Invalid clock budget")
    expires = started + seconds
    _check(expires)
    people = _classes(doc, source, verified)
    menus = _domain(doc, source, verified, people, expires)
    tables, stats = _factors(menus, people, doc["travel"], expires, day_limit)
    choices = sum(map(len, menus.values()))
    domains, active = _restrict(menus, tables, expires)
    ready = monotonic()
    totals = [0] * (len(COSTS) + 1)
    candidate = source["open"].copy()
    blocks = []
    for group, constraints in _blocks(domains, active):
        _check(expires)
        row, costs, trace = _best(group, constraints, domains, expires, component_limit)
        blocks.append(dict(count=len(group), ids=digest(group), **trace))
        for sid, ix in zip(group, row, strict=True):
            candidate[sid] = menus[sid][ix].option
        for i, x in enumerate(costs):
            totals[i] += x
    changed = {sid: oid for sid, oid in candidate.items() if source["open"][sid] != oid}
    frozen = sum(row["fixed"] for row in blocks)
    require(totals[-1] == len(changed) and all(value <= 0 for value in totals[:-1]),
            "Different clock cost or number of edits")
    detail = dict(eligible_options=choices, classes=len(menus), mutable=sum(len(v) > 1 for v in menus.values()),
                  retained_variables=len(domains), tables=stats, components=len(blocks),
                  largest=max((x["count"] for x in blocks), default=0), component_digest=digest(blocks),
                  products=sum(x["products"] for x in blocks), tested=sum(x["tested"] for x in blocks),
                  compatible=sum(x["accepted"] for x in blocks), frozen_components=frozen,
                  restricted=bool(frozen or stats["frozen_days"]),
                  delta=dict(zip((*COSTS, "edits"), totals, strict=True)), changes=changed, pass_95=None)
    _check(expires)
    return dict(source, open=candidate), detail, dict(restrictions_s=ready-started, search_s=monotonic()-ready)
