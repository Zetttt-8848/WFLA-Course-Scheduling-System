"""Construct feasible fixed-room recoveries at a quantified, separate expansion budget."""
from __future__ import annotations

from collections import defaultdict
from time import monotonic

from ortools.sat.python import cp_model

from .reserve_cuts import candidates, weights, objective
from .reserve_grid import DESIGN
from .restore import withdrawal, local_options


def kit(number):
    return [f"hypothetical-reserve-{j:03d}" for j in range(1, number+1)]


def canonical(graph, plan, affected, real):
    """Remove empty virtual rooms and order the used ones by the capacity actually needed."""
    load = defaultdict(int)
    for i in affected:
        rid = plan[i]
        if rid is not None and rid not in real:
            load[rid] = max(load[rid], graph.items[i].seats)
    order = sorted(load, key=lambda r: (-load[r], r))
    rekey = dict(zip(order, kit(len(load)), strict=True))
    return [rekey.get(r, r) for r in plan], [load[r] for r in order]


def greedy(graph, local, affected, extra, order):
    taken = dict.fromkeys(extra, 0)
    result = local.copy()
    for i in order:
        if i not in affected or result[i] is not None:
            continue
        for k in extra:
            if not graph.adjacent[i] & taken[k]:
                result[i] = k
                taken[k] |= 1 << i
                break
    return result


def repair(graph, start, choices, extra, allow, hint):
    """All real local choices and all rooms up to the given expansion budget are in scope."""
    begin = monotonic()
    model = cp_model.CpModel()
    options = {}
    missed = []
    for i in sorted(choices):
        terms = {key: model.new_bool_var("") for key in [*choices[i], *extra]}
        options[i] = terms
        z = model.new_bool_var("")
        model.add_exactly_one([*terms.values(), z])
        missed.append(z)
        for key, value in terms.items():
            model.add_hint(value, int(key == hint[i]))
        model.add_hint(z, int(hint[i] is None))
    model.add(sum(missed) <= allow)
    for clique in graph.cliques:
        users = defaultdict(list)
        for i in clique:
            for key, var in options.get(i, {}).items():
                users[key].append(var)
        for terms in users.values():
            if len(terms) > 1:
                model.add_at_most_one(terms)
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = DESIGN["workers"]
    solver.parameters.random_seed = DESIGN["seed"]
    solver.parameters.max_memory_in_mb = DESIGN["memory_mib"]
    solver.parameters.max_time_in_seconds = DESIGN["seconds_per_cp"]
    status = solver.solve(model)
    if status == cp_model.MODEL_INVALID:
        raise ValueError(model.validate())
    log = dict(status=solver.status_name(status), elapsed_s=monotonic()-begin,
               engine_s=solver.wall_time, branches=solver.num_branches, conflicts=solver.num_conflicts,
               variables=len(model.proto.variables), constraints=len(model.proto.constraints))
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None, log
    plan = start.copy()
    for i, terms in options.items():
        plan[i] = next((r for r, var in terms.items() if solver.value(var)), None)
    return plan, log


def propose(graph, groups, rooms, original, local):
    start, affected, _ = withdrawal(rooms, original)
    if not affected or len(original) != len(graph.items):
        raise ValueError("Check registered incident group")
    real = {r["room_id"] for r in rooms}
    closed = sorted({original[i] for i in affected})
    if set(kit(len(closed))).intersection(real.union(closed)):
        raise ValueError("Virtual room ID conflict")
    choices = local_options(graph, rooms, start, affected)
    cuts = candidates(graph, groups, choices)
    # Replacing every occupied room of the closed building is a valid upper bound
    # in this counterfactual only. This remains available if all CP calls time out.
    cover, _ = canonical(graph, original, affected, real)

    def score(p):
        _, capacities = canonical(graph, p, affected, real)
        return (len(capacities), sum(p[i] is None for i in affected),
                sum(p[i] is not None and p[i] not in real for i in affected), sum(capacities))

    outputs, logs = {}, {}
    for target in DESIGN["recovery_pct"]:
        allowance = len(affected)*(100-target)//100
        proof, lp = weights(cuts, affected, allowance)
        lower = objective(proof, allowance)
        if not 0 <= lower <= len(closed):
            raise ValueError("The cut contradicts a direct replacement")
        stage = logs[str(target)] = dict(lp=lp, lower=lower, tests=[])
        for n in range(lower, len(closed)+1):
            extra = kit(n)
            test = dict(extra=n)
            stage["tests"].append(test)
            pool = {"local-"+k: greedy(graph, local, affected, extra, order)
                    for k, order in graph.orders.items()}
            if n == len(closed):
                pool["direct"] = cover
            feasible = {k: p for k, p in pool.items() if score(p)[1] <= allowance}
            if not feasible:
                hint = min(pool.values(), key=lambda p: score(p)[1:])
                plan, test["solve"] = repair(graph, start, choices, extra, allowance, hint)
                if plan is not None:
                    feasible["whole_term"] = plan
            if feasible:
                name = min(feasible, key=lambda k: score(feasible[k]))
                plan, required = canonical(graph, feasible[name], affected, real)
                test.update(name=name, attained=list(score(plan)))
                outputs[str(target)] = dict(plan=plan, required=required, proof=proof)
                break
        else:
            raise ValueError("Lost the constructive fallback")
    return outputs, logs
