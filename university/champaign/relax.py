"""Clique cover and LP price proposals for one independent room-choice component."""
from __future__ import annotations

from collections import defaultdict
from itertools import combinations
from time import monotonic

from ortools.linear_solver import pywraplp

from .audit import require
from .dual import DENOMINATOR, bound


def contests(pairs):
    """Cover every conflicting pair using only verified pairwise cliques.

    The largest-first greedy cover can omit redundant cliques. It may never
    omit an edge. Even blocks meeting on several dates need only one room.
    """
    by_room = defaultdict(lambda: defaultdict(set))
    for a,b,shared in pairs:
        for t in shared:
            by_room[t][a].add(b)
            by_room[t][b].add(a)
    for t in sorted(by_room):
        friends = by_room[t]
        left = {(a,b) for a in friends for b in friends[a] if a < b}
        order = sorted(left, key=lambda e:(-min(len(friends[e[0]]), len(friends[e[1]])), e))
        for a,b in order:
            if (a,b) not in left:
                continue
            group = {a,b}
            options = friends[a] & friends[b]
            while options:
                key = min(options, key=lambda c:(-len(friends[c] & options), c))
                group.add(key)
                options.intersection_update(friends[key])
            chosen = sorted(group)
            left.difference_update(combinations(chosen, 2))
            yield t, chosen
        require(not left, "Incomplete contention graph")


def linear(offers, objective, conflicts, simultaneous, deadline, *, all_required=False, fixed=None):
    """Return a checked lower bound and a suggestion. Never trust floating optimality."""
    empty = dict(fees=[], price=0)
    weak = bound(offers, objective, simultaneous, empty, all_required=all_required, fixed=fixed)
    if monotonic() >= deadline:
        return weak, empty, {}, "SKIPPED"
    engine = pywraplp.Solver.CreateSolver("GLOP")
    require(engine is not None, "GLOP unavailable")
    infinity = engine.infinity()
    x = {edge:engine.NumVar(0.0, infinity, "") for edge in objective}
    for k in offers:
        r = engine.RowConstraint(1 if all_required else 0, 1, "")
        for t in offers[k]:
            r.SetCoefficient(x[k,t], 1)
    rows = []
    for t, members in conflicts:
        r = engine.RowConstraint(-infinity, 1, "")
        for k in members:
            r.SetCoefficient(x[k,t], 1)
        rows.append(r)
    exact = None
    if fixed is not None:
        gains, required = fixed
        exact = engine.RowConstraint(required, required, "")
        for (k,_), item in x.items():
            exact.SetCoefficient(item, gains[k])
    obj = engine.Objective()
    # Taking away a constant for each mandatory choice improves conditioning.
    offsets = {k:min(objective[k,t] for t in a) for k,a in offers.items()} if all_required else {}
    for (k,t), item in x.items():
        obj.SetCoefficient(item, objective[k,t] - offsets.get(k, 0))
    obj.SetMinimization()
    ms = int(1000 * (deadline - monotonic()))
    if ms <= 0:
        return weak, empty, {}, "SKIPPED"
    engine.SetTimeLimit(ms)
    status = engine.Solve()
    if status != pywraplp.Solver.OPTIMAL:
        return weak, empty, {}, "NO_PRICES"
    receipt = dict(fees=[], price=round(DENOMINATOR*exact.dual_value()) if exact is not None else 0)
    for (t, members), row in zip(conflicts, rows, strict=True):
        tax = round(-DENOMINATOR * row.dual_value())
        if tax > 0:
            receipt["fees"].append([t, members, tax])
    best = bound(offers, objective, simultaneous, receipt, all_required=all_required, fixed=fixed)
    if best < weak:
        receipt, best = empty, weak
    # Do not round unrelated values. A partial suggestion may only be used as a hint.
    hint = {}
    for (k,t), item in x.items():
        if item.solution_value() > .5:
            hint[k] = t
    return best, receipt, hint, "PRICED"
