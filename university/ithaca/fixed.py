"""Clique-guided placement followed by conflict repair in a fixed number of slots."""
from __future__ import annotations

from heapq import heapify, heappop, heappush
from random import Random
from time import monotonic

from .coloring import require
from .dense import core


def populate(g, k, fixed):
    """Color only the k-core at first. The rest admits a guaranteed greedy extension."""
    require(type(k) is int and k >= len(fixed) > 0 and len(set(fixed)) == len(fixed), "Bad fixed set")
    kept, order = core(g,k,fixed)
    residual = set(kept)
    when = [-1] * g.nodes
    demand = [0] * k
    counts = [[0] * k for _ in range(g.nodes)]
    degree = {v:sum(u in residual for u in g.adjacent[v]) for v in kept}
    sat = [0] * g.nodes
    queue = []

    def place(v, color):
        when[v] = color
        demand[color] += g.sizes[v]
        residual.remove(v)
        for w in g.adjacent[v]:
            counts[w][color] += 1
            if w in residual:
                sat[w] += counts[w][color] == 1
                degree[w] -= 1
                heappush(queue,(-sat[w],-degree[w],-g.sizes[w],w))

    for color,v in enumerate(fixed):
        place(v,color)
    queue = [(-sat[v],-degree[v],-g.sizes[v],v) for v in residual]
    heapify(queue)
    while residual:
        neg, d, _, v = heappop(queue)
        if v not in residual or -neg != sat[v] or -d != degree[v]:
            continue
        picked = min(range(k),key=lambda t:(counts[v][t],demand[t],t))
        place(v,picked)
    require(all(when[v] >= 0 for v in kept), "Missed core class")
    return kept, order, when, demand, counts


def conflicts(g, assignment):
    return sum(assignment[v] == assignment[u] for v in range(g.nodes)
               for u in g.adjacent[v] if u < v)


def extend(g, k, when, order):
    """A peeled node has fewer than k already placed neighbors at its reinsertion."""
    result = list(when)
    occupancy = [0]*k
    for i,t in enumerate(when):
        if t >= 0:
            occupancy[t] += g.sizes[i]
    for v in reversed(order):
        blocked = {result[u] for u in g.adjacent[v] if result[u] >= 0}
        col = min((t for t in range(k) if t not in blocked),key=lambda t:(occupancy[t],t))
        result[v] = col
        occupancy[col] += g.sizes[v]
    require(min(result) >= 0, "Partial placement")
    return tuple(result)


def separate(g, k, fixed, *, move_limit=50_000, deadline=None):
    require(0 <= move_limit <= 50_000, "Move limit")
    kept, order, when, demand, counts = populate(g,k,fixed)
    # A pinned clique only names the colors. Permuting a proper coloring can
    # always place every clique vertex on its assigned label.
    pinned = set(fixed)
    movable = set(kept)-pinned
    hits = {v for v in movable if counts[v][when[v]]}
    initial = extend(g,k,when,order)
    current = sum(counts[v][when[v]] for v in kept)//2
    require(current == conflicts(g,initial), "Inconsistent conflict total")
    start = current
    best = current
    best_grid = when.copy()
    expiry = [[0]*k for _ in when]
    rng = Random(260903)
    steps = last = 0
    halt = None
    while best and steps < move_limit:
        if deadline is not None and steps % 64 == 0 and monotonic() >= deadline:
            halt = "wall"
            break
        require(hits, "No legal repair vertex")
        # First consider admissible changes. A tabu move can be used if it
        # strictly beats the best score seen in this attempt. Break score ties
        # randomly under a fixed stream. When all moves are tabu permit the best.
        pick = None
        ties = 0
        for v in sorted(hits):
            old = when[v]
            row, forbidden = counts[v], expiry[v]
            for t in range(k):
                if t == old:
                    continue
                cost = current - row[old] + row[t]
                key = (cost >= best and forbidden[t] > steps, cost)
                if pick is None or key < pick[0]:
                    pick = (key,v,t)
                    ties = 1
                elif key == pick[0]:
                    ties += 1
                    if rng.randrange(ties) == 0:
                        pick = (key,v,t)
        if pick is None:
            halt = "single_slot"
            break
        (_, new_cost), v, to = pick
        old = when[v]
        steps += 1
        expiry[v][old] = steps + 1 + rng.randrange(10) + 3*current//5
        when[v] = to
        demand[old] -= g.sizes[v]
        demand[to] += g.sizes[v]
        for u in g.adjacent[v]:
            counts[u][old] -= 1
            counts[u][to] += 1
            if u in movable:
                if counts[u][when[u]]:
                    hits.add(u)
                else:
                    hits.discard(u)
        if not counts[v][to]:
            hits.discard(v)
        current = new_cost
        if current < best:
            best, last = current, steps
            best_grid = when.copy()
    if best and not halt:
        halt = "moves"
    result = extend(g,k,best_grid,order)
    require(conflicts(g,result) == best <= start, "Best checkpoint was not retained")
    return initial, result, dict(core=len(kept), peeled=len(order), initial_edges=start, final_edges=best,
                                 moves=steps, last_improvement=last, stop=halt or "clear")
