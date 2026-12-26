"""Test a common sorted reserve vector. Every repaired period uses one room across its dates."""
from __future__ import annotations

from collections import defaultdict
from time import monotonic

from ortools.sat.python import cp_model

from .color_repair import patterns, decode
from .reserve_plan import canonical, kit
from .restore import withdrawal, local_options
from .fleet_bounds import DESIGN


def solve(model):
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = DESIGN["workers"]
    solver.parameters.random_seed = DESIGN["seed"]
    solver.parameters.max_memory_in_mb = DESIGN["memory_mib"]
    solver.parameters.max_time_in_seconds = DESIGN["seconds_per_stage"]
    start = monotonic()
    status = solver.solve(model)
    if status == cp_model.MODEL_INVALID:
        raise ValueError(model.validate())
    log = dict(status=solver.status_name(status), elapsed_s=monotonic()-start,
               wall_s=solver.wall_time, conflicts=solver.num_conflicts, branches=solver.num_branches,
               variables=len(model.proto.variables), constraints=len(model.proto.constraints))
    return (solver if status in (cp_model.FEASIBLE,cp_model.OPTIMAL) else None), log


def structure(graph, choices, capacities):
    sizes = {k:graph.items[k].seats for k in choices}
    eligible = {k:sum(c >= n for c in capacities) for k,n in sizes.items()}
    if list(capacities) != sorted(capacities,reverse=True) or not all(
            type(c) is int and 0 < c <= 460 for c in capacities):
        raise ValueError("Expected descending positive nominal capacity")
    return eligible, patterns(graph, choices)


def master(choices, eligible, groups, allow, *, direct=False):
    """When projected, only the count at every size threshold matters within one clique."""
    problem = cp_model.CpModel()
    dropped, extra, placement, positions = {}, {}, {}, {}
    for j,i in enumerate(sorted(choices)):
        local = placement[i] = {r:problem.new_bool_var("") for r in sorted(choices[i])}
        extra[i] = problem.new_bool_var("")
        dropped[i] = problem.new_bool_var("")
        problem.add_exactly_one([*local.values(),extra[i],dropped[i]])
        if eligible[i] == 0:
            problem.add(extra[i] == 0)
        if direct:
            # Private negative sentinel when staying local or losing placement.
            x = positions[i] = problem.new_int_var(-j-1,eligible[i]-1,"")
            problem.add(x >= 0).only_enforce_if(extra[i])
            problem.add(x == -j-1).only_enforce_if(extra[i].Not())
    problem.add(sum(dropped.values()) <= allow)
    for block in groups:
        by_room = defaultdict(list)
        for i in block:
            for room,x in placement[i].items():
                by_room[room].append(x)
        for terms in by_room.values():
            if len(terms) > 1:
                problem.add_at_most_one(terms)
        for n in sorted({eligible[i] for i in block}):
            subset = [i for i in block if eligible[i] <= n]
            if len(subset) <= n:
                continue
            problem.add(sum(extra[i] for i in subset) <= n)
            short = len(subset) - n - len({r for i in subset for r in choices[i]})
            if short > 0:
                problem.add(sum(dropped[i] for i in subset) >= short)
        if direct and len(block) > 1:
            problem.add_all_different([positions[i] for i in block])
    return problem, extra, placement, positions


def color(selected, eligible, groups):
    """Distinct positions within each clique and the same position on repeated dates."""
    if not selected:
        return {}, dict(status="EMPTY")
    model = cp_model.CpModel()
    colors = {i:model.new_int_var(0,eligible[i]-1,"") for i in sorted(selected)}
    for group in groups:
        involved = [colors[i] for i in group if i in selected]
        if len(involved) > 1:
            model.add_all_different(involved)
    solver,log = solve(model)
    if solver is None:
        return None,log
    return {i:solver.value(v) for i,v in colors.items()}, log


def search(choices, eligible, groups, allow):
    model, extra, local, _ = master(choices,eligible,groups,allow)
    logs = []
    for _ in range(8):
        solver,stats = solve(model)
        logs.append(dict(projection=stats))
        if solver is None:
            if stats["status"] == "INFEASIBLE":
                return None, logs
            break
        selected = {i for i,v in extra.items() if solver.value(v)}
        positions, logs[-1]["color"] = color(selected,eligible,groups)
        if positions is not None:
            return (solver,local,positions), logs
        if logs[-1]["color"]["status"] != "INFEASIBLE":
            break
        # Only eliminate a whole coloring obstruction, never an unknown.
        model.add(sum(extra[i] for i in selected) < len(selected))
    model,extra,local,positions = master(choices,eligible,groups,allow,direct=True)
    solver, stats = solve(model)
    logs.append(dict(direct=stats))
    if solver is None:
        return None,logs
    assignment = {i:solver.value(positions[i]) for i,v in extra.items() if solver.value(v)}
    return (solver,local,assignment), logs


def attempt(graph, rooms, original, allow, capacities):
    start, damaged, _ = withdrawal(rooms,original)
    choices = local_options(graph,rooms,start,damaged)
    eligible,groups = structure(graph,choices,capacities)
    result, logs = search(choices,eligible,groups,allow)
    if result is None:
        return None,logs
    solver,local,positions = result
    names = kit(len(capacities))
    placement = decode(solver,local,start,{i:names[j] for i,j in positions.items()})
    # Renumber all used positions by actual maximum class size. This only
    # reduces the profile and cannot change a local assignment.
    plan, sizes = canonical(graph,placement,damaged,{r["room_id"] for r in rooms})
    if len(sizes)>len(capacities) or any(n>c for n,c in zip(sizes,capacities)):
        raise ValueError("Proposed fleet does not fit")
    return plan,logs
