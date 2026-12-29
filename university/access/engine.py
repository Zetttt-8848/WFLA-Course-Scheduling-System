"""Allocate residual seats jointly without displacing an existing selection.

The independent checker (review) inspects the decoded allocation on the
original document. Solver variables never stand in for registrations.
"""
from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass
from math import isfinite
from time import monotonic

from ortools.sat.python import cp_model

from ..campus.choices import Instance
from ..campus.metrics import _measure
from ..campus.protocol import UNKNOWN, digest
from ..campus.runner import peak_mib
from ..campus.solver import _seats
from .review import GROUP_PRIORITIES, GUARDS, INDIVIDUAL, PRIORITIES, _compare, demand, prepare, score


@dataclass
class Option:
    award: dict
    parts: tuple
    scores: tuple
    amount: object = None


def _menu(inst, context, ids, sites, guard, remaining):
    """Enumerate complete academic bundles. One item includes every linked component."""
    uid = ids[0]
    earlier = context.base.assignments[uid]
    person = inst.people[uid]
    prior = context.base.report["outcomes"][uid]
    base = context.base.loads["student"]["people"][uid]
    risks = (*GUARDS, "peak")
    tags = uid in context.affected, person.get("graduating", False)
    # The route compiler only needs to consider enlargements. An old complete
    # roster row already met the requested count of every request group.
    scores = (int(prior["complete"]), *(int(t and prior["complete"]) for t in tags),
              prior["required_met"], int(prior["assigned"] >= 1), int(prior["assigned"] >= 2),
              int(prior["first_choices"] > 0), prior["assigned"], prior["first_choices"], *(0 for k in risks))
    yield Option(earlier, tuple(prior["sections"]), scores)
    if prior["complete"] or person.get("incomplete") or not person.get("requests"):
        return
    signatures = {r: {(e["course"], frozenset(e["sections"])) for e in entries}
                  for r, entries in earlier.items()}
    assigned = frozenset(prior["sections"])
    seen = set()
    for route in inst.routes(uid):
        remaining[0] -= 1
        if remaining[0] < 0:
            raise TimeoutError("route_limit")
        if len(route.choices) <= len(assigned):
            continue
        if not all(was <= {(e["course"], frozenset(e["sections"])) for e in route.allocation.get(key, ())}
                   for key, was in signatures.items()):
            continue
        parts = tuple(sorted(x.sec for x in route.choices))
        # A section already at its limit can never take a new enrollee in this model.
        if any(context.base.report["occupancy"][s]["assigned"] >= inst.by_section[s][0].seats
               for s in parts if s not in assigned):
            continue
        quantity = sum(map(len, route.allocation.values()))
        demand(quantity > prior["assigned"], "A section change did not add a requested course")
        signature = digest(route.allocation)
        if signature in seen:
            continue
        seen.add(signature)
        after = _measure(person, parts, context.base.report, inst.sections, sites, inst.travel, False, False)
        delta = tuple(max(0, after[k]-base[k]) for k in risks)
        if guard and any(delta[:-1]):
            continue
        results = (route.complete, *(route.complete if t else 0 for t in tags),
                   route.required, int(quantity > 0), int(quantity > 1),
                   int(route.preferred > 0), quantity, route.preferred, *(-v for v in delta))
        yield Option(route.allocation, parts, results)


def _build(doc, before, context, guard, deadline, route_limit):
    fixed = {s["id"]: before["open"].get(s["id"]) for s in doc["sections"]}
    inst = Instance(doc, fixed=fixed, before=before, deadline=deadline)
    demand(set(inst.placements) == set(before["open"].items()), "The fixed timetable cannot be reproduced")
    sites = {r["building"]: r["campus"] for r in doc["rooms"]}
    remaining = [route_limit]
    model = cp_model.CpModel()
    use = defaultdict(list)
    registers = []
    # Profiles, credentials, previous selections and affected status all
    # participate in grouping. Use individual paths for in-progress histories.
    for ids in inst.groups(expand=bool(inst.history), affected=context.affected):
        inst.check_time()
        choices = list(_menu(inst, context, ids, sites, guard, remaining))
        size = len(ids)
        for j, row in enumerate(choices):
            if len(choices) == 1:
                row.amount = size
            else:
                row.amount = model.new_int_var(0, size, "recipients")
                model.add_hint(row.amount, 0 if j else size)
            for sid in row.parts:
                use[sid].append((inst.people[ids[0]].get("tags", []), row.amount))
        if len(choices) > 1:
            model.add(sum(m.amount for m in choices) == size)
        registers.append((ids, choices))
    # Identical, audited room, time, instructor and section commitments are
    # frozen. Reimpose every section, outside, overlapping pool and reserve cap.
    _seats(model, inst, {k: 1 for k in inst.placements}, use)
    return model, registers, route_limit-remaining[0]


def _cohort_terms(model, registers, context):
    """Exact integer group floors. Never interpolate a missing group's count.

    Cohorts have identical group labels by construction. This implementation
    builds its own membership sums. The checker recomputes them from individual
    assignments, with campus.protocol.group_counts, after each optimization.
    """
    if not any(len({r.scores[0] for r in rows}) > 1 for _, rows in registers):
        return []
    total = defaultdict(int)
    completed = defaultdict(list)
    for ids, options in registers:
        p = context.people[ids[0]]
        year = str(p.get("year") or UNKNOWN)
        keys = {("year", year), ("campus", str(p.get("campus") or UNKNOWN))}
        for major in p.get("majors") or (UNKNOWN,):
            keys.update({("major", major), ("major_year", major, year)})
        for field in p.get("disciplines") or (UNKNOWN,):
            keys.add(("discipline", field))
        if ids[0] in context.affected:
            keys.add(("affected", "direct"))
        full = sum(row.amount for row in options if row.scores[0])
        for key in sorted(keys):
            total[key] += len(ids)
            completed[key].append(full)
    floors = []
    represented, threshold = [], []
    for key, n in sorted(total.items()):
        k = model.new_int_var(0, n, "group_completions")
        model.add(k == sum(completed[key]))
        rate = model.new_int_var(0, 10000, "group_floor_bp")
        model.add_division_equality(rate, 10000*k, n)
        floors.append(rate)
        for collection, minimum in ((represented, 1), (threshold, (95*n+99)//100)):
            flag = model.new_bool_var("group_cut")
            model.add(k >= minimum).only_enforce_if(flag)
            model.add(k < minimum).only_enforce_if(flag.Not())
            collection.append(flag)
    worst = model.new_int_var(0, 10000, "minimum_group_bp")
    model.add_min_equality(worst, floors)
    values = ((worst, 10000), (sum(represented), len(total)), (sum(threshold), len(total)))
    return [(name, PRIORITIES.index(name), 0, span, expr)
            for name, (expr, span) in zip(GROUP_PRIORITIES, values, strict=True)]


def _expressions(model, registers, context):
    """Translate priorities by their exact, finite per-profile minima."""
    scores = _cohort_terms(model, registers, context)
    for col, name in enumerate(INDIVIDUAL):
        parts, lower, span = [], 0, 0
        for ids, rows in registers:
            values = [row.scores[col] for row in rows]
            low, high = min(values), max(values)
            lower += len(ids)*low
            span += len(ids)*(high-low)
            parts.extend((row.scores[col]-low)*row.amount for row in rows if row.scores[col] != low)
        if span:
            scores.append((name, PRIORITIES.index(name), lower, span, sum(parts)))
    return sorted(scores, key=lambda entry: entry[1])


def _chunks(scores):
    """Mixed-radix subproblems. Higher order always dominates the entire attainable tail."""
    current, width = [], 1
    for item in scores:
        base = item[3]+1
        # A large individual dimension remains a single exact integer objective.
        # Avoid huge coefficients even when CP-SAT would accept them.
        if current and width*base > 1_000_000_000:
            yield current
            current, width = [], 1
        width *= base
        current.append(item)
    if current:
        yield current


def _encode(chunk, values=None):
    result = 0
    for _, col, low, span, expr in chunk:
        term = expr if values is None else values[col]-low
        result = result*(span+1)+term
    return result


def _decode(before, registers, solver):
    assignments = {}
    for ids, choices in registers:
        i = 0
        for opt in choices:
            count = solver.value(opt.amount) if type(opt.amount) is not int else opt.amount
            for uid in ids[i:i+count]:
                assignments[uid] = deepcopy(opt.award)
            i += count
        demand(i == len(ids), "Incomplete group allocation")
    return dict(input_hash=before["input_hash"], open=dict(before["open"]), assignments=assignments)


def extend(doc, before, *, guard=True, affected=(), variant="development", seconds=20, seed=260901,
           memory_mib=768, route_limit=200_000, detail=True):
    """Only additions are permitted. A timeout cannot count as proof of optimality.

    Every returned schedule is checked against the unchanged original document.
    On any search limit an unchanged fallback or a checked partial improvement
    is returned with a distinct flag. This never marks a formal pass.
    """
    demand(type(seconds) in (int, float) and isfinite(seconds) and 0 < seconds <= 86400,
           "Time budget must be positive")
    demand(type(guard) is bool and type(detail) is bool and type(seed) is int and 0 <= seed < 2**31 and
           type(memory_mib) is int and 1 <= memory_mib < 2**31 and
           type(route_limit) is int and 0 < route_limit <= 10_000_000, "Invalid search settings")
    start = monotonic()
    end = start + seconds
    ctx = prepare(doc, before, affected=affected, variant=variant)
    current = score(ctx, ctx.base)
    best = before
    receipt = dict(guard=guard, seed=seed, seconds=seconds, memory_mib=memory_mib, workers=1,
                   route_limit=route_limit, stages=[], inspected_routes=None, menus=None,
                   status="UNRESOLVED", search_finished=False, candidate_s=None, limit=None,
                   scope="fixed_calendar_additions", pass_95=None)

    def check():
        if monotonic() >= end:
            raise TimeoutError("wall_clock")
        high = peak_mib()
        if high is None or high > memory_mib:
            raise TimeoutError("process_memory")

    try:
        check()
        model, registers, inspected = _build(doc, before, ctx, guard, end, route_limit)
        check()
        objectives = _expressions(model, registers, ctx)
        receipt.update(inspected_routes=inspected, menus=len(registers),
                       alternatives=sum(len(rows)-1 for _, rows in registers))
        for chunk in _chunks(objectives):
            check()
            target = _encode(chunk)
            # The baseline and all retained candidates are feasible by construction.
            # Refuse a worse score even if the time budget only permits a partial search.
            model.add(target >= _encode(chunk, current))
            model.maximize(target)
            optimizer = cp_model.CpSolver()
            optimizer.parameters.num_search_workers = 1
            optimizer.parameters.random_seed = seed
            optimizer.parameters.max_memory_in_mb = memory_mib
            optimizer.parameters.max_time_in_seconds = max(.001, end - monotonic() - min(.2, .04*seconds))
            state = optimizer.solve(model)
            stage = dict(priorities=[o[0] for o in chunk], status=optimizer.status_name(state),
                         engine_s=optimizer.wall_time, branches=optimizer.num_branches,
                         conflicts=optimizer.num_conflicts)
            receipt["stages"].append(stage)
            demand(state not in (cp_model.MODEL_INVALID, cp_model.INFEASIBLE),
                   "The model failed to retain a known valid registration")
            if state not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
                raise TimeoutError("solver_unknown")
            candidate = _decode(before, registers, optimizer)
            decoded = _compare(doc, before, candidate, ctx, guard=guard, detail=False)
            values = tuple(decoded["priorities"][k] for k in PRIORITIES)
            observed = optimizer.value(target)
            demand(_encode(chunk, values) == observed, "Priority reconstruction failed")
            stage.update(value=observed, bound=optimizer.best_objective_bound)
            check()
            # Only installed priorities were optimized so far. Among exact ties
            # retain the better checked allocation under the full ordering.
            if values > current:
                best, current = candidate, values
                receipt["candidate_s"] = monotonic()-start
            demand(_encode(chunk, current) == observed, "Stored allocation fell behind")
            if state != cp_model.OPTIMAL:
                raise TimeoutError("solver_feasible_only")
            model.add(target == observed)
            model.clear_hints()
            for ids, rows in registers:
                if len(rows) > 1:
                    for row in rows:
                        model.add_hint(row.amount, optimizer.value(row.amount))
        if not objectives:
            demand(receipt["alternatives"] == 0, "Unaccounted change")
        check()
        receipt.update(search_finished=True, status="OPTIMAL")
    except TimeoutError as exc:
        receipt.update(limit=str(exc), status="FALLBACK" if best is before else "CHECKED_INCUMBENT")

    report = _compare(doc, before, best, ctx, guard=guard, detail=detail)
    demand(tuple(report["priorities"].values()) == current, "Output does not match last checked state")
    plan = deepcopy(best) if best is before else best
    receipt.update(peak_mib=peak_mib(), elapsed_s=monotonic()-start,
                   changed=(best is not before), checked=True)
    receipt["in_budget"] = (receipt["elapsed_s"] <= seconds and receipt["peak_mib"] is not None
                            and receipt["peak_mib"] <= memory_mib)
    if not receipt["in_budget"]:
        receipt.update(status="OVER_BUDGET", search_finished=False)
        receipt["limit"] = receipt["limit"] or ("wall_clock" if receipt["elapsed_s"] > seconds else "process_memory")
    return dict(plan=plan, receipt=receipt, report=report)
