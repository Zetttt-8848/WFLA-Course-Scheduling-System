"""Exact grouped seat allocation with explicit finite opening variables."""
from __future__ import annotations

from collections import defaultdict
from hashlib import sha256
from itertools import combinations, product
from time import monotonic

from ortools.sat.python import cp_model

from ..policies import teaching_dates


def _clock(t):
    return f"{t//60:02d}:{t%60:02d}"


def _overlap(doc):
    dates = {}
    for key, (days, a, b) in doc["slots"].items():
        dates[key] = set(teaching_dates({"calendar": doc["calendar"]}, days,
                                        start=_clock(a), end=_clock(b)))
        if not dates[key]:
            raise ValueError("No teaching dates for a proposed meeting")
    incompatible = set()
    for (a, x), (b, y) in combinations(doc["pools"].items(), 2):
        r, s = x["slot"], y["slot"]
        if dates[r].isdisjoint(dates[s]):
            continue
        _, u, v = doc["slots"][r]
        _, h, j = doc["slots"][s]
        travel = 0 if x["site"] == y["site"] else doc["travel"]
        if u < j + travel and h < v + travel:
            incompatible.add(frozenset((a, b)))
    return incompatible


def _routes(doc, key, incompatible):
    band, blocked, ready, preferred, alternate = key
    if not ready:
        return
    pools = doc["pools"]
    by = defaultdict(list)
    for identity, row in pools.items():
        if row["slot"] == blocked or row["band"] not in (band, None):
            continue
        if row["role"] == "elective" and row["track"] != preferred and not alternate:
            continue
        by[row["role"]].append(identity)
    for path in product(by["core"], by["lecture"], by["lab"], by["elective"]):
        if pools[path[1]]["track"] != pools[path[2]]["track"]:
            continue
        if any(frozenset(pair) in incompatible for pair in combinations(path, 2)):
            continue
        yield path


def _resources(doc):
    rooms, staff = defaultdict(list), defaultdict(list)
    for k, r in doc["rooms"].items():
        for slot in r["slots"]:
            rooms[r["family"], slot].append(k)
    for k, r in doc["staff"].items():
        for slot in r["slots"]:
            staff[r["qualified"], slot].append(k)
    return rooms, staff


def _decode(doc, grouped, opened, engine, seed):
    rooms, staff = _resources(doc)
    sections, queues = [], defaultdict(list)
    for pool, qty in sorted(opened.items()):
        x = doc["pools"][pool]
        for _ in range(engine.value(qty)):
            sid = len(sections) + 1
            sections.append(dict(id=sid, pool=pool, slot=x["slot"],
                                 room=rooms[x["room_family"], x["slot"]].pop(),
                                 teacher=staff[x["role"], x["slot"]].pop(),
                                 capacity=x["seats"]))
            queues[pool].append(sid)
    # Explicit empty lists keep every unassigned student in the decoded ledger.
    seats = defaultdict(int)
    assignments = [[] for _ in doc["students"]]
    for ids, choices in grouped:
        order = sorted(ids, key=lambda uid: sha256(f"{seed}/{uid}".encode()).digest())
        i = 0
        for route, variable in choices:
            take = engine.value(variable)
            for uid in order[i:i + take]:
                for pool in route:
                    cap = doc["pools"][pool]["seats"]
                    sid = queues[pool][seats[pool] // cap]
                    seats[pool] += 1
                    assignments[uid - 1].append(sid)
            i += take
    return dict(sections=sections, assignments=assignments)


def solve(doc, frozen):
    started = monotonic()
    groups = defaultdict(list)
    for person in doc["students"]:
        key = tuple(person[k] for k in ("band", "blocked", "ready", "preferred", "alternate"))
        groups[key].append(person["id"])
    model = cp_model.CpModel()
    rooms, staff = _resources(doc)
    conflict = _overlap(doc)
    grouped, all_vars, primary, usage = [], [], [], defaultdict(list)
    n = len(doc["students"])
    for key, ids in groups.items():
        paths = []
        for route in _routes(doc, key, conflict):
            amount = model.new_int_var(0, len(ids), "assigned")
            for pool in route:
                usage[pool].append(amount)
            paths.append((route, amount))
            all_vars.append(amount)
            if doc["pools"][route[-1]]["track"] == key[3]:
                primary.append(amount)
        if paths:
            model.add(sum(v for _, v in paths) <= len(ids))
        grouped.append((ids, paths))

    opened = {}
    room_use, staff_use = defaultdict(list), defaultdict(list)
    for pid, x in doc["pools"].items():
        r, t = (x["room_family"], x["slot"]), (x["role"], x["slot"])
        qty = model.new_int_var(0, min(len(rooms[r]), len(staff[t])), "sections")
        opened[pid] = qty
        room_use[r].append(qty)
        staff_use[t].append(qty)
        seats = sum(usage[pid])
        model.add(seats <= x["seats"] * qty)
        # Canonical packing excludes empty sections.
        model.add(seats >= x["seats"] * (qty - 1) + 1)
    for use, available in ((room_use, rooms), (staff_use, staff)):
        for key, quantities in use.items():
            model.add(sum(quantities) <= len(available[key]))
    # At most four nonempty sections per served person. Mixed-radix weights are exact.
    weight = 4 * n + 1
    model.maximize(((n + 1) * sum(all_vars) + sum(primary)) * weight - sum(opened.values()))
    limits = frozen["limits"]
    engine = cp_model.CpSolver()
    engine.parameters.num_search_workers = limits["workers"]
    engine.parameters.random_seed = frozen["seed"]
    engine.parameters.max_memory_in_mb = limits["memory_mib"]
    engine.parameters.max_time_in_seconds = limits["search_seconds"]
    info = dict(groups=len(groups), route_variables=len(all_vars), opening_variables=len(opened),
                compile_s=monotonic() - started)
    status = engine.solve(model)
    info.update(status=engine.status_name(status), search_s=engine.wall_time,
                branches=engine.num_branches, conflicts=engine.num_conflicts)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None, info
    start_decode = monotonic()
    plan = _decode(doc, grouped, opened, engine, frozen["seed"])
    info.update(K=engine.value(sum(all_vars)), preferred=engine.value(sum(primary)),
                objective=engine.value(((n + 1) * sum(all_vars) + sum(primary)) * weight -
                                       sum(opened.values())), objective_upper=engine.best_objective_bound,
                decode_s=monotonic() - start_decode)
    return plan, info
