"""Hall sets for conditional local restoration with a shared extra-room budget."""
from __future__ import annotations

from collections import defaultdict, deque
from time import monotonic

from ortools.linear_solver import pywraplp

from .reserve_grid import DESIGN


def hall_family(simultaneous, choices):
    """Return deficient neighborhoods. Certificates need no trust in this search."""
    left = sorted(simultaneous, key=lambda i: (len(choices[i]), i))
    match = {}

    def augment(i, seen):
        for room in choices[i]:
            if room not in seen:
                seen.add(room)
                if room not in match or augment(match[room], seen):
                    match[room] = i
                    return True
        return False

    unmatched = [i for i in left if not augment(i, set())]
    if not unmatched:
        return

    def close(starts):
        reached = set(starts)
        todo = deque(starts)
        while todo:
            for room in choices[todo.popleft()]:
                v = match[room]
                if v not in reached:
                    reached.add(v)
                    todo.append(v)
        return tuple(sorted(reached))

    yield close(unmatched)
    # A small set with the same deficiency, or one that avoids repeatedly
    # charging a missed period at several different times, can be stronger.
    none = [i for i in unmatched if not choices[i]]
    if none:
        yield tuple(sorted(none))
    if len(unmatched) > 1:
        for i in unmatched:
            if choices[i]:
                yield close([i])
        for n in range(1, len(unmatched)):
            yield close(unmatched[:n])
            yield close(unmatched[n:])


def candidates(graph, groups, choices):
    unique = {}
    seen = set()
    for clique in graph.cliques:
        active = tuple(i for i in clique if i in choices)
        if not active or active in seen:
            continue
        seen.add(active)
        day, t, _ = groups[tuple(clique)]["first"]
        for ids in hall_family(active, choices):
            if ids not in unique:
                needed = len(ids) - len({k for i in ids for k in choices[i]})
                if needed > 0:
                    unique[ids] = dict(day=day, minute=t, ids=list(ids), deficit=needed)
    return list(unique.values())


def weights(cuts, affected, allowance):
    """A fractional assignment to missing records is used solely to price the cuts."""
    start = monotonic()
    if not cuts:
        return [], dict(status="NO_DEFICIT", elapsed_s=0)
    lp = pywraplp.Solver.CreateSolver("GLOP")
    seconds = DESIGN["seconds_per_lp"]
    lp.SetTimeLimit(1000 * seconds)
    z = {i: lp.NumVar(0, 1, "") for i in sorted(affected)}
    y = lp.NumVar(0, lp.infinity(), "additional")
    lp.Minimize(y)
    lp.Add(lp.Sum(z.values()) <= allowance)
    rules = [lp.Add(lp.Sum([z[i] for i in c["ids"]])+y >= c["deficit"]) for c in cuts]
    code = lp.Solve()
    unit = DESIGN["denominator_precision"]
    price = [max(0, round(r.dual_value()*unit)) for r in rules] if code == lp.OPTIMAL else []
    elapsed = monotonic() - start
    log = dict(status="OPTIMAL" if code == lp.OPTIMAL else str(code), elapsed_s=elapsed,
               within=elapsed <= seconds, generated=len(cuts))
    if not any(price) or not log["within"]:
        best = max(range(len(cuts)), key=lambda i: cuts[i]["deficit"])
        price = [unit if i == best else 0 for i in range(len(cuts))]
        log["fallback"] = True
    return [dict(c, weight=w) for c, w in zip(cuts, price, strict=True) if w], log


def objective(proof, allowance):
    """Integral bound for the search start. The verifier recomputes it separately."""
    prices = defaultdict(int)
    need, total = 0, 0
    unit = DESIGN["denominator_precision"]
    for row in proof:
        price = row["weight"]
        total += price
        need += price * row["deficit"]
        for i in row["ids"]:
            prices[i] += price
    if not total:
        return 0
    correction = sum(max(0, p - unit) for p in prices.values())
    return max(0, (need - allowance*unit - correction + total - 1)//total)
