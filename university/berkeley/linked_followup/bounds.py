"""LP proposals followed by exact integer inequalities over all clock choices.

Supplied prices are untrusted. Rebuild route incidence independently, then check
the inequality for every possibility. No solver runs when replaying the archive.
"""
from __future__ import annotations

from collections import Counter
from itertools import product

from ...campus.protocol import digest
from ..econ_grid import cohort
from . import audit, calendar_check as cc
from .source import DISC, require

UNIT = 1_000_000


def columns(case, pair, mode, old, target):
    require(target in {"gain", "lex", "retained"}, "Unknown bound")
    people = cohort(case["pair_share"])
    counts = Counter((g, path) for (_, g, _), path in zip(people, old, strict=True))
    policy, gap = case["policy"], case["gap"]
    capacity = cc.checked_caps(policy)
    fixed = {k: cap for k, cap in capacity.items() if k not in DISC}
    posted = cc.posted()
    dynamic = {k: {k + "@" + str(t): (capacity[k], int(target == "lex" and posted[k] != t))
                   for t in starts} for k, starts in cc.available().items()}
    rows = []
    for (group, prior), n in counts.items():
        if not prior and target == "retained":
            continue
        before = audit.former_metrics(group, gap, policy, prior) if prior else None
        valid = []
        for label, ids, chosen, values in audit.variants(group, gap, pair, policy):
            if before and any(before[q] < values[q] for q in cc.protected(mode)):
                continue
            if target == "lex":
                risk = int(bool(prior) and values["outside_9_17"] > before["outside_9_17"])
                shifts = audit.shifted(prior, label) if prior else 0
                reward = audit.objective(case["N"], int(not prior), risk, shifts, 0)
            else:
                reward = int(target == "retained" or not prior)
            slots = tuple(k for k in ids if k not in DISC) + tuple(k + "@" + str(t) for k, t in chosen)
            valid.append((slots, reward))
        rows.append((n, bool(prior) and target != "retained", valid))
    return fixed, dynamic, rows


def suggest(fixed, dynamic, rows):
    """Dual of the fractional relaxation. The model supplies proposals only."""
    from ortools.linear_solver import pywraplp
    solver = pywraplp.Solver.CreateSolver("GLOP")
    if not solver:
        raise RuntimeError("GLOP needed for the optional price search")
    inf = solver.infinity()
    prices = {k: solver.NumVar(0, inf, "") for k in fixed}
    cost = [price * fixed[k] for k, price in prices.items()]
    for choices in dynamic.values():
        top = solver.NumVar(-inf, inf, "")
        cost.append(top)
        for key, (seats, fee) in choices.items():
            prices[key] = solver.NumVar(0, inf, "")
            solver.Add(top >= seats * prices[key] - fee)
    for n, required, routes in rows:
        z = solver.NumVar(-inf if required else 0, inf, "")
        cost.append(n * z)
        for used, reward in routes:
            solver.Add(z + sum(prices[s] for s in used) >= reward)
    solver.Minimize(sum(cost))
    solver.SetTimeLimit(20_000)
    status = solver.Solve()
    if status != pywraplp.Solver.OPTIMAL:
        return {}
    return {k: p for k, var in prices.items() if (p := round(var.solution_value() * UNIT)) > 0}


def upper(fixed, dynamic, rows, prices, exact_switches=False):
    """Each price is nonnegative. Charge a seat at most its selected capacity.

    A protected group's intercept may be negative. At fixed switches an
    impossible component choice contributes no route and can rule out a tuple.
    """
    dynamic_keys = {k for domain in dynamic.values() for k in domain}
    require(type(prices) is dict and all(type(p) is int and p > 0 for p in prices.values())
            and prices.keys() <= dynamic_keys | set(fixed), "Invalid resource price")
    anchored = sum(cap * prices.get(k, 0) for k, cap in fixed.items())
    terms = {key: cap * prices.get(key, 0) - UNIT * charge
             for domain in dynamic.values() for key, (cap, charge) in domain.items()}
    specific = []
    for count, mandatory, paths in rows:
        group = {}
        for used, reward in paths:
            r = reward * UNIT - sum(prices.get(key, 0) for key in used)
            chosen = frozenset(dynamic_keys.intersection(used)) if exact_switches else frozenset()
            group[chosen] = max(group.get(chosen, r), r)
        if not mandatory:
            group[frozenset()] = max(0, group.get(frozenset(), 0))
        if not group:
            return None
        best = max(group.values())
        if group.get(frozenset()) == best:
            anchored += count * best
        else:
            ranked = sorted(group.items(), key=lambda item: -item[1])
            specific.append((count, ranked))
    if not exact_switches:
        return (anchored + sum(max(terms[k] for k in domain) for domain in dynamic.values())) // UNIT
    limit = None
    for selection in product(*dynamic.values()):
        active = set(selection)
        score = anchored + sum(terms[k] for k in selection)
        for count, ranked in specific:
            for required, reward in ranked:
                if required <= active:
                    score += count * reward
                    break
            else:
                break
        else:
            limit = max(score, limit) if limit is not None else score
    return None if limit is None else limit // UNIT


def certify(case, pair, mode, old, score, supplied=None):
    result = {}
    targets = ("retained",) if score is None else ("gain", "lex")
    if supplied is not None:
        require(type(supplied) is dict and set(supplied) == set(targets), "Certificate coverage")
    for goal in targets:
        problem = columns(case, pair, mode, old, goal)
        prices = suggest(*problem) if supplied is None else supplied[goal]["prices"]
        coarse = upper(*problem, prices)
        require(coarse is not None, "Mandatory path missing from the bound")
        value = sum(bool(x) for x in old) if score is None else score[
            "conditional_gain" if goal == "gain" else "objective"]
        refine = coarse >= value if goal == "retained" else coarse > value
        bound = upper(*problem, prices, True) if refine else coarse
        require(bound is not None and bound <= coarse, "Invalid selection refinement")
        if score is not None:
            require(bound >= value, "Price contradicts the witness")
        result[goal] = dict(prices=prices, bound=bound, coarse=coarse, reference=value,
                            closed=(bound < value if score is None else bound == value))
    if supplied is not None:
        require(digest(result) == digest(supplied), "Changed verification claims")
    return result
