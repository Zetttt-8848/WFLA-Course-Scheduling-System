"""Construct checkable conflict cliques. No enrollment records or class labels leave memory."""
from __future__ import annotations

from time import monotonic

from .coloring import clique, require


def core(g, k, keep=()):
    """Repeatedly remove nodes with degree less than k, except for fixed vertices."""
    fixed = set(keep)
    deg = list(map(len,g.adjacent))
    work = [v for v in range(g.nodes) if deg[v] < k and v not in fixed]
    order = []
    while work:
        u = work.pop()
        if deg[u] < 0:
            continue
        deg[u] = -1
        order.append(u)
        for x in g.adjacent[u]:
            if deg[x] >= 0:
                deg[x] -= 1
                if deg[x] == k-1 and x not in fixed:
                    work.append(x)
    vertices = tuple(sorted((v for v in range(g.nodes) if deg[v] >= 0), key=lambda v:(-deg[v],v)))
    require(len(order) + len(vertices) == g.nodes, "Wrong induced subgraph")
    return vertices, order


def coloring_bound(candidates, masks):
    """Return independent color groups in increasing color order.

    A contiguous prefix ending at color i contains at most i members of
    any clique. Exploring in reverse makes the prefix the set still live.
    """
    sequence, count = [], 0
    while candidates:
        count += 1
        allowed = candidates
        while allowed:
            bit = allowed & -allowed
            j = bit.bit_length()-1
            sequence.append((j, count))
            candidates ^= bit
            allowed &= ~(masks[j] | bit)
    return sequence


def find(g, *, branch_limit=3_000_000, deadline=None):
    """Bounded search. Only an externally audited clique becomes a lower certificate."""
    require(type(branch_limit) is int and 0 <= branch_limit <= 3_000_000, "Bad branch limit")
    degree = clique(g, "degree")
    size = clique(g, "enrollment")
    best = max((degree,size), key=len)
    vertices, _ = core(g,len(best))
    rank = {v:i for i,v in enumerate(vertices)}
    allowed = [sum(1 << rank[w] for w in g.adjacent[v] if w in rank) for v in vertices]
    expanded = 0
    halt = None

    def visit(path, live):
        nonlocal best, expanded, halt
        if len(path) + live.bit_count() <= len(best):
            return
        for member, color in reversed(coloring_bound(live,allowed)):
            if len(path) + color <= len(best):
                return
            if expanded >= branch_limit:
                halt = "branches"
                return
            if deadline is not None and expanded % 256 == 0 and monotonic() >= deadline:
                halt = "wall"
                return
            expanded += 1
            take = path + (vertices[member],)
            if len(take) > len(best):
                best = take
            child = live & allowed[member]
            if child:
                visit(take,child)
                if halt is not None:
                    return
            live ^= 1 << member

    visit((),(1 << len(vertices))-1)
    return best, dict(seed_degree=len(degree), seed_enrollment=len(size), core=len(vertices),
                      expanded=expanded, cutoff=halt, exhausted=halt is None)
