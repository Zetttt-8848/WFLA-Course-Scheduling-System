"""Whole-term closure experiments. One common resource ledger per incident."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations
from time import monotonic

from ortools.sat.python import cp_model

from .calendar import minutes

MODES = ("none", "building", "campus")
SEED = 261227
TIME = 10
TOTAL = 30
MEMORY = 1024


@dataclass(frozen=True)
class Event:
    level: str
    key: str
    closed: tuple[str, ...]

    @property
    def name(self):
        return self.level + "/" + self.key


def events(campus):
    for key in sorted(campus.rooms):
        yield Event("room", key, (key,))
    for key, ids in sorted(campus.by_building.items()):
        yield Event("building", key, tuple(sorted(ids)))
    yield Event("extreme", "all", tuple(sorted(campus.rooms)))


def fitting(campus):
    """A substitute must also avoid every unrelated dated reservation."""
    alternatives = {}
    comparable = {}
    for room, src in campus.rooms.items():
        comparable[room] = tuple(sorted(key for key,dst in campus.rooms.items()
            if key != room and key not in campus.pending
            and src["kind"] and dst["kind"] == src["kind"]
            and src["capacity"] is not None and dst["capacity"] is not None
            and dst["capacity"] >= src["capacity"]))
    for key, block in campus.bundles.items():
        alternatives[key] = tuple(q for q in comparable[block.room]
                                  if not (block.bits & campus.fixed[q]))
    return alternatives


def choices(campus, available, event, mode):
    if mode not in MODES:
        raise ValueError("Invalid move setting")
    closed = set(event.closed)
    offered = {}
    for room in event.closed:
        src = campus.rooms[room]
        for k in campus.by_room[room]:
            offered[k] = tuple(q for q in available[k] if mode != "none" and q not in closed
                               and (mode == "campus" or campus.rooms[q]["building"] == src["building"]))
    return offered


def cost(campus, key, target):
    src = campus.rooms[campus.bundles[key].room]
    dst = campus.rooms[target]
    return int(src["building"] != dst["building"]), dst["capacity"] - src["capacity"]


def value(campus, mapping):
    v = [0,0,0,0]
    for k, target in mapping.items():
        b = campus.bundles[k]
        v[0] += minutes(b.ug)
        v[1] += minutes(b.bits)
        edit, excess = cost(campus,k,target)
        v[2] += edit
        v[3] += excess
    return v


def _edges(campus, options):
    # Disjoint in the same origin by construction. Only a multi-room outage
    # can cause two original blocks to vie for the same replacement minute.
    grouped = defaultdict(list)
    for k, targets in options.items():
        if targets:
            grouped[campus.bundles[k].room].append(k)
    sets = {k:set(options[k]) for g in grouped.values() for k in g}
    for left,right in combinations(sorted(grouped),2):
        for a in grouped[left]:
            for b in grouped[right]:
                if campus.bundles[a].bits & campus.bundles[b].bits:
                    common = sets[a].intersection(sets[b])
                    if common:
                        yield a, b, sorted(common)


def optimize(campus, options, deadline):
    """Decide isolated blocks by dominance. Couple every potential overlap in CP-SAT."""
    edges = list(_edges(campus, options))
    shared = {k for a,b,_ in edges for k in (a,b)}
    order = {k:sorted(ts,key=lambda t:(cost(campus,k,t),t)) for k,ts in options.items() if ts}
    safe = {k:ts[0] for k,ts in order.items() if k not in shared}
    if not shared:
        return safe, "DIRECT", [], 0
    # A valid incumbent exists from time zero, including empty closures.
    busy = defaultdict(int)
    candidate = {}
    strength = lambda k: (len(order[k]), -minutes(campus.bundles[k].ug), -minutes(campus.bundles[k].bits), k)
    for k in sorted(shared, key=strength):
        reservation = campus.bundles[k].bits
        for t in order[k]:
            if not busy[t] & reservation:
                candidate[k] = t
                busy[t] |= reservation
                break
    model = cp_model.CpModel()
    move = {(k,t):model.new_bool_var("") for k in sorted(shared) for t in order[k]}
    for k in sorted(shared):
        model.add_at_most_one([move[k,t] for t in order[k]])
    for a,b,rs in edges:
        for t in rs:
            model.add_at_most_one([move[a,t],move[b,t]])
    tiers = []
    status = "OPTIMAL"
    for j, name in enumerate(("ug", "all", "building_changes", "excess")):
        remaining = deadline-monotonic()
        if remaining <= 0:
            status = "BUDGET"
            break
        model.clear_hints()
        for (k,t), var in move.items():
            model.add_hint(var, int(candidate.get(k)==t))
        def weight(k,t):
            if j == 0:
                return minutes(campus.bundles[k].ug)
            if j == 1:
                return minutes(campus.bundles[k].bits)
            return cost(campus,k,t)[j-2]
        term = sum(weight(k,t)*var for (k,t),var in move.items())
        if type(term) is int:
            continue
        if j < 2:
            model.maximize(term)
        else:
            model.minimize(term)
        engine = cp_model.CpSolver()
        engine.parameters.max_time_in_seconds = max(.001, deadline-monotonic()-.03)
        engine.parameters.num_search_workers = 1
        engine.parameters.random_seed = SEED
        result = engine.solve(model)
        if result in (cp_model.MODEL_INVALID, cp_model.INFEASIBLE):
            raise RuntimeError("The retained feasible witness was rejected")
        stage = dict(objective=name,status=engine.status_name(result),
                     residual_bound=engine.best_objective_bound)
        if result in (cp_model.FEASIBLE,cp_model.OPTIMAL):
            found = {k:t for (k,t),var in move.items() if engine.value(var)}
            actual = value(campus, found)[j]
            if actual != engine.value(term):
                raise RuntimeError("CP-SAT objective mismatch")
            prior = value(campus, candidate)[j]
            if (actual >= prior if j < 2 else actual <= prior):
                candidate = found
            elif result == cp_model.OPTIMAL:
                raise RuntimeError("A better witness than reported optimum")
            stage["residual_value"] = actual
            if result == cp_model.OPTIMAL:
                model.add(term==actual)
        tiers.append(stage)
        if result != cp_model.OPTIMAL:
            status = "INCUMBENT"
            break
    return {**safe,**candidate}, status, tiers, len(edges)


def schedule(campus, available, event, mode):
    started = monotonic()
    opts = choices(campus,available,event,mode)
    chosen, status, stages, edges = optimize(campus,opts,started+TIME)
    return dict(mode=mode, mapping=dict(sorted(chosen.items())), status=status,
                objectives=value(campus,chosen), stages=stages, conflicts=edges,
                search_seconds=round(monotonic()-started,6))
