"""Upper certificates independent of CP-SAT. GLOP suggests prices, integers prove bounds."""
from __future__ import annotations

from collections import Counter

from .econ_grid import cohort
from .econ_check import eligible
from .retime_review import rebuild, menu, damage, enc

DENOMINATOR = 100_000


def columns(case, trial, mode, baseline, goal):
    """Return (multiplicity, mandatory, [(consumed IDs, reward)]). No solver state."""
    if goal not in ("continuity", "added", "lex"):
        raise ValueError("Unknown bound")
    p, gap = case["policy"], case["gap"]
    buckets = Counter((g, a) for (_, g, _), a in zip(cohort(case["pair_share"]), baseline, strict=True))
    rows = []
    for (group, old), count in buckets.items():
        if goal == "continuity" and not old:
            continue
        original = eligible(group, gap, p)[0][old][1] if old else None
        options = []
        for key, (ids, metric) in menu(group, p, gap, trial).items():
            harmed = original is not None and damage(original, metric)
            if mode == "load_guard" and harmed:
                continue
            changes = sum(a != b for a, b in zip(key.split("+"), old.split("+"), strict=True)) if old else 0
            reward = {"continuity": 1, "added": int(not old),
                      "lex": enc(case["N"], int(not old), int(harmed), changes)}[goal]
            options.append((ids, reward))
        rows.append((count, bool(old) and goal != "continuity", options))
    return rebuild(p, trial)[1], rows


def upper(limits, rows, prices, denominator=DENOMINATOR):
    """One inequality per complete route. A required class may carry a negative intercept."""
    if (type(prices) is not dict or not prices.keys() <= limits.keys() or
            type(denominator) is not int or denominator <= 0 or
            any(type(x) is not int or x <= 0 for x in prices.values())):
        raise ValueError("Invalid resource prices")
    total = sum(limits[k]*x for k, x in prices.items())
    for count, mandatory, options in rows:
        if mandatory and not options:
            raise ValueError("No route for a required identity")
        z = max((value*denominator - sum(prices.get(k, 0) for k in ids)
                 for ids, value in options), default=0)
        total += count * (z if mandatory else max(0, z))
    return total // denominator


def suggest(limits, rows):
    from ortools.linear_solver import pywraplp
    solver = pywraplp.Solver.CreateSolver("GLOP")
    if not solver:
        raise RuntimeError("GLOP is required only to construct prices")
    inf = solver.infinity()
    prices = {k:solver.NumVar(0, inf, "") for k in limits}
    cost = [limits[k]*v for k, v in prices.items()]
    for count, mandatory, options in rows:
        z = solver.NumVar(-inf if mandatory else 0, inf, "")
        cost.append(count*z)
        for ids, value in options:
            solver.Add(z + sum(prices[k] for k in ids) >= value)
    solver.Minimize(sum(cost))
    solver.SetTimeLimit(30_000)
    if solver.Solve() != pywraplp.Solver.OPTIMAL:
        return {}
    return {k:x for k, v in prices.items() if (x := round(v.solution_value()*DENOMINATOR)) > 0}


def certify(case, trial, mode, original, score, supplied=None):
    """A failed search proves nothing. Distinguish mandatory losses and pricing gaps."""
    if supplied is not None and (type(supplied) is not dict or supplied.get("denominator") != DENOMINATOR):
        raise ValueError("Changed certificate")
    goals = ["continuity"] if score is None else ["added", "lex"]
    record = {"denominator":DENOMINATOR}
    for goal in goals:
        limits, rows = columns(case, trial, mode, original, goal)
        prices = suggest(limits, rows) if supplied is None else supplied[goal]["prices"]
        bound = upper(limits, rows, prices)
        if score is None:
            entry = dict(prices=prices, upper=bound, required=sum(bool(s) for s in original))
            entry["impossible"] = bound < entry["required"]
        else:
            value = score["objective" if goal=="lex" else "added"]
            if bound < value:
                raise ValueError("Certificate contradicts feasible witness")
            entry = dict(prices=prices, upper=bound, value=value, gap=bound-value)
        record[goal] = entry
    return record
