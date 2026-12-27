"""Build positions and enrollments starting with offers alone.

A proposed grid may fail even when another arrangement is feasible. The
fallback uses all authorized positions and keeps every institutional lock.
"""
from __future__ import annotations

from collections import defaultdict
from copy import copy
from datetime import datetime, timezone
from itertools import combinations, product
from time import monotonic
from types import SimpleNamespace

from ortools.sat.python import cp_model

from ..campus.choices import Instance, intersect
from ..campus.protocol import digest, freeze
from ..campus.runner import environment, peak_mib
from ..campus.schema import Invalid
from ..campus.solver import _resource_constraints
from . import duty, fresh_audit, placements
from .engine import Joint
from .oracle import require

ID = "coordination-new-offerings-1"
SEED = 260902


def without_hints(doc, seed=SEED):
    """Drop only optional suggestions. A hard lock is part of the offer."""
    data = {k: v for k, v in doc.items() if k != "published"}
    rows = sorted(doc["sections"], key=lambda s: digest([seed, "section", s["id"], None]))
    data["sections"] = [dict(s, options=sorted(s["options"],
                           key=lambda o: digest([seed, "option", s["id"], o["id"]]))) for s in rows]
    return data


def _run(model, log, label, seconds):
    if seconds <= 0:
        raise TimeoutError("No time remaining for " + label)
    engine = cp_model.CpSolver()
    engine.parameters.random_seed = log["seed"]
    engine.parameters.num_search_workers = 1
    engine.parameters.max_memory_in_mb = log["memory_mib"]
    engine.parameters.max_time_in_seconds = seconds
    result = engine.solve(model)
    log["stages"].append(dict(name=label, status=engine.status_name(result), seconds=engine.wall_time,
                              allocated_s=seconds, conflicts=engine.num_conflicts, branches=engine.num_branches))
    if result == cp_model.MODEL_INVALID:
        raise Invalid(model.validate() or "Invalid grid construction model")
    return engine if result in (cp_model.OPTIMAL, cp_model.FEASIBLE) else None


def _physical(inst, log):
    """One tentative offering per class. The original resource rules stay in force."""
    model = cp_model.CpModel()
    choices = {k: model.new_bool_var("authorize") for k in inst.placements}
    _resource_constraints(model, inst, choices)
    for sid in inst.sections:
        model.add_exactly_one(choices[x.key] for x in inst.by_section[sid])
    # Co-attendance cuts apply to the full-service attempt only. They are
    # absent from the fallback, which can still complete a smaller cohort.
    unavoidable = duty.unavoidable(inst.raw, inst.people.keys(), set(inst.sections))
    pairs = set()
    for support in set(unavoidable.values()):
        pairs.update(combinations(sorted(support), 2))
    del unavoidable
    conflicts = 0
    for left, right in sorted(pairs):
        inst.check_time()
        for a, b in product(inst.by_section[left], inst.by_section[right]):
            if intersect(a.events, b.events, inst.travel):
                model.add_at_most_one(choices[a.key], choices[b.key])
                conflicts += 1
    log.update(required_pairs=len(pairs), conflicts=conflicts, physical_choices=len(choices))
    inst.check_time()
    engine = _run(model, log, "teaching_positions", min(20.0, inst.deadline - monotonic()))
    if engine is None:
        return None
    opened = {s: o for (s, o), accepted in choices.items() if engine.value(accepted)}
    require(opened.keys() == inst.sections.keys(), "Missing proposed teaching appointment")
    return opened


def _project(inst, positions):
    """Reuse already validated placements without touching either the raw offers or the first model."""
    restricted = copy(inst)
    restricted.fixed = positions.copy()
    restricted.placements = {}
    restricted.by_section = defaultdict(list)
    restricted.units = defaultdict(list)
    restricted.equivalents = {}
    for sid, oid in positions.items():
        row = inst.placements[sid, oid]
        restricted.placements[row.key] = row
        restricted.by_section[sid].append(row)
        restricted.units[row.course, row.component].append(row)
    return restricted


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
    positions = _physical(inst, log)
    if positions is None:
        return "GRID_" + log["stages"][-1]["status"]
    log["positions"] = digest(positions)
    fixed = _project(inst, positions)
    if sum(x.seats for x in fixed.placements.values()) != bound["offered"]:
        return "NOT_TIGHT"
    fixed.check_time()
    log.update(placements.diagram(fixed, set(fixed.placements), merge=True))
    job = Joint(fixed, log, start, fixed.people.keys(), set(), False, False, None, max_routes)
    job.model.add(sum(v for block in job.blocks for v in block.graph.complete) == len(fixed.people))
    fixed.check_time()
    winner = _run(job.model, log, "complete_packages", deadline - monotonic())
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
    tentative = dict(mode="fair_flow", engine=ID, method="new_offerings", seconds=seconds, seed=seed,
                     workers=workers, memory_mib=memory_mib, status="UNKNOWN", stages=[], scope="joint",
                     complete_search=False, plan=None, candidate_s=None)
    source = without_hints(doc, seed)
    try:
        decision = _attempt(source, start, tentative, start + budget, max_routes)
    except TimeoutError as exc:
        decision = "PROPOSAL_LIMIT"
        tentative["reason"] = str(exc)
    trace = dict(status=decision, elapsed_s=monotonic() - start, budget_s=budget,
                 details={k: tentative[k] for k in ("stages", "positions", "physical_choices", "conflicts",
                             "required_pairs", "reason") if k in tentative})
    if decision == "CERTIFIED":
        raw = tentative
        raw.update(route="constructed", fallback_budget_s=None)
    else:
        remaining = seconds - (monotonic() - start)
        if remaining <= 0:
            raw = tentative
            raw.update(route="none", fallback_budget_s=0, status="UNKNOWN", plan=None,
                       candidate_s=None, limit_reason="No time after tentative attempt")
        else:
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
    checked, summary, _ = placements.review(doc, manifest, raw, placements.Protection())
    certificate = None
    evidence = raw["proposal"]
    if raw["route"] == "constructed":
        require(evidence["status"] == "CERTIFIED" and
                evidence["details"]["positions"] == digest(raw["plan"]["open"]), "Uncertified grid")
        certificate = fresh_audit.independent_bounds(doc, raw["plan"], checked)
        require(raw["resource_proof"] == {k: certificate[k] for k in ("opened", "offered")},
                "Unattained resource lower bound")
    elif raw["route"] == "joint":
        require(evidence["status"] != "CERTIFIED" and raw["fallback_budget_s"] > 0 and
                raw["fallback_budget_s"] + evidence["elapsed_s"] <= raw["seconds"] + .00001,
                "Invalid fallback")
    else:
        require(raw["route"] == "none" and raw["status"] == "UNKNOWN" and raw["plan"] is None,
                "Unexpected solver route")
    return checked, summary, certificate


def execute(doc, *, variant="development", manifest=None):
    """The same public interface and output structure as fresh.execute."""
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
