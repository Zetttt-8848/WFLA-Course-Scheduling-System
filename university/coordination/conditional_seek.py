"""At most one joint CP-SAT witness attempt per unresolved objective.

No solver objective, search bound or status supplies an upper certificate.
"""
from __future__ import annotations

from collections import defaultdict
from time import monotonic

from ortools.sat.python import cp_model

from ..campus.choices import Instance
from ..campus.protocol import digest
from ..campus.runner import peak_mib
from ..campus.solver import _resource_constraints, _seats
from .conditional_rights import CRITERIA
from .oracle import require


def _joint(doc, floor, members, timeout):
    inst = Instance(doc, deadline=timeout)
    require(members <= inst.people.keys(), "A group member is missing")
    model = cp_model.CpModel()
    opened = {k: model.new_bool_var("offer") for k in inst.placements}
    _resource_constraints(model, inst, opened)
    grouped = defaultdict(list)
    for u, p in sorted(inst.people.items()):
        grouped[digest([dict(p, id=""), u in members])].append(u)
    usage = defaultdict(list)
    complete, target, decode = [], [], []
    for ids in grouped.values():
        uid = ids[0]
        tags = inst.people[uid].get("tags", [])
        choices = []
        for r in inst.routes(uid):
            v = model.new_int_var(0, len(ids), "route")
            for pos in r.choices:
                model.add(v <= len(ids)*opened[pos.key])
                usage[pos.sec].append((tags, v))
            if r.complete:
                complete.append(v)
                if uid in members:
                    target.append(v)
            choices.append((v, r.allocation))
        model.add(sum(v for v, _ in choices) == len(ids))
        decode.append((ids, choices))
    _seats(model, inst, opened, usage)
    model.add(sum(complete) >= floor)
    model.maximize(sum(target))
    return model, opened, decode


def _partial(doc, floor, criterion, grid, domain, timeout):
    inst = Instance(doc, fixed={r["id"]: grid.get(r["id"]) for r in doc["sections"]}, deadline=timeout)
    model = cp_model.CpModel()
    opened = {k: model.new_constant(1) for k in inst.placements}
    require(set(opened) == set(grid.items()) and set(domain) == set(inst.people),
            "A fixed position or person changed")
    _resource_constraints(model, inst, opened)
    usage, grouped = defaultdict(list), defaultdict(list)
    complete, score, decode = [], [], []
    for uid, p in sorted(inst.people.items()):
        grouped[digest([dict(p, id=""), domain[uid]])].append(uid)
    for ids in grouped.values():
        inst.check_time()
        uid = ids[0]
        tags = inst.people[uid].get("tags", [])
        rows = []
        for r in domain[uid]:
            variable = model.new_int_var(0, len(ids), "remaining")
            for sid in r.parts:
                usage[sid].append((tags, variable))
            rows.append((variable, r.assignment()))
            score.append(variable * r.vector[CRITERIA.index(criterion)])
            if r.full:
                complete.append(variable)
        model.add(sum(v for v, _ in rows) == len(ids))
        decode.append((ids, rows))
    _seats(model, inst, opened, usage)
    model.add(sum(complete) >= floor)
    model.maximize(sum(score))
    return model, opened, decode


def solve(doc, floor, *, seconds, seed, memory_mib=768, members=None, criterion=None,
          grid=None, domain=None):
    """Return a proposal and timing receipt. Callers must independently replay the whole plan."""
    require((members is not None) != (domain is not None) and seconds >= 0
            and "seat_expansion" not in doc and not doc.get("history"),
            "Exactly one registered objective must be supplied")
    start = monotonic()
    deadline = start+seconds
    receipt = dict(seconds=seconds, workers=1, seed=seed, memory_mib=memory_mib, status="UNKNOWN",
                   solver_s=None, candidate_s=None, value=None)
    candidate = None
    try:
        if members is not None:
            model, opened, instructions = _joint(doc, floor, members, deadline)
        else:
            model, opened, instructions = _partial(doc, floor, criterion, grid, domain, deadline)
        engine = cp_model.CpSolver()
        engine.parameters.num_search_workers = 1
        engine.parameters.max_memory_in_mb = memory_mib
        engine.parameters.random_seed = seed
        remaining = deadline-monotonic()
        if remaining <= 0:
            raise TimeoutError
        engine.parameters.max_time_in_seconds = remaining
        status = engine.solve(model)
        receipt.update(status=engine.status_name(status), solver_s=engine.wall_time,
                       branches=engine.num_branches, conflicts=engine.num_conflicts)
        if status in (cp_model.FEASIBLE, cp_model.OPTIMAL):
            plan = dict(input_hash=digest(doc), assignments={},
                        open={sid: key for (sid, key), v in opened.items() if engine.value(v)})
            for cohort, rows in instructions:
                index = 0
                for v, enrollment in rows:
                    amount = engine.value(v)
                    for uid in cohort[index:index+amount]:
                        plan["assignments"][uid] = enrollment
                    index += amount
                require(index == len(cohort), "Lost or duplicated proposal")
            receipt.update(value=round(engine.objective_value), candidate_s=monotonic()-start)
            candidate = plan
    except TimeoutError:
        receipt.update(status="UNKNOWN", reason="construction_limit")
    peak = peak_mib()
    receipt.update(peak_mib=peak, runtime_s=monotonic()-start)
    receipt["eligible"] = (candidate is not None and receipt["candidate_s"] <= seconds
                            and peak is not None and 0 < peak <= memory_mib)
    return receipt, candidate
