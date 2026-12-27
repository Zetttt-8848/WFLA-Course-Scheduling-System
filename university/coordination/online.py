"""Indexed emergency repair for complete, fixed-package continuation rosters.

Preparation never takes an incident or a candidate repair. At disclosure,
the surviving teaching appointments, all earlier contracts and all student
packages are hard commitments. A damaged package may only be resumed intact
or withdrawn in full. The engine supports future resource outages only.
"""
from __future__ import annotations

from collections import defaultdict
from copy import copy, deepcopy
from dataclasses import dataclass
from time import monotonic

from ortools.sat.python import cp_model

from ..campus.audit import audit
from ..campus.choices import Instance
from ..campus.horizon import remaining_term
from ..campus.protocol import digest, SPEC
from ..campus.schema import Invalid
from ..campus.solver import _resource_constraints, _seats


@dataclass(frozen=True)
class Prepared:
    input_hash: str
    original_hash: str
    cutoff: str
    instance: Instance
    source: dict
    faculty: dict
    rooms: dict
    occupants: dict
    lots: tuple


def prepare(doc, plan, cutoff):
    """Build event-independent indexes for a single previously approved term."""
    verified = audit(doc, plan)
    if not verified["valid"] or verified["K"] != verified["N"] or not verified["N"]:
        raise Invalid("The online profile requires a validated fully enrolled roster")
    if "seat_expansion" in doc or "history" in doc:
        raise Invalid("Unsupported continuation or resource budget")
    snapshot = deepcopy(plan)
    residual = remaining_term(doc, snapshot, cutoff, verified)
    inst = Instance(residual, before=snapshot)
    active = residual["history"]["delivered"]
    if set(active) != set(snapshot["open"]) or any(not row["outstanding"] for row in active.values()):
        raise Invalid("Every open section must be ongoing and have dated obligations")
    faculty, rooms = defaultdict(set), defaultdict(set)
    for sid, oid in snapshot["open"].items():
        assignment = inst.placements[sid, oid]
        if not assignment.room or not assignment.events:
            raise Invalid("Expected a scheduled physical class")
        rooms[assignment.room].add(sid)
        for t in assignment.teachers:
            faculty[t].add(sid)
    grouped, occupants = defaultdict(list), defaultdict(set)
    for u, p in inst.people.items():
        sections = tuple(sorted(verified["outcomes"][u]["sections"]))
        if not sections:
            raise Invalid("Missing complete package")
        for sid in sections:
            occupants[sid].add(u)
        grouped[sections, tuple(sorted(p.get("tags", ()))),
                bool(p.get("protected") or p.get("locked_sections"))].append(u)
    lots = tuple((sections, tags, hold, ids) for (sections, tags, hold), ids in grouped.items())
    return Prepared(snapshot["input_hash"], digest(snapshot), cutoff, inst,
                    snapshot, dict(faculty), dict(rooms), dict(occupants), lots)


def disclose(ready, event):
    """Materialize only the changed input records. Original structures are read-only."""
    if (event["input_hash"] != ready.input_hash or event["original_hash"] != ready.original_hash or
            event["cutoff"] != ready.cutoff or event["new_students"] or event["minutes"] != 0 or
            event["event"] not in ("instructor_absence", "lab_closure", "building_closure",
                                   "section_cancelled", "compound") or event["level"] not in SPEC["levels"]):
        raise Invalid("Not a recognized future physical-resource event for this roster")
    inst = ready.instance
    prior = inst.raw
    instructors, rooms, sections, buildings = (set(event[key]) for key in
                                               ("teachers", "rooms", "sections", "buildings"))
    if (instructors - inst.teachers.keys() or rooms - inst.rooms.keys() or
            sections - inst.sections.keys() or buildings - {r["building"] for r in inst.rooms.values()}):
        raise Invalid("Unknown resource in emergency")
    rooms.update(r["id"] for r in inst.rooms.values() if r["building"] in buildings)
    window = dict(first=ready.cutoff, last=prior["calendar"]["last"],
                  days="MTWRFSU", start="00:00", end="24:00")

    def blocked(items, targets):
        return [dict(x, unavailable=[*x.get("unavailable", ()), window]) if x["id"] in targets
                else x for x in items]

    changed = dict(prior, scenario_id=event["event"] + "." + event["level"],
                   incident=dict(date=ready.cutoff, event_hash=digest(event), prior_plan=ready.original_hash),
                   teachers=blocked(prior["teachers"], instructors),
                   rooms=blocked(prior["rooms"], rooms),
                   sections=[dict(s, cancelled=True) if s["id"] in sections else s for s in prior["sections"]])
    displaced = sections & ready.source["open"].keys()
    for identifier in instructors:
        displaced.update(ready.faculty.get(identifier, ()))
    for identifier in rooms:
        displaced.update(ready.rooms.get(identifier, ()))
    affected = {uid for s in displaced for uid in ready.occupants.get(s, ())}
    return changed, displaced, affected, (instructors, rooms, sections)


def _views(ready, changed, displaced, unavailable):
    """Reuse the checked dated geometry, then remove disabled placements.

    Every affected room must support the original features and building.
    All clocks, section capacities and personal accessibility stay fixed.
    The remaining physical options keep their original resource IDs.
    """
    absent, closed, cancelled = unavailable
    source = ready.instance
    inst = copy(source)
    inst.raw = changed
    inst.rooms = {r["id"]: r for r in changed["rooms"]}
    inst.teachers = {t["id"]: t for t in changed["teachers"]}
    inst.sections = {s["id"]: s for s in changed["sections"]}
    inst.fixed = {s: ready.source["open"].get(s) for s in source.sections if s not in displaced}
    inst.placements, inst.by_section = {}, defaultdict(list)
    for sid, oid in ready.source["open"].items():
        if sid in cancelled:
            continue
        old = source.placements[sid, oid]
        origin = source.rooms[old.room]
        for possible in source.by_section[sid] if sid in displaced else (old,):
            if (not possible.room or possible.room in closed or set(possible.teachers) & absent or
                    possible.seats != old.seats or possible.events != old.events or
                    possible.contact != old.contact):
                continue
            site = source.rooms[possible.room]
            if (origin["campus"] != site["campus"] or origin["building"] != site["building"] or
                    not set(origin["features"]) <= set(site["features"])):
                continue
            inst.placements[possible.key] = possible
            inst.by_section[sid].append(possible)
    return inst


def _solve(ready, changed, displaced, unavailable, deadline, seed, memory_mib):
    start = monotonic()
    inst = _views(ready, changed, displaced, unavailable)
    inst.deadline = deadline
    model = cp_model.CpModel()
    opened = {key: model.new_bool_var("placement") for key in inst.placements}
    _resource_constraints(model, inst, opened)
    live = {sid: sum(opened[x.key] for x in inst.by_section[sid]) for sid in displaced}
    usage = defaultdict(list)
    interrupted = []
    for bundle, tags, hold, ids in ready.lots:
        hits = [live[s] for s in bundle if s in displaced]
        if hits:
            resume = model.new_bool_var("whole package")
            for active in hits:
                model.add(resume <= active)
            model.add(resume >= 1 - len(hits) + sum(hits))
            if hold:
                model.add(resume == 1)
            interrupted.append((ids, resume))
            assignment = resume * len(ids)
        else:
            assignment = len(ids)
        for sid in bundle:
            usage[sid].append((tags, assignment))
    _seats(model, inst, opened, usage)
    # Every affected placement necessarily changes. All others are fixed.
    # More restorations always dominate the secondary number of active classes.
    restored = sum(len(ids) * resume for ids, resume in interrupted)
    model.maximize((len(live) + 1) * restored + sum(live.values()))
    engine = cp_model.CpSolver()
    engine.parameters.num_search_workers = 1
    engine.parameters.random_seed = seed
    engine.parameters.max_memory_in_mb = memory_mib
    inst.check_time()
    engine.parameters.max_time_in_seconds = max(.001, deadline - monotonic())
    built = monotonic()
    outcome = engine.solve(model)
    searched = monotonic()
    log = dict(status=engine.status_name(outcome), build_s=built - start, search_s=searched - built,
               options=len(opened), affected_lots=len(interrupted), decode_s=0)
    if outcome == cp_model.MODEL_INVALID:
        raise Invalid(model.validate() or "Invalid emergency model")
    if outcome not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None, log
    enrollments = ready.source["assignments"].copy()
    for ids, resume in interrupted:
        if not engine.value(resume):
            for uid in ids:
                enrollments[uid] = {}
    plan = dict(input_hash=digest(changed), open={s: o for (s, o), v in opened.items() if engine.value(v)},
                assignments=enrollments)
    log["decode_s"] = monotonic() - searched
    return plan, log


def repair(ready, event, *, seconds=120, seed=260902, memory_mib=1152):
    """Return the candidate, the modified input and the first independent full audit."""
    start = monotonic()
    changed, displaced, affected, unavailable = disclose(ready, event)
    detected = monotonic()
    try:
        plan, log = _solve(ready, changed, displaced, unavailable, start + seconds, seed, memory_mib)
    except TimeoutError:
        plan = None
        log = dict(status="UNKNOWN", build_s=monotonic() - detected, search_s=0, decode_s=0)
    solved = monotonic()
    review = audit(changed, plan, affected=affected) if plan is not None else None
    end = monotonic()
    log.update(detection_s=detected - start, solver_s=solved - detected,
               audit_s=end - solved, worker_count=1, seed=seed, memory_mib=memory_mib)
    return changed, displaced, affected, plan, review, log
