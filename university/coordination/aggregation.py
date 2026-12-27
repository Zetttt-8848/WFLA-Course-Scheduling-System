"""A second opt-in joint solver with exact aggregation of repeated group profiles."""
from __future__ import annotations

from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
from time import monotonic

from ortools.sat.python import cp_model

from ..campus.choices import Instance
from ..campus.protocol import digest, freeze
from ..campus.runner import peak_mib
from ..campus.schema import Invalid
from .allocation import fairness
from .engine import First, Joint
from .projection import Projection
from .runner import provenance, verify

VERSION = "coordination-aggregation-2"


def _stage(job, model, label, objective, projection=None, conditional=False):
    """A conditional trial may only narrow the search to proved optimistic bounds."""
    job.inst.check_time()
    log = job.log
    if type(objective) is int and log["plan"] is not None and not conditional:
        log["stages"].append(dict(name=label, status="CONSTANT", value=objective))
        return "OPTIMAL", None
    model.minimize(objective)
    engine = cp_model.CpSolver()
    engine.parameters.num_search_workers = 1
    engine.parameters.random_seed = log["seed"]
    engine.parameters.max_memory_in_mb = log["memory_mib"]
    remaining = job.inst.deadline - monotonic() - min(.25, log["seconds"] * .05)
    engine.parameters.max_time_in_seconds = max(.001, remaining / (3 if conditional else 1))
    callback = None if log["plan"] is not None else First(job)
    outcome = engine.solve(model, callback)
    name = engine.status_name(outcome)
    phase = dict(name=label, status=name, seconds=engine.wall_time,
                 branches=engine.num_branches, conflicts=engine.num_conflicts)
    log["stages"].append(phase)
    if outcome == cp_model.MODEL_INVALID:
        raise Invalid(model.validate() or engine.response_stats())
    if outcome not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        if not conditional:
            if outcome == cp_model.INFEASIBLE and log["plan"] is not None:
                raise Invalid("Final optimization contradicted a previously feasible stage")
            if log["plan"] is None:
                log["status"] = name
        return name, None
    phase.update(value=engine.value(objective), bound=engine.best_objective_bound)
    if projection is not None:
        projection.capture(engine)
        log["attained_bounds"] = projection.detail
    else:
        job.capture(engine)
    if outcome == cp_model.OPTIMAL:
        model.add(objective == phase["value"])
        model.clear_hints()
        # Reuse academic choices only. Anonymous demographic count variables
        # may represent a different, equally valid permutation in a projection.
        for v in job.opened.values():
            model.add_hint(v, engine.value(v))
        for block in job.blocks:
            for v, _ in block.graph:
                model.add_hint(v, engine.value(v))
        if projection:
            for _, terms in projection.programs:
                for v, _ in terms:
                    model.add_hint(v, engine.value(v))
    return name, engine


def _optimize(job, affected):
    model, log = job.model, job.log
    k = None
    for label, obj in job.primary:
        status, engine = _stage(job, model, label, obj)
        if status != "OPTIMAL":
            return
        if k is None:
            k = sum(engine.value(v) for block in job.blocks for v in block.graph.complete)
    projection = Projection(job, affected, k)
    if projection.reason is None:
        trial = model.clone()
        objective = projection.build(trial)
        if objective is not None:
            status, _ = _stage(job, trial, "groups_below_at_bounds", objective, projection, True)
            if status == "FEASIBLE":
                return
            if status == "OPTIMAL":
                model = trial
            else:
                projection.reason = "bounds_" + status.lower()
    if projection.reason is not None:
        log["fallback"] = projection.reason
        projection = None
        for name, objective in fairness(model, job.counts, log, job.inst.check_time):
            status, _ = _stage(job, model, name, objective)
            if status != "OPTIMAL":
                return
    for name, objective in job.secondary:
        status, _ = _stage(job, model, name, objective, projection)
        if status != "OPTIMAL":
            return
    log.update(status="OPTIMAL", complete_search=True)


def solve(doc, *, mode="fair_flow", seconds=20, seed=260901, workers=1, memory_mib=768,
          before=None, fixed=None, locked_people=(), preserve=(), affected=(), expand=False,
          max_routes=120000, partial=True, change_ceiling=None, entrant_target=()):
    if mode != "fair_flow" or type(workers) is not int or workers != 1:
        raise Invalid("One worker and mode=fair_flow required")
    if change_ceiling is not None and (before is None or type(change_ceiling) is not int
                                       or change_ceiling < 0):
        raise Invalid("An incumbent and nonnegative integer edit ceiling are required")
    start = monotonic()
    keep, locked, victims = map(set, (preserve, locked_people, affected))
    entrants = set(entrant_target)
    log = dict(mode=mode, engine=VERSION, seed=seed, workers=1, seconds=seconds,
               memory_mib=memory_mib, status="UNKNOWN", complete_search=False,
               scope="restricted" if (keep or locked or fixed or not partial) else "joint",
               stages=[], plan=None, candidate_s=None, change_ceiling=change_ceiling)
    try:
        inst = Instance(doc, before=before, fixed=fixed, locked_people=locked, deadline=start + seconds)
        if ((locked | victims | keep) - inst.people.keys() or set(fixed or {}) - inst.sections.keys()
                or locked and (not before or not locked <= before["assignments"].keys())):
            raise Invalid("Unknown or invalid repair scope")
        if entrants:
            if (not before or change_ceiling is None or not doc.get("incident")
                    or entrants != inst.people.keys() - before["assignments"].keys()):
                raise Invalid("Require the entire entrant cohort")
            inst.new_entries = entrants
        job = Joint(inst, log, start, keep, victims, partial, expand, change_ceiling, max_routes)
        _optimize(job, victims)
    except TimeoutError as error:
        log.update(status="FEASIBLE" if log["plan"] is not None else "UNKNOWN",
                   limit_reason=str(error))
    log["runtime_s"] = monotonic() - start
    return log


def check_bounds(summary, proof):
    """Compare exact unrounded objectives against the independently audited roster."""
    fairness = summary["equity"]
    lower = Fraction(*fairness["largest_capped_shortfall"])
    upper = Fraction(*fairness["worst"])
    grid = proof["grid"]
    if (upper * grid // 1 != proof["best_floor"] or
            -(-lower * grid // 1) != proof["minimum_gap"] or
            fairness["capped_shortfall_sum"] != proof["minimum_capped_sum"] or
            summary["K"] != proof["K"]):
        raise Invalid("Independent group metrics disagree with projected bounds")


def execute(doc, *, mode="fair_flow", variant="development", manifest=None, seconds_left=None, **options):
    m = freeze(doc, variant=variant)
    if manifest is not None and manifest != m:
        raise Invalid("Changed registration")
    started = datetime.now(timezone.utc).isoformat()
    limits = m["limits"].copy()
    if seconds_left is not None:
        limits["seconds"] = max(0, min(seconds_left, limits["seconds"]))
    for name in ("affected", "preserve", "locked_people", "entrant_target"):
        if name in options:
            options[name] = frozenset(options[name])
    raw = solve(doc, mode=mode, seed=m["seed"], **limits, **options)
    raw["peak_mib"] = peak_mib()
    start = monotonic()
    keys = ("affected", "preserve", "locked_people", "before", "fixed")
    review, summary = verify(doc, m, raw, **{k: options[k] for k in keys if k in options})
    if "attained_bounds" in raw:
        check_bounds(summary, raw["attained_bounds"])
    package = Path(__file__).parent
    files = ("aggregation.py", "projection.py", "aggregation-protocol.json", "aggregation-bounds.md")
    meta = dict(provenance(), aggregation_sha256=digest({p: (package / p).read_text("utf8") for p in files}))
    return dict(manifest=m, solver=raw, audit=review, summary=summary, environment=meta,
                started_utc=started, audit_s=monotonic() - start)
