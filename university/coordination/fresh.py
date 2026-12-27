"""A sufficient certificate for fresh campus registrations, with joint fallback.

The input is the raw campus document. The API deliberately has no argument
for an incumbent enrollment or a prior plan. The published map contains only
room, clock and staff choices for sections. An unsuccessful test of this one
timetable says nothing about the other physical arrangements.
"""
from __future__ import annotations

from datetime import datetime, timezone
from time import monotonic

from ortools.sat.python import cp_model

from ..campus.choices import Instance
from ..campus.protocol import freeze
from ..campus.runner import environment, peak_mib
from ..campus.schema import Invalid
from . import placements
from .engine import Joint
from .fresh_audit import independent_bounds

VERSION = "coordination-fresh-1"


def _specialize(doc, start, log, deadline, max_routes):
    """Return a certificate only if complete service attains all global bounds."""
    if not doc.get("published"):
        return "NO_TEMPLATE"
    positions = {s["id"]: doc["published"].get(s["id"]) for s in doc["sections"]}
    inst = Instance(doc, fixed=positions, deadline=deadline)
    if len(inst.people) != len(doc["students"]):
        return "POPULATION_RECONCILIATION"
    if not inst.people or any(not p.get("requests") or p.get("incomplete") or
                              any(not r.get("mandatory", True) or r.get("count", 1) != 1 or
                                  len(r["courses"]) != 1 or r.get("primary", r["courses"]) != r["courses"]
                                  for r in p["requests"]) for p in inst.people.values()):
        return "NOT_FIXED_DEMAND"
    if set(doc["published"].items()) != inst.placements.keys():
        return "TEMPLATE_EXCLUDED"
    log.update(placements.diagram(inst, set(inst.placements), merge=True))
    job = Joint(inst, log, start, inst.people.keys(), set(), False, False, None, max_routes)
    bound = placements._whole_course_bound(job)
    if bound is None:
        return "NO_RESOURCE_BOUND"
    if len(inst.placements) != bound["opened"] or sum(p.seats for p in inst.placements.values()) != bound["offered"]:
        return "LOOSE_RESOURCE_BOUND"
    model = job.model
    model.add(sum(v for block in job.blocks for v in block.graph.complete) == len(inst.people))
    inst.check_time()
    engine = cp_model.CpSolver()
    engine.parameters.random_seed = log["seed"]
    engine.parameters.num_search_workers = 1
    engine.parameters.max_memory_in_mb = log["memory_mib"]
    engine.parameters.max_time_in_seconds = max(.001, deadline - monotonic())
    result = engine.solve(model)
    log["stages"].append(dict(name="published_full_service", status=engine.status_name(result),
                              seconds=engine.wall_time))
    if result == cp_model.MODEL_INVALID:
        raise Invalid(model.validate() or "Invalid tentative timetable model")
    if result == cp_model.INFEASIBLE:
        return "TEMPLATE_INFEASIBLE"
    if result not in (cp_model.FEASIBLE, cp_model.OPTIMAL):
        return "TEMPLATE_UNKNOWN"
    job.capture(engine)
    log.update(status="OPTIMAL", complete_search=True, resource_proof=bound)
    return "CERTIFIED"


def solve(doc, *, seconds=20, seed=260901, memory_mib=768, workers=1, max_routes=120000):
    if workers != 1 or seconds <= 0 or max_routes < 1:
        raise Invalid("Use a positive one-worker budget")
    if "seat_expansion" in doc or "history" in doc or "incident" in doc:
        raise Invalid("This engine handles fresh registration only")
    start = monotonic()
    half = seconds / 2
    trial = dict(mode="fair_flow", engine=VERSION, method="template", seconds=seconds,
                 workers=workers, memory_mib=memory_mib, seed=seed, status="UNKNOWN", stages=[],
                 complete_search=False, plan=None, candidate_s=None, scope="joint")
    try:
        outcome = _specialize(doc, start, trial, start + half, max_routes)
    except TimeoutError as exc:
        trial["reason"] = str(exc)
        outcome = "TEMPLATE_LIMIT"
    elapsed = monotonic() - start
    trace = dict(status=outcome, budget_s=half, elapsed_s=elapsed, reason=trial.get("reason"),
                 arcs=trial.get("flow_arcs"), stages=trial["stages"])
    if outcome == "CERTIFIED":
        trial.update(template=trace, runtime_s=elapsed, route="template", fallback_budget_s=None)
        return trial
    remaining = max(0, seconds - (monotonic() - start))
    if not remaining:
        trial.update(template=trace, runtime_s=monotonic() - start, route="none", fallback_budget_s=0,
                     limit_reason="No remaining time. Template test does not establish infeasibility.")
        return trial
    # Rebuild from the raw document, dropping only the tentative equality
    # constraints introduced above. All institutional locks stay in force.
    shift = monotonic() - start
    joint = placements.solve(doc, method="shared_academic_options", seconds=remaining, workers=1,
                             seed=seed, memory_mib=memory_mib, max_routes=max_routes)
    if joint["candidate_s"] is not None:
        joint["candidate_s"] += shift
    joint.update(template=trace, seconds=seconds, runtime_s=monotonic() - start, route="joint",
                 fallback_budget_s=remaining)
    return joint


def review(doc, m, raw):
    checked, summary, _ = placements.review(doc, m, raw, placements.Protection())
    proof = None
    if raw["route"] == "template":
        if raw["template"]["status"] != "CERTIFIED" or raw["plan"]["open"] != doc["published"]:
            raise Invalid("The fast solution does not preserve the exact tentative template")
        proof = independent_bounds(doc, raw["plan"], checked)
        if raw["resource_proof"] != dict(opened=proof["opened"], offered=proof["offered"]):
            raise Invalid("Disagreement on the unrestricted resource bounds")
    elif raw["route"] == "joint":
        if raw["template"]["status"] == "CERTIFIED" or not raw["fallback_budget_s"]:
            raise Invalid("Invalid fallback branch")
    elif raw["route"] != "none" or raw["plan"] is not None or raw["status"] != "UNKNOWN":
        raise Invalid("Invalid source of fresh timetable")
    return checked, summary, proof


def execute(doc, *, variant="development", manifest=None):
    meta = environment()
    started = datetime.now(timezone.utc).isoformat()
    start = monotonic()
    m = freeze(doc, variant=variant)
    if manifest is not None and manifest != m:
        raise Invalid("Different preregistered input")
    versioned = monotonic()
    raw = solve(doc, seed=m["seed"], **m["limits"])
    solved = monotonic()
    raw["peak_mib"] = peak_mib()
    audit, summary, proof = review(doc, m, raw)
    now = monotonic()
    return dict(manifest=m, solver=raw, audit=audit, summary=summary, proof=proof,
                started_utc=started, environment=meta, manifest_s=versioned - start,
                audit_s=now - solved, total_s=now - start, peak_mib=peak_mib())
