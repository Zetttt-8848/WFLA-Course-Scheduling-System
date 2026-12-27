"""Third, prespecified room experiment. Solve connected competitions lexicographically."""
from __future__ import annotations

from time import monotonic

from ortools.sat.python import cp_model

from .audit import require
from .calendar import minutes
from .decompose import components, reduced, seed_plan, quality
from .dual import coefficients, bound
from .move import choices, cost, value, TIME, SEED
from .relax import contests, linear


def _possible(campus, offers, proposal, all_required, fixed):
    if all_required and proposal.keys() != offers.keys():
        return False
    if fixed is not None and sum(fixed[0][k] for k in proposal) != fixed[1]:
        return False
    holds = {}
    for k, t in proposal.items():
        if t not in offers[k]:
            return False
        times = campus.bundles[k].bits
        if holds.get(t, 0) & times:
            return False
        holds[t] = holds.get(t, 0) | times
    return True


def _cost(objective, assignment):
    return sum(objective[pair] for pair in assignment.items())


def _integer(campus, offers, conflicts, costs, lower, best, deadline, all_required, fixed):
    """Use checked lower bounds as cuts. An integer proof is not assumed from the relaxation."""
    model = cp_model.CpModel()
    x = {p:model.new_bool_var("") for p in costs}
    assigned = {}
    for k in offers:
        assigned[k] = model.new_bool_var("")
        model.add(assigned[k] == sum(x[k,t] for t in offers[k]))
        if all_required:
            model.add(assigned[k] == 1)
        model.add_hint(assigned[k], int(k in best))
        for t in offers[k]:
            model.add_hint(x[k,t], int(best.get(k)==t))
    for t, members in conflicts:
        model.add_at_most_one([x[k,t] for k in members])
    if fixed is not None:
        gains, target = fixed
        model.add(sum(gains[k] * assigned[k] for k in offers) == target)
    total = sum(c * x[e] for e,c in costs.items())
    model.add(total >= lower)
    model.add(total <= _cost(costs, best))
    model.minimize(total)
    left = deadline - monotonic()
    if left <= 0:
        return best, {"status":"SKIPPED"}
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = SEED
    solver.parameters.max_time_in_seconds = left
    state = solver.solve(model)
    require(state not in (cp_model.INFEASIBLE, cp_model.MODEL_INVALID), "Lost feasible incumbent")
    result = dict(status=solver.status_name(state), reported_bound=solver.best_objective_bound)
    if state in (cp_model.FEASIBLE, cp_model.OPTIMAL):
        trial = {k:t for (k,t), var in x.items() if solver.value(var)}
        require(_possible(campus, offers, trial, all_required, fixed), "Invalid decoded solution")
        if quality(campus, trial) > quality(campus, best):
            best = trial
        require(_cost(costs, best) == solver.value(total) or state != cp_model.OPTIMAL,
                "Objective inconsistent with physical witness")
    return best, result


def _phase(campus, offers, conflicts, costs, best, deadline, *, all_required=False, fixed=None):
    def overlap(k, j):
        return bool(campus.bundles[k].bits & campus.bundles[j].bits)
    empty = dict(fees=[], price=0)
    low = bound(offers, costs, overlap, empty, all_required=all_required, fixed=fixed)
    receipt, status = empty, "UNCONTESTED"
    engine = {"status":"UNNECESSARY"}
    if low < _cost(costs, best):
        low, receipt, hint, status = linear(offers, costs, conflicts, overlap,
                                           min(deadline, monotonic() + 1.5),
                                           all_required=all_required, fixed=fixed)
        if (_possible(campus, offers, hint, all_required, fixed)
                and quality(campus, hint) > quality(campus, best)):
            best = hint
        if low < _cost(costs, best):
            best, engine = _integer(campus, offers, conflicts, costs, low, best,
                                    deadline, all_required, fixed)
    score = _cost(costs, best)
    require(low <= score, "Dual bound exceeds the witness")
    return best, dict(value=score, lower=low, pricing=status, receipt=receipt, integer=engine,
                      proved=(low == score or engine["status"] == "OPTIMAL"),
                      dual_exact=low == score)


def component(campus, offers, pairs, deadline):
    data = {k:(minutes(campus.bundles[k].ug), minutes(campus.bundles[k].bits)) for k in offers}
    prices = {(k,t):cost(campus,k,t) for k in offers for t in offers[k]}
    gains, loss = coefficients(offers, data, prices)
    conflicts = list(contests(pairs))
    best = seed_plan(campus, list(offers), offers)
    record = dict(start=min(offers), size=len(offers), cliques=len(conflicts),
                  conflicts=sum(len(p[2]) for p in pairs), coverage=None, movement=None)
    if best.keys() != offers.keys():
        costs = {(k,t):-gains[k] for k in offers for t in offers[k]}
        best, phase = _phase(campus, offers, conflicts, costs, best, deadline)
        record["coverage"] = phase
        if not phase["proved"]:
            return best, record
    full = best.keys() == offers.keys()
    fixed = None if full else (gains, sum(gains[k] for k in best))
    best, record["movement"] = _phase(campus, offers, conflicts, loss, best, deadline,
                                       all_required=full, fixed=fixed)
    return best, record


def solve(campus, options, deadline):
    active, pairs, reduction = reduced(campus, options)
    groups = components(active, pairs)
    mapping, stages, singletons = {}, [], 0
    for group in groups:
        if len(group) == 1:
            k, = group
            mapping[k] = active[k][0]
            singletons += 1
            continue
        offers = {k:active[k] for k in group}
        edges = [p for p in pairs if p[0] in offers]
        require(all(b in offers for a,b,_ in edges), "Contest crosses components")
        chosen, record = component(campus, offers, edges, deadline)
        mapping.update(chosen)
        stages.append(record)
    reduction.update(singletons=singletons, components=len(groups))
    def complete(r, flag):
        return (r["coverage"] is None or r["coverage"][flag]) and r["movement"] and r["movement"][flag]
    optimal = all(complete(r,"proved") for r in stages)
    return dict(mapping=dict(sorted(mapping.items())), stages=stages, reduction=reduction,
                conflicts=len(pairs), objectives=value(campus,mapping),
                status="DIRECT" if not pairs else "OPTIMAL" if optimal else "INCUMBENT",
                coverage_proved=all(r["coverage"] is None or r["coverage"]["proved"] for r in stages),
                certified=all(complete(r,"dual_exact") for r in stages))


def schedule(campus, available, event, mode):
    start = monotonic()
    result = solve(campus, choices(campus,available,event,mode), start + TIME - .45)
    result.update(mode=mode, search_seconds=round(monotonic() - start, 6))
    return result
