"""Independent full Cartesian replay of the common-grid capacity certificate.

This verifier does not import the planner, its placement builder, or its cuts.
It expands the original dates, scans every raw product rank, and uses integral
matching instead of signature-subset inequalities.
"""
from __future__ import annotations

from collections import Counter, defaultdict, deque
from itertools import combinations, product
from math import prod

from ..campus.audit import _available, _calendar, _expand, clashes
from ..campus.protocol import cohort, digest
from ..campus.schema import validate
from .oracle import require


def _read(doc):
    validate(doc)
    require(not doc.get("history") and "seat_expansion" not in doc, "Unregistered physical menu")
    calendar = _calendar(doc["calendar"])
    sections = {s["id"]: s for s in doc["sections"]}
    courses = {s["id"]: s for s in doc["courses"]}
    rooms = {s["id"]: s for s in doc["rooms"]}
    teachers = {s["id"]: s for s in doc["teachers"]}
    menus, banned = [], {}
    events, caps, places = {}, {}, {}
    for sid, sec in sorted(sections.items()):
        values = [None]
        lock = sec.get("locked")
        if lock not in (None, "CLOSED") or sec.get("required") or sec.get("occupied"):
            banned[len(menus), None] = "required_closed"
        cid, kind = sec["course"], sec["component"]
        course = courses[cid]
        for option in sorted(sec["options"], key=lambda o: o["id"]):
            k = sid, option["id"]
            values.append(k)
            valid = (not sec.get("cancelled") and lock in (None, k[1])
                     and sec.get("status", "scheduled") in ("scheduled", "async"))
            seats = option["capacity"]-sec.get("occupied", 0)
            valid &= seats >= max(sec.get("min_size", 0), sum(sec.get("reserves", {}).values()))
            rows = []
            if valid and sec.get("status") == "async":
                minutes = sec["async_minutes"]
                valid &= not course.get("contact_minutes", {}).get(kind, 0)
            elif valid:
                room = rooms[option["room"]]
                valid &= (set(sec.get("features", ())) | set(course.get("features", ()))) <= set(room["features"])
                valid &= option["capacity"] <= room["capacity"]
                for slot in doc["patterns"][option["pattern"]]:
                    actual = list(_expand([slot], calendar))
                    valid &= bool(actual)
                    rows += [(d, a, b, room["building"], sid, sec["intensity"]) for d, a, b in actual]
                minutes = sum(b-a for _, a, b, *_ in rows)
                valid &= minutes >= course.get("contact_minutes", {}).get(kind, 1)
                valid &= _available(room, rows, calendar) and not any(clashes(rows))
            if valid:
                for tid in option["teachers"]:
                    teacher = teachers[tid]
                    valid &= (minutes <= teacher["max_minutes"] and _available(teacher, rows, calendar)
                              and bool({cid, cid+":"+kind} & set(teacher["qualified"])))
            if not valid:
                banned[len(menus), k] = "unavailable"
                continue
            places[k] = option
            caps[k] = seats
            events[k] = rows
        menus.append(values)
    people_edges, rooms_hit, staff_hit = set(), defaultdict(set), defaultdict(set)
    for a, b in combinations(places, 2):
        if a[0] == b[0]:
            continue
        together = events[a]+events[b]
        if any(clashes(together, doc["travel"])):
            people_edges.update(((a, b), (b, a)))
            if set(places[a]["teachers"]) & set(places[b]["teachers"]):
                staff_hit[b].add(a)
        if places[a].get("room") and places[a]["room"] == places[b].get("room") and any(clashes(together)):
            rooms_hit[b].add(a)
    return menus, banned, caps, sections, courses, people_edges, rooms_hit, staff_hit


def _walk_paths(people, caps, unit, courses, collision):
    canonical = {name: c for c, rec in courses.items() for name in [c, *rec.get("aliases", [])]}
    groups = defaultdict(set)
    for uid, person in people.items():
        reqs = []
        if not person.get("incomplete"):
            for req in person.get("requests", ()):
                reqs.append(tuple(sorted(set(map(canonical.get, req["courses"])))))
        groups[tuple(sorted(reqs))].add(uid)
    signatures = sorted(groups)
    tags = [groups[s] for s in signatures]
    routes, counted = [], []
    for j, requests in enumerate(signatures):
        raw = 0
        available = set()
        for codes in product(*requests) if requests else ():
            parts = [[k for k, v in unit.items() if v == (c, u) and caps[k] > 0]
                     for c in codes for u in courses[c]["components"]]
            raw += prod(map(len, parts))
            require(raw <= 25_000, "Unregistered basket volume")
            if len(set(codes)) != len(codes):
                continue
            for basket in product(*parts):
                if not collision.intersection(combinations(basket, 2)):
                    available.add(tuple(sorted(basket)))
        counted.append(dict(people=len(tags[j]), combinations=raw, baskets=len(available)))
        routes.extend((j, x) for x in sorted(available))
    return signatures, tags, routes, counted


def _flow(people, seats, potential):
    """Integral matching with unrestricted optimistic service outside this component."""
    residual = defaultdict(Counter)
    free = 0

    def arc(a, b, value):
        residual[a][b] = value
        residual[b][a] = 0

    for i, n in people.items():
        if i not in potential:
            free += n
        elif n:
            arc("start", i, n)
            for slot in sorted(potential[i]):
                arc(i, slot, n)
                arc(slot, "end", seats[slot])
    while True:
        q = deque(["start"])
        previous = {"start": None}
        while q and "end" not in previous:
            key = q.popleft()
            for other, cap in residual[key].items():
                if cap and other not in previous:
                    previous[other] = key
                    q.append(other)
        if "end" not in previous:
            return free
        path = []
        node = "end"
        while node != "start":
            path.append((previous[node], node))
            node = previous[node]
        shift = min(residual[a][b] for a, b in path)
        for a, b in path:
            residual[a][b] -= shift
            residual[b][a] += shift
        free += shift


def _ceiling(allowed, seats, units, tags, groups):
    people = defaultdict(list)
    for i, basket in allowed:
        people[i].append(set(basket))
    networks = defaultdict(dict)
    for component in set(units.values()):
        candidates = {k for k, v in units.items() if v == component}
        for i, options in people.items():
            if all(not candidates.isdisjoint(row) for row in options):
                networks[component][i] = set().union(*options) & candidates
    answer = []
    for g in groups:
        demands = {i: len(tags[i] & g) for i in people}
        answer.append(min([sum(demands.values()), *(_flow(demands, seats, w) for w in networks.values())]))
    return answer


def verify_grid(doc, members, floors, report):
    people = cohort(doc)[0]
    require(members and members[0] == set(people) and all(g <= members[0] for g in members)
            and digest(doc) == report["input_hash"] and [digest(sorted(g)) for g in members] == report["members"],
            "Changed cohort, group or input")
    menus, banned, caps, sections, courses, collision, rooms, teachers = _read(doc)
    total = prod(map(len, menus))
    require(total == report["product"] <= 500_000, "Different proposal space")
    unit = {k: (sections[k[0]]["course"], sections[k[0]]["component"]) for k in caps}
    sig, tags, paths, counts = _walk_paths(people, caps, unit, courses, collision)
    require(report["signatures"] == digest(sig) and report["per_signature"] == counts
            and report["paths"] == digest(paths) and report["baskets"] == len(paths), "Changed support")
    require(len(tags) <= 18 and sum(map(len, tags)) == len(people)
            and set().union(*tags) == set(people), "Repeated or unrepresented student")
    masks = [(1 << i, set(row)) for i, (_, row) in enumerate(paths)]
    failures = dict.fromkeys(("required_closed", "unavailable", "room", "teacher"), 0)
    seen, first = Counter(), {}
    for rank, grid in enumerate(product(*menus)):
        held = set()
        for j, option in enumerate(grid):
            reason = banned.get((j, option))
            if not reason and option:
                if held & rooms[option]:
                    reason = "room"
                elif held & teachers[option]:
                    reason = "teacher"
            if reason:
                failures[reason] += 1
                break
            if option:
                held.add(option)
        else:
            live = sum(bit for bit, path in masks if path <= held)
            seen[live] += 1
            first.setdefault(live, rank)
    keys = sorted(seen, key=lambda x: (-x.bit_count(), x))
    require(failures == report["failures"] and total-sum(failures.values()) == report["compatible"]
            and len(keys) == len(report["supports"]) == report["distinct"], "Changed grid classification")
    kept = [i for i, mask in enumerate(keys) if not any(other | mask == other for other in keys[:i])]
    require(report["maximal"] == len(kept) and report["dominated_grids"] ==
            sum(number for mask, number in seen.items() if mask not in {keys[i] for i in kept}),
            "Maximal-grid coverage changed")
    for i, mask in enumerate(keys):
        row = report["supports"][i]
        j = next(t for t in kept if keys[t] | mask == keys[t])
        live = [r for index, r in enumerate(paths) if mask & (1 << index)]
        ceilings = _ceiling(live, caps, unit, tags, members)
        require(row == dict(mask=hex(mask), grids=seen[mask], first_rank=first[mask], covered_by=j,
                            upper=ceilings) and all(a <= b for a, b in
                            zip(ceilings, report["supports"][j]["upper"], strict=True)),
                "Lost compatible placement, incorrect coverage or failed matching check")
    summary = []
    for k in sorted(set(floors)):
        candidates = [i for i, r in enumerate(report["supports"]) if r["upper"][0] >= k]
        summary.append(dict(minimum=k, possible_grids=sum(seen[keys[i]] for i in candidates),
                            retained_supports=len(candidates), maximal_supports=len(set(kept) & set(candidates)),
                            upper=[max((report["supports"][i]["upper"][j] for i in candidates), default=None)
                                   for j in range(len(members))]))
    require(summary == report["floors"], "Lost grid or changed group floor")
    return True
