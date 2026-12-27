"""Build candidate teaching positions by connected resources, then verify globally.

Only a proposed list of appointments is reduced. Every class, contractual
minimum, hard lock and original student must still pass the full campus audit.
The global fallback may use all original offers.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from copy import copy
from datetime import datetime, timezone
from itertools import combinations, product
from math import ceil
from statistics import median
from time import monotonic
from types import SimpleNamespace

from ortools.sat.python import cp_model

from ..campus.choices import Instance, intersect
from ..campus.protocol import digest, freeze
from ..campus.runner import environment, peak_mib
from ..campus.solver import _resource_constraints
from . import duty, new_offerings as earlier, placements
from .engine import Joint
from .oracle import require

ID = "coordination-connected-offerings-1"
SEARCH = 20.0


def _resources(x):
    if x.room is not None:
        yield "room", x.room
    for t in x.teachers:
        yield "teacher", t


def _signature(inst, x):
    place = inst.rooms.get(x.room, {})
    return (x.seats, x.contact, x.events, x.room is None, place.get("campus"), place.get("building"),
            tuple(sorted(place.get("features", ()))))


def restrict(inst):
    """Temporarily suppress highly shared duplicates only when a local equivalent survives."""
    owners = defaultdict(set)
    for x in inst.placements.values():
        for item in _resources(x):
            owners[item].add(x.sec)
    degrees = [len(rows) for rows in owners.values()]
    threshold = max(16, ceil(8 * median(degrees))) if degrees else 16
    hubs = {key for key in owners if len(owners[key]) >= threshold}
    protected = {k for k, t in inst.teachers.items() if t.get("min_sections") or t.get("min_minutes")}
    dropped = set()
    for sid, s in inst.sections.items():
        if s.get("locked") or len(inst.by_section[sid]) < 2:
            continue
        inst.check_time()
        choices = inst.by_section[sid]
        shared = {x.key for x in choices if not hubs.isdisjoint(_resources(x))}
        alternatives = {_signature(inst, x) for x in choices if x.key not in shared}
        for x in choices:
            if x.key in shared and protected.isdisjoint(x.teachers) and _signature(inst, x) in alternatives:
                dropped.add(x.key)
    return dropped, dict(threshold=threshold, resources=len(owners),
                         shared_staff=sum(k == "teacher" for k, _ in hubs),
                         shared_rooms=sum(k == "room" for k, _ in hubs), deferred=len(dropped),
                         deferred_digest=digest(sorted(dropped)), eligible=len(inst.placements),
                         retained=len(inst.placements) - len(dropped))


def _connections(inst, omitted, compulsory):
    """Each retained teacher, room, course, pool or mandatory pair belongs to one component."""
    owners = defaultdict(list)
    parent = {s: s for s in inst.sections}
    sizes = {s: 1 for s in inst.sections}

    def root(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def merge(a, b):
        a, b = root(a), root(b)
        if a == b:
            return
        if sizes[a] < sizes[b]:
            a, b = b, a
        parent[b] = a
        sizes[a] += sizes[b]

    for sid, s in inst.sections.items():
        owners["course", s["course"]].append(sid)
        for x in inst.by_section[sid]:
            if x.key not in omitted:
                for resource in _resources(x):
                    owners[resource].append(sid)
    for pool in inst.raw.get("seat_pools", ()):
        owners["pool", pool["id"]].extend(pool["sections"])
    for nodes in owners.values():
        for s in nodes[1:]:
            merge(nodes[0], s)
    for i, j in compulsory:
        merge(i, j)
    groups = defaultdict(list)
    for s in parent:
        groups[root(s)].append(s)
    parts = sorted((sorted(v) for v in groups.values()), key=lambda g: (-len(g), digest(g)))
    histogram = Counter(map(len, parts))
    stats = dict(count=len(parts), largest=max(histogram, default=0), digest=digest(parts),
                 sizes={str(k): v for k, v in sorted(histogram.items())})
    return parts, stats


def analyze(inst):
    needs = duty.unavoidable(inst.raw, inst.people.keys(), set(inst.sections))
    pairs = sorted({pair for group in set(needs.values()) for pair in combinations(sorted(group), 2)})
    del needs
    dropped, info = restrict(inst)
    before = _connections(inst, set(), pairs)[1]
    parts, after = _connections(inst, dropped, pairs)
    info.update(before=before, after=after, mandatory_pairs=len(pairs))
    return parts, pairs, dropped, info


def _part(inst, members, omitted):
    local = copy(inst)
    local.sections = {sid: inst.sections[sid] for sid in members}
    local.courses = {s["course"]: inst.courses[s["course"]] for s in local.sections.values()}
    local.by_section = defaultdict(list)
    local.placements = {}
    local.teachers = {}
    local.rooms = {}
    for sid in members:
        for x in inst.by_section[sid]:
            if x.key in omitted:
                continue
            local.by_section[sid].append(x)
            local.placements[x.key] = x
            for t in x.teachers:
                local.teachers[t] = inst.teachers[t]
            if x.room is not None:
                local.rooms[x.room] = inst.rooms[x.room]
        require(local.by_section[sid], "A class lost every offered alternative")
    pools = []
    for p in inst.raw.get("seat_pools", ()):
        if any(s in local.sections for s in p["sections"]):
            require(all(s in local.sections for s in p["sections"]), "A pool crosses a component")
            pools.append(p)
    local.raw = dict(inst.raw, seat_pools=pools)
    return local


def propose(inst, log):
    parts, pairs, dropped, info = analyze(inst)
    info.update(attempted=0, completed=0, search_s=0, budget_s=SEARCH, exclusions=0)
    log["components"] = info
    relay = defaultdict(list)
    for a, b in pairs:
        relay[a].append(b)
    active = {}
    used_staff, used_rooms, used_courses = set(), set(), set()
    for members in parts:
        inst.check_time()
        unit = _part(inst, members, dropped)
        for tracker, resources in ((used_staff, unit.teachers), (used_rooms, unit.rooms),
                                   (used_courses, unit.courses)):
            require(tracker.isdisjoint(resources), "A physical or academic resource crosses components")
            tracker.update(resources)
        model = cp_model.CpModel()
        authorized = {key: model.new_bool_var("placement") for key in unit.placements}
        _resource_constraints(model, unit, authorized)
        for sid in members:
            model.add_exactly_one(authorized[x.key] for x in unit.by_section[sid])
            for other in relay[sid]:
                require(other in unit.sections, "A compulsory pair was separated")
                for a, b in product(unit.by_section[sid], unit.by_section[other]):
                    if intersect(a.events, b.events, unit.travel):
                        model.add_at_most_one(authorized[a.key], authorized[b.key])
                        info["exclusions"] += 1
        start = monotonic()
        remaining = min(SEARCH - info["search_s"], inst.deadline - start)
        if remaining <= 0:
            return None, "PHYSICAL_LIMIT"
        info["attempted"] += 1
        engine = earlier._run(model, log, "component", remaining)
        stage = log["stages"][-1]
        spent = max(monotonic() - start, stage["seconds"])
        stage.update(charged_s=spent, size=len(members), choices=len(authorized), sections=digest(members))
        info["search_s"] += spent
        if engine is None:
            return None, "COMPONENT_" + stage["status"]
        selected = {s: o for (s, o), v in authorized.items() if engine.value(v)}
        require(selected.keys() == unit.sections.keys(), "Missing local teaching assignment")
        active.update(selected)
        info["completed"] += 1
    require(active.keys() == inst.sections.keys(), "Incomplete combined teaching grid")
    return active, None


def _attempt(doc, start, log, deadline, max_routes):
    if "seat_expansion" in doc:
        return "JOINT_REQUIRED"
    if not doc["students"] or any(not p.get("requests") or p.get("incomplete") or
            any(not r.get("mandatory", True) or r.get("count", 1) != 1 or
                len(r["courses"]) != 1 or r.get("primary", r["courses"]) != r["courses"]
                for r in p["requests"]) for p in doc["students"]):
        return "VARIABLE_DEMAND"
    inst = Instance(doc, deadline=deadline)
    bound = placements._whole_course_bound(SimpleNamespace(inst=inst))
    if not bound or bound["opened"] != len(inst.sections):
        return "NO_FULL_GRID_CERTIFICATE"
    if any(not inst.by_section[s] for s in inst.sections):
        return "INCOMPLETE_MENU"
    positions, reason = propose(inst, log)
    if positions is None:
        return reason
    log["positions"] = digest(positions)
    fixed = earlier._project(inst, positions)
    if sum(x.seats for x in fixed.placements.values()) != bound["offered"]:
        return "NOT_TIGHT"
    fixed.check_time()
    log.update(placements.diagram(fixed, set(fixed.placements), merge=True))
    job = Joint(fixed, log, start, fixed.people.keys(), set(), False, False, None, max_routes)
    job.model.add(sum(v for block in job.blocks for v in block.graph.complete) == len(fixed.people))
    fixed.check_time()
    winner = earlier._run(job.model, log, "complete_packages", deadline - monotonic())
    if winner is None:
        return "PACKAGES_" + log["stages"][-1]["status"]
    job.capture(winner)
    require(job.log["plan"]["open"] == positions, "Unrecorded grid change")
    log.update(status="OPTIMAL", complete_search=True, resource_proof=bound)
    return "CERTIFIED"


def solve(doc, *, seconds=20, seed=260901, memory_mib=768, workers=1, max_routes=120000):
    """No incumbent timetable or registrations. Retain the complete input digest in any result."""
    require(workers == 1 and seconds > 0, "A positive single-worker budget is required")
    require("history" not in doc, "Use incident repair for an ongoing semester")
    start = monotonic()
    budget = .75 * seconds
    tentative = dict(mode="fair_flow", engine=ID, method="connected_offerings", seconds=seconds, seed=seed,
                     workers=workers, memory_mib=memory_mib, status="UNKNOWN", stages=[], scope="joint",
                     complete_search=False, plan=None, candidate_s=None)
    source = earlier.without_hints(doc, seed)
    original_hash = digest(source)
    original_options = sum(len(x["options"]) for x in source["sections"])
    try:
        decision = _attempt(source, start, tentative, start + budget, max_routes)
    except TimeoutError as exc:
        decision = "PROPOSAL_LIMIT"
        tentative["reason"] = str(exc)
    trace = dict(status=decision, elapsed_s=monotonic() - start, budget_s=budget,
                 details={k: tentative[k] for k in ("stages", "positions", "physical_choices", "conflicts",
                             "required_pairs", "reason", "components") if k in tentative})
    trace["source"] = original_hash
    trace["original_options"] = original_options
    trace["restoration"] = None
    if decision == "CERTIFIED":
        raw = tentative
        raw.update(route="constructed", fallback_budget_s=None)
    else:
        require(digest(source) == original_hash, "A provisional submodel changed authorized offers")
        remaining = seconds - (monotonic() - start)
        if remaining <= 0:
            raw = tentative
            raw.update(route="none", fallback_budget_s=0, status="UNKNOWN", plan=None,
                       candidate_s=None, limit_reason="No time after tentative attempt")
        else:
            trace["restoration"] = dict(input=original_hash, available=original_options,
                                        deferred_restored=tentative.get("components", {}).get("deferred", 0))
            shift = monotonic() - start
            raw = placements.solve(source, seconds=remaining, seed=seed, memory_mib=memory_mib,
                                   workers=workers, max_routes=max_routes)
            raw.update(route="joint", fallback_budget_s=remaining, seconds=seconds)
            if raw["candidate_s"] is not None:
                raw["candidate_s"] += shift
    if raw["plan"] is not None:
        raw["plan"]["input_hash"] = digest(doc)
    raw.update(proposal=trace, runtime_s=monotonic() - start)
    return raw


def review(doc, manifest, raw):
    trace = raw["proposal"]
    source = earlier.without_hints(doc, raw["seed"])
    require(trace["source"] == digest(source) and
            trace["original_options"] == sum(len(x["options"]) for x in source["sections"]),
            "Different authorized positions")
    graph = trace["details"].get("components")
    if graph:
        events = [s for s in trace["details"]["stages"] if s["name"] == "component"]
        require(len(events) == graph["attempted"] and graph["completed"] <= len(events) <= graph["after"]["count"],
                "Incorrect number of attempted components")
        cost = 0.0
        for stage in events:
            require(0 < stage["allocated_s"] <= SEARCH - cost + .000001 and
                    stage["charged_s"] >= stage["seconds"], "A component reset its search budget")
            cost += stage["charged_s"]
        require(abs(cost - graph["search_s"]) < .000001 and
                graph["deferred"] + graph["retained"] == graph["eligible"], "Incomplete proposal accounting")
    if raw["route"] == "constructed":
        require(graph and graph["completed"] == graph["after"]["count"] and
                trace["restoration"] is None, "Combined schedule lacks an independent component")
    if raw["route"] == "joint":
        require(trace["restoration"] == dict(input=trace["source"], available=trace["original_options"],
                                               deferred_restored=graph["deferred"] if graph else 0),
                "A deferred position was not recovered in the joint fallback")
    return earlier.review(doc, manifest, raw)


def execute(doc, *, variant="development", manifest=None):
    """Joint teaching proposals, complete enrollment and independent replay."""
    meta = environment()
    started = datetime.now(timezone.utc).isoformat()
    start = monotonic()
    m = freeze(doc, variant=variant)
    require(manifest is None or manifest == m, "Different manifest or demand")
    versioned = monotonic()
    raw = solve(doc, seed=m["seed"], **m["limits"])
    solved = monotonic()
    raw["peak_mib"] = peak_mib()
    audit, summary, proof = review(doc, m, raw)
    now = monotonic()
    return dict(manifest=m, solver=raw, audit=audit, summary=summary, proof=proof,
                started_utc=started, environment=meta, manifest_s=versioned - start,
                audit_s=now - solved, total_s=now - start, peak_mib=peak_mib())
