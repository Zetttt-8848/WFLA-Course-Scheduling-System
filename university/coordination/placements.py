"""One academic route may be supported by different *physical* scheduling options."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from time import monotonic

from ortools.sat.python import cp_model

from ..campus.audit import _calendar, _expand
from ..campus.choices import Instance
from ..campus.protocol import freeze
from ..campus.runner import peak_mib
from ..campus.schema import Invalid, validate
from .aggregation import _optimize, check_bounds
from .engine import Joint
from .runner import verify, provenance

VERSION = "coordination-placements-1"
METHODS = ("individual_options", "shared_academic_options")


@dataclass
class Protection:
    before: dict | None = None
    preserve: set = field(default_factory=set)
    locked: set = field(default_factory=set)
    victims: set = field(default_factory=set)
    displaced: set = field(default_factory=set)
    fixed: dict = field(default_factory=dict)
    ceiling: int | None = None


def public_protection(d, plan, review):
    if not review["valid"]:
        raise Invalid("Require an audited reference")
    served = {uid for uid, item in review["outcomes"].items() if item["complete"]}
    occupied = {uid for uid, selection in plan["assignments"].items() if selection}
    return Protection(before=plan, preserve=served, locked=occupied,
                      fixed={s["id"]: None for s in d["sections"] if s["id"] not in plan["open"]})


def incident_protection(context, plan, ceiling):
    positions = {s: opt for s, opt in plan["open"].items() if s not in context["displaced"]}
    return Protection(before=plan, preserve=set(context["intact"]), locked=set(context["intact"]),
                      victims=set(context["affected"]), displaced=set(context["displaced"]),
                      fixed=positions, ceiling=ceiling)


def _zone(rooms, name):
    return rooms[name]["building"] if name is not None else None


def _minutes(doc, a, b):
    if a == b:
        return 0
    return doc["travel"].get(a, {}).get(b)


def interactions(d, before):
    """Ordered adjacent room pairs for occupied student and faculty calendars."""
    rows = {s["id"]: s for s in d["sections"]}
    rooms = {r["id"]: r for r in d["rooms"]}
    staff = defaultdict(list)
    times, zones = {}, {}
    calendar = _calendar(d["calendar"])
    for sid, oid in before["open"].items():
        op = next(x for x in rows[sid]["options"] if x["id"] == oid)
        for teacher in op["teachers"]:
            staff[teacher].append(sid)
        schedule = d["patterns"].get(op.get("pattern"), [])
        times[sid] = list(_expand(schedule, calendar))
        zones[sid] = _zone(rooms, op.get("room"))
    sets = {tuple(sorted(s)) for s in staff.values() if len(s) >= 2}
    for assignment in before["assignments"].values():
        if assignment:
            sets.add(tuple(sorted(x for request in assignment.values() for part in request
                                  for x in part["sections"])))
    edges = set()
    for sections in sets:
        events = sorted((t, start, end, sid) for sid in sections for t, start, end in times[sid])
        for x, y in zip(events, events[1:]):
            if x[0] == y[0]:
                edges.add((x[3], y[3]))
    return [(a, b, _minutes(d, zones[a], zones[b])) for a, b in sorted(edges)]


def _eligible(inst, scope):
    """Build an extra lock layer while retaining all original physical variables."""
    eligible = set(inst.placements)
    if scope.before is None:
        return eligible
    calendar = _calendar(inst.raw["calendar"])
    dated = {name: tuple(sorted(_expand(periods, calendar)))
             for name, periods in inst.raw["patterns"].items()}
    for sid, oid in scope.before["open"].items():
        s = inst.sections[sid]
        prior = next(o for o in s["options"] if o["id"] == oid)
        for op in s["options"]:
            if (dated.get(op.get("pattern")) != dated.get(prior.get("pattern")) or
                    sid not in scope.displaced and op["teachers"] != prior["teachers"]):
                eligible.discard((sid, op["id"]))
    return eligible


def diagram(inst, permitted, *, merge):
    """Make one representative per identical section and student experience.

    Keep every room, time, staff contract, approved size, resource collision
    and reservation in the physical placement and seat model. Only the set
    of supporting literals for an academic route changes.
    """
    cells = defaultdict(list)
    for key, x in inst.placements.items():
        inst.check_time()
        if x.seats <= 0 or key not in permitted:
            continue
        room = inst.rooms.get(x.room, {})
        signature = (x.sec, x.events, x.contact, x.room is None, room.get("building"),
                     room.get("campus"), tuple(sorted(room.get("features", ()))))
        cells[signature if merge else key].append(x)
    inst.units = defaultdict(list)
    inst.equivalents = {}
    for values in cells.values():
        x = values[0]
        inst.units[x.course, x.component].append(x)
        inst.equivalents[x.key] = tuple(v.key for v in values)
    return dict(academic_options=len(cells), eligible_options=sum(map(len, cells.values())),
                largest_class=max(map(len, cells.values()), default=0))


def _guards(job, scope, permitted):
    """Keep staff duties and guard each pre-existing directed walking transition."""
    inst, model, opened = job.inst, job.model, job.opened
    for key in opened.keys() - permitted:
        model.add(opened[key] == 0)
    if scope.before is None:
        return
    for sid in scope.before["open"].keys() - scope.displaced:
        model.add(sum(opened[x.key] for x in inst.by_section[sid]) == 1)
    for a, b, previous in interactions(inst.raw, scope.before):
        inst.check_time()
        if previous is None:
            raise Invalid("Unknown prior travel")
        for x in inst.by_section[a]:
            if x.key not in permitted:
                continue
            for y in inst.by_section[b]:
                if y.key not in permitted:
                    continue
                new = _minutes(inst.raw, _zone(inst.rooms, x.room), _zone(inst.rooms, y.room))
                if new is None or new > previous:
                    model.add_at_most_one(opened[x.key], opened[y.key])


def _whole_course_bound(job):
    """Return necessary opening and seat limits for fixed complete requests."""
    inst = job.inst
    if inst.before or "seat_expansion" in inst.raw:
        return None
    for course in inst.courses.values():
        components = sorted(course["components"])
        if course.get("additional_components") or any(
                sorted(inst.sections[key]["component"] for key in row["sections"]) != components
                for row in course.get("registration_sets", ())):
            return None
    demand = Counter()
    for person in inst.people.values():
        if person.get("incomplete"):
            return None
        for r in person.get("requests", ()):
            if (len(r["courses"]) != 1 or r.get("count", 1) != 1
                    or r.get("primary", r["courses"]) != r["courses"]):
                return None
            cid = inst.alias[r["courses"][0]]
            demand.update((cid, kind) for kind in inst.courses[cid]["components"])
    largest = Counter()
    for s in inst.sections.values():
        key = s["course"], s["component"]
        for o in s["options"]:
            largest[key] = max(largest[key], o["capacity"] - s.get("occupied", 0))
    if not demand or any(largest[key] <= 0 for key in demand):
        return None
    return dict(opened=sum((num + largest[key] - 1) // largest[key] for key, num in demand.items()),
                offered=sum(demand.values()))


def _try_matching(job):
    proof = _whole_course_bound(job)
    if proof is None:
        return False
    job.inst.check_time()
    trial, inst, log = job.model.clone(), job.inst, job.log
    trial.add(sum(v for block in job.blocks for v in block.graph.complete) == len(inst.people))
    trial.add(sum(job.opened.values()) == proof["opened"])
    trial.add(sum(inst.placements[k].seats * v for k, v in job.opened.items()) == proof["offered"])
    if inst.raw.get("published"):
        for (sid, oid), v in job.opened.items():
            trial.add_hint(v, int(inst.raw["published"].get(sid) == oid))
    engine = cp_model.CpSolver()
    engine.parameters.random_seed = log["seed"]
    engine.parameters.num_search_workers = 1
    engine.parameters.max_memory_in_mb = log["memory_mib"]
    engine.parameters.max_time_in_seconds = max(.001, (inst.deadline - monotonic()) / 4)
    outcome = engine.solve(trial)
    log["stages"].append(dict(name="all_requests_at_resource_bounds",
                              status=engine.status_name(outcome), seconds=engine.wall_time))
    if outcome == cp_model.MODEL_INVALID:
        raise Invalid(trial.validate() or engine.response_stats())
    if outcome not in (cp_model.FEASIBLE, cp_model.OPTIMAL):
        return False
    job.capture(engine)
    log.update(status="OPTIMAL", complete_search=True, resource_proof=proof)
    return True


def solve(doc, *, scope=None, method="shared_academic_options", seconds=20, seed=260901,
          memory_mib=768, workers=1, max_routes=120000):
    if method not in METHODS or workers != 1:
        raise Invalid("Use a registered one-worker formulation")
    scope = scope or Protection()
    start = monotonic()
    log = dict(mode="fair_flow", engine=VERSION, method=method, seconds=seconds,
               workers=workers, memory_mib=memory_mib, seed=seed, status="UNKNOWN", stages=[],
               complete_search=False, plan=None, candidate_s=None,
               scope="restricted" if scope.before else "joint")
    try:
        inst = Instance(doc, before=scope.before, locked_people=scope.locked, fixed=scope.fixed,
                        deadline=start + seconds)
        if (scope.locked | scope.preserve | scope.victims) - inst.people.keys():
            raise Invalid("Missing protected enrollment")
        if scope.locked and (not scope.before or not scope.locked <= scope.before["assignments"].keys()):
            raise Invalid("Missing prior allocation")
        if (set(scope.fixed) | scope.displaced) - inst.sections.keys():
            raise Invalid("Missing protected section")
        permitted = _eligible(inst, scope)
        log.update(diagram(inst, permitted, merge=method == METHODS[1]))
        job = Joint(inst, log, start, scope.preserve, scope.victims, True, False,
                    scope.ceiling, max_routes)
        _guards(job, scope, permitted)
        if not _try_matching(job):
            _optimize(job, scope.victims)
    except TimeoutError as error:
        log.update(status="FEASIBLE" if log["plan"] is not None else "UNKNOWN", limit_reason=str(error))
    log["runtime_s"] = monotonic() - start
    return log


def check_commitments(d, plan, scope):
    """Use raw section IDs and dated room transitions, independently of compression."""
    prior = scope.before
    if prior is None or plan is None:
        return {}
    if plan["open"].keys() - prior["open"].keys():
        raise Invalid("Unregistered new teaching duties")
    changed, substitute, rooms_changed = [], [], []
    rooms = {r["id"]: r for r in d["rooms"]}
    calendar = _calendar(d["calendar"])
    book = {s["id"]: {o["id"]: o for o in s["options"]} for s in d["sections"]}
    for sid, old in prior["open"].items():
        option = plan["open"].get(sid)
        if option == old:
            continue
        changed.append(sid)
        if option is None:
            if sid not in scope.displaced:
                raise Invalid("Unrelated course closed")
            continue
        x, y = book[sid][old], book[sid][option]
        dates = [sorted(_expand(d["patterns"].get(o.get("pattern"), []), calendar)) for o in (x, y)]
        if dates[0] != dates[1]:
            raise Invalid("Published meeting clock changed")
        if x["teachers"] != y["teachers"]:
            if sid not in scope.displaced:
                raise Invalid("Protected faculty responsibility changed")
            substitute.append(sid)
        if x.get("room") != y.get("room"):
            rooms_changed.append(sid)
    for a, b, maximum in interactions(d, prior):
        if a not in plan["open"] or b not in plan["open"]:
            continue
        zones = [_zone(rooms, book[s][plan["open"][s]].get("room")) for s in (a, b)]
        minutes = _minutes(d, *zones)
        if minutes is None or maximum is None or minutes > maximum:
            raise Invalid("A formerly scheduled person's walk increased")
    if any(plan["assignments"][u] != prior["assignments"][u] for u in scope.locked):
        raise Invalid("Protected student registration changed")
    if any(plan["assignments"][u] and plan["assignments"][u] != prior["assignments"][u]
           for u in scope.victims):
        raise Invalid("A disrupted student changed a protected continuing section")
    return dict(placements_changed=len(changed), substitutes=len(substitute),
                rooms_changed=len(rooms_changed), protected=len(scope.preserve),
                locked=len(scope.locked), protected_lost=0)


def review(doc, manifest, raw, scope):
    checked, summary = verify(doc, manifest, raw, affected=scope.victims, before=scope.before,
                              preserve=scope.preserve, fixed=scope.fixed, locked_people=scope.locked)
    if raw.get("attained_bounds"):
        check_bounds(summary, raw["attained_bounds"])
    if raw.get("resource_proof"):
        offered, demand, largest = 0, Counter(), Counter()
        for s in doc["sections"]:
            key = s["course"], s["component"]
            for o in s["options"]:
                largest[key] = max(largest[key], o["capacity"] - s.get("occupied", 0))
            used = checked["occupancy"].get(s["id"])
            if used:
                offered += used["capacity"] - used["external"]
                demand[key] += used["assigned"]
        minimum = sum((count + largest[key] - 1) // largest[key]
                      for key, count in demand.items() if count)
        if (checked["K"] != checked["N"] or checked["required_met"] != checked["required"]
                or checked["choice_total"] != checked["first_choices"]
                or checked["open_count"] != minimum or offered != sum(demand.values())
                or raw["resource_proof"] != dict(opened=minimum, offered=offered)):
            raise Invalid("Physical lower bounds are not attained")
    protections = check_commitments(doc, raw["plan"], scope)
    return checked, summary, protections


def execute(doc, *, scope=None, variant="development", method="shared_academic_options",
            manifest=None):
    scope = scope or Protection()
    validate(doc)
    m = freeze(doc, variant=variant)
    if manifest is not None and m != manifest:
        raise Invalid("Different input from registration")
    start_utc = datetime.now(timezone.utc).isoformat()
    raw = solve(doc, scope=scope, method=method, seed=m["seed"], **m["limits"])
    raw["peak_mib"] = peak_mib()
    start = monotonic()
    checked, summary, locks = review(doc, m, raw, scope)
    return dict(manifest=m, solver=raw, audit=checked, summary=summary, commitments=locks,
                started_utc=start_utc, audit_s=monotonic() - start, environment=provenance())
