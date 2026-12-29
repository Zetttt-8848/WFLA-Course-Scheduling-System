"""Restricted fractional coloring dual. No claim rests on an LP solver status."""
from __future__ import annotations

from math import isfinite
from time import monotonic
from ortools.linear_solver import pywraplp

from .audit import fingerprint
from .coloring import require
from .dense import core

SCALE = 1_000_000
MASTER_STEPS = 320
PER_PRICE = 2_000_000
PRICE_LIMIT = 7_000_000
FINAL_LIMIT = 1_500_000


def choose(g, anchor, kind, count):
    """Dense IDs are ephemeral indices. Never serialize support members."""
    require(kind in ("anchored", "core") and type(count) is int and
            1 <= len(set(anchor)) == len(anchor) <= count <= g.nodes, "Bad support")
    if kind == "core":
        vertices, _ = core(g, len(anchor))
        require(len(vertices) >= count, "Core too small")
        return vertices[:count]
    selected = []
    overlap = [0] * g.nodes
    for pos in range(count):
        v = anchor[pos] if pos < len(anchor) else max(g.degree_order, key=overlap.__getitem__)
        require(overlap[v] >= 0, "Repeat")
        selected.append(v)
        overlap[v] = -g.nodes-1
        for w in g.adjacent[v]:
            overlap[w] += 1
    return tuple(selected)


def masks(g, ids):
    index = {v:i for i,v in enumerate(ids)}
    require(len(index) == len(ids) > 0 and all(type(v) is int and 0 <= v < g.nodes for v in ids),
            "Invalid induced support")
    return tuple(sum(1 << index[w] for w in g.adjacent[v] if w in index) for v in ids)


def members(live):
    while live:
        x = live & -live
        live ^= x
        yield x.bit_length()-1


def validate(adj, prices):
    n = len(prices)
    require(0 < len(adj) == n <= 144 and all(type(x) is int and x >= 0 for x in prices),
            "Invalid price or support")
    for i, row in enumerate(adj):
        require(type(row) is int and 0 <= row < 1 << n and not row >> i & 1
                and all(adj[v] >> i & 1 for v in members(row)), "Graph not simple undirected")


def check_set(adj, group):
    require(type(group) is int and 0 < group < 1 << len(adj)
            and all(not adj[v] & group for v in members(group)), "Not a stable set")


def greedy_sets(adj, prices):
    """Grow maximal stable sets from each positive seed. These are LP constraints."""
    order = sorted((i for i,p in enumerate(prices) if p),
                   key=lambda i:(-prices[i],adj[i].bit_count(),i))
    for seed in order:
        group = 1 << seed
        blocked = adj[seed] | group
        for i in order:
            bit = 1 << i
            if not blocked & bit:
                group |= bit
                blocked |= adj[i] | bit
        yield group


def prefixes(adj, prices, live):
    """Partition into conflict cliques. Sum of clique maxima bounds each prefix."""
    result, upper = [], 0
    while live:
        eligible = live
        largest = 0
        while eligible:
            v = (eligible & -eligible).bit_length()-1
            bit = 1 << v
            largest = max(largest,prices[v])
            live ^= bit
            eligible &= adj[v]
            result.append((v,upper+largest))
        upper += largest
    return result


def price(adj, prices, limit, *, deadline=None, initial=0):
    """First exact/bounded MWIS oracle. Upper bounds include all unvisited siblings."""
    validate(adj,prices)
    require(type(limit) is int and 0 <= limit <= PER_PRICE,"Pricing limit")
    if initial:
        check_set(adj,initial)
    best = sum(prices[i] for i in members(initial))
    winner = initial
    used = 0
    stop = None

    def visit(live, fixed, value):
        nonlocal used, stop, best, winner
        if value > best:
            winner, best = fixed, value
        if not live:
            return value
        bound = value
        path = prefixes(adj,prices,live)
        # Count one expanded partial independent set, including the root.
        if used >= limit or (deadline is not None and used % 128 == 0 and monotonic() >= deadline):
            stop = stop or ("nodes" if used >= limit else "wall")
            return value + path[-1][1]
        used += 1
        for v, upper in reversed(path):
            bound_here = upper+value
            if stop or bound_here <= best:
                return max(bound,bound_here)
            bit = 1 << v
            live ^= bit
            branch = visit(live & ~adj[v],fixed|bit,value+prices[v])
            bound = max(bound,branch)
        return bound

    positive = sum(1 << i for i,w in enumerate(prices) if w)
    ceiling = visit(positive,0,0)
    require(ceiling >= best and (stop or ceiling == best), "Lost pricing branch")
    if winner:
        check_set(adj,winner)
    return winner,dict(lower=best, upper=ceiling, nodes=used, stop=stop, exact=best==ceiling)


def integer_ratios(values):
    """Scale binary LP values exactly for separation, independently of final rounding."""
    require(all(isfinite(v) and -1e-7 <= v <= 1+1e-7 for v in values), "Invalid LP weight")
    ratios = [max(0.,min(1.,v)).as_integer_ratio() for v in values]
    unit = max(b for _,b in ratios)
    return tuple(a*(unit//b) for a,b in ratios), unit


def rounded(prices, unit):
    # Round half upward, including exact boundary ties.
    return tuple((2*w*SCALE+unit)//(2*unit) for w in prices)


def restricted(adj, *, rounds=MASTER_STEPS, limit=PRICE_LIMIT, deadline=None, replay=None):
    """Generate stable-set constraints. Only the externally checked integer vector is evidence."""
    n = len(adj)
    validate(adj,[1]*n)
    require(type(rounds) is int and 1 <= rounds <= MASTER_STEPS
            and type(limit) is int and 0 <= limit <= PRICE_LIMIT, "Master cutoffs")
    solver = pywraplp.Solver.CreateSolver("GLOP")
    require(solver is not None and solver.SetSolverSpecificParametersAsString(
        "num_omp_threads: 1\nrandom_seed: 260904\nuse_dual_simplex: true\n"), "Missing GLOP")
    var = [solver.NumVar(0,solver.infinity(),"") for i in range(n)]
    obj = solver.Objective()
    for x in var:
        obj.SetCoefficient(x,1)
    obj.SetMaximization()
    cuts = set()

    def add(group):
        if group not in cuts:
            check_set(adj,group)
            row = solver.RowConstraint(-solver.infinity(),1,"")
            for v in members(group):
                row.SetCoefficient(var[v],1.)
            cuts.add(group)

    for i in range(n):
        add(1 << i)
    for group in greedy_sets(adj,[1]*n):
        add(group)
    initial = len(cuts)
    trace = []
    nodes = 0
    current = None
    reason = "rounds"
    max_visit = 0
    last_solve = None
    for step in range(rounds):
        if replay and replay["stop"]=="wall" and step==replay["rounds"]:
            reason = "wall"
            break
        if deadline is not None and monotonic() >= deadline:
            reason = "wall"
            break
        status = solver.Solve()
        last_solve = status
        if status != pywraplp.Solver.OPTIMAL:
            reason = "master_unresolved"
            break
        raw,unit = integer_ratios([x.solution_value() for x in var])
        current = rounded(raw,unit)
        candidates = set(greedy_sets(adj,raw))
        require(candidates and sum(current)>0,"No positive weights")
        def gain(group):
            return sum(raw[i] for i in members(group))
        first = max(candidates, key=lambda group:(gain(group),-group))
        allowance = min(PER_PRICE,limit-nodes)
        repeat_end = replay and replay["stop"]=="pricing_wall" and step==replay["rounds"]-1
        if repeat_end:
            allowance = replay["last_nodes"]
        group, result = price(adj,raw,allowance,deadline=deadline,initial=first)
        if repeat_end:
            require(result["nodes"]==allowance and result["stop"]=="nodes","Pricing stop drift")
            result["stop"]="wall"
        candidates.add(group)
        nodes += result["nodes"]
        max_visit = max(max_visit,result["nodes"])
        before = len(cuts)
        for candidate in sorted(candidates):
            if (gain(candidate)-unit)*1_000_000_000 > unit:
                add(candidate)
        trace.append([step, len(cuts), sum(current), fingerprint(current), result])
        if result["stop"]:
            reason = "pricing_"+result["stop"]
            break
        if len(cuts)==before:
            reason = "no_found_violation" if (result["upper"]-unit)*1_000_000_000<=unit else "stalled"
            break
        if nodes>=limit:
            reason = "nodes"
            break
    require(current is not None and trace, "Missing prospective weights")
    return current,dict(solver=solver.SolverVersion(),status=last_solve,stop=reason,rounds=len(trace),
                        initial_rows=initial, final_rows=len(cuts), nodes=nodes, max_visit=max_visit,
                        last_nodes=trace[-1][-1]["nodes"], trace=fingerprint(trace))
