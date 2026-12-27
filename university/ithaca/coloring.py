"""Deterministic course projections. This module never writes node or person data."""
from __future__ import annotations
from dataclasses import dataclass
from itertools import combinations
from heapq import heapify, heappop, heappush

FREE = ("source", "degree", "smallest_last", "saturation")
FIXED = ("greedy", "pairs", "people")


def require(test, message):
    if not test:
        raise ValueError(message)


@dataclass(frozen=True, slots=True, repr=False)
class Graph:
    baskets: tuple
    levels: tuple
    audience: tuple
    adjacent: tuple
    degree_order: tuple
    sizes: tuple

    @property
    def nodes(self):
        return len(self.adjacent)


def build(rows, levels, scope):
    """Densify retained nodes by the order of their first appearance in the full input."""
    require(scope in ("joint", "bracket"), "Unknown scope")
    picked = [(r, f) for r, f in zip(rows, levels, strict=True) if scope == "joint" or f == "0"]
    require(picked and all(f in ("0", "1") and len(r) and len(set(r)) == len(r)
                           and all(type(v) is int and v >= 0 for v in r) for r, f in picked),
            "Expected nonempty, distinct enrollment incidences")
    ids = sorted({v for r, _ in picked for v in r})
    mapping = {v: i for i, v in enumerate(ids)}
    groups = tuple(tuple(mapping[v] for v in r) for r, _ in picked)
    bucket = [[] for _ in ids]
    linked = [set() for _ in ids]
    for i, r in enumerate(groups):
        for v in r:
            bucket[v].append(i)
        for a, b in combinations(r, 2):
            linked[a].add(b)
            linked[b].add(a)
    order = tuple(sorted(range(len(ids)), key=lambda v: (-len(linked[v]), v)))
    return Graph(groups, tuple(f for _, f in picked), tuple(map(tuple, bucket)),
                 tuple(tuple(sorted(x)) for x in linked), order, tuple(map(len, bucket)))


def peel(g):
    degrees = list(map(len, g.adjacent))
    queue = [(x, v) for v, x in enumerate(degrees)]
    heapify(queue)
    order = []
    while queue:
        d, v = heappop(queue)
        if degrees[v] != d:
            continue
        degrees[v] = -1
        order.append(v)
        for other in g.adjacent[v]:
            if degrees[other] >= 0:
                degrees[other] -= 1
                heappush(queue, (degrees[other], other))
    require(len(order) == g.nodes, "Incomplete removal order")
    return reversed(order)


def first_available(mask):
    return (mask ^ (mask+1)).bit_length() - 1


def unrestricted(g, method):
    require(method in FREE, "Bad order")
    colors = [-1] * g.nodes
    if method == "saturation":
        used = [0] * g.nodes
        queue = [(0, -len(g.adjacent[v]), v) for v in range(g.nodes)]
        heapify(queue)
        while queue:
            sat, _, v = heappop(queue)
            if colors[v] >= 0 or -sat != used[v].bit_count():
                continue
            color = first_available(used[v])
            colors[v] = color
            bit = 1 << color
            for u in g.adjacent[v]:
                if colors[u] < 0 and not used[u] & bit:
                    used[u] |= bit
                    heappush(queue, (-used[u].bit_count(), -len(g.adjacent[u]), u))
    else:
        order = (peel(g) if method == "smallest_last" else g.degree_order
                 if method == "degree" else range(g.nodes))
        for v in order:
            mask = 0
            for other in g.adjacent[v]:
                if colors[other] >= 0:
                    mask |= 1 << colors[other]
            colors[v] = first_available(mask)
    require(min(colors) >= 0, "Uncolored class")
    return tuple(colors)


def clique(g, mode):
    """Try each seed, intersect remaining neighbors, choose the earliest eligible member."""
    require(mode in ("degree", "enrollment"), "Unknown clique rule")
    order = (g.degree_order if mode == "degree" else
             sorted(range(g.nodes), key=lambda v: (-g.sizes[v], v)))
    rank = {v: i for i, v in enumerate(order)}
    bits = [sum(1 << rank[w] for w in g.adjacent[v]) for v in order]
    best = ()
    for i, seed in enumerate(order):
        can = bits[i]
        group = [seed]
        while can and len(group) + can.bit_count() > len(best):
            k = (can & -can).bit_length() - 1
            group.append(order[k])
            can &= bits[k]
        if len(group) > len(best):
            best = tuple(group)
    return best


def greedy(g, limit):
    require(type(limit) is int and limit > 0, "Slot count must be positive")
    when = [-1] * g.nodes
    load = [0] * limit
    hist = [{} for _ in g.baskets]
    for v in g.degree_order:
        costs = [0] * limit
        for i in g.audience[v]:
            for slot, weight in hist[i].items():
                costs[slot] += weight
        # With a positive class size, the least-loaded tied slot minimizes both
        # peak and squared occupancy. Break remaining ties by slot number.
        slot = min(range(limit), key=lambda t: (costs[t], load[t], t))
        when[v] = slot
        load[slot] += g.sizes[v]
        for i in g.audience[v]:
            h = hist[i]
            h[slot] = h.get(slot, 0) + 1
    return tuple(when)


def improve(g, initial, limit, method, steps=16):
    """Compare all destinations by exact changes to the two clash objectives.

    Removing one class from a person's slot eliminates its other occupants'
    pair collisions with the class. An individual newly contributes a conflict
    at the destination only when all remaining classes were clash-free.
    """
    require(method in ("people", "pairs") and type(steps) is int and 1 <= steps <= 16,
            "Unknown coordinate descent")
    require(len(initial) == g.nodes and all(type(t) is int and 0 <= t < limit for t in initial),
            "Invalid starting timetable")
    people_first = method == "people"
    colors = list(initial)
    load = [0] * limit
    hist = [{} for _ in g.baskets]
    bad = [0] * len(hist)
    for v, slot in enumerate(colors):
        load[slot] += g.sizes[v]
        for i in g.audience[v]:
            h = hist[i]
            count = h.get(slot, 0)
            bad[i] += count
            h[slot] = count+1

    def metrics(moves):
        return dict(changes=moves, people=sum(n > 0 for n in bad), weighted=sum(bad),
                    peak=max(load), dispersion=sum(n*n for n in load))

    progress = [metrics(0)]
    for step in range(steps):
        changes = 0
        for v in (reversed(g.degree_order) if step % 2 else g.degree_order):
            old = colors[v]
            size = g.sizes[v]
            load[old] -= size
            pairs = [0] * limit
            people = [0] * limit
            for i in g.audience[v]:
                h = hist[i]
                count = h[old] - 1
                bad[i] -= count
                if count:
                    h[old] = count
                else:
                    del h[old]
                intact = bad[i] == 0
                for slot, n in h.items():
                    pairs[slot] += n
                    if intact:
                        people[slot] += 1
            # With v removed, the lower destination load cannot increase the
            # peak. It strictly improves dispersion at equal size and peak.
            # Keep the prior slot on a complete tie, so every move is strict.
            a, b = (people, pairs) if people_first else (pairs, people)
            winner = old
            best = (a[old], b[old], load[old])
            for t in range(limit):
                score = (a[t], b[t], load[t])
                if score < best:
                    best, winner = score, t
            changes += winner != old
            colors[v] = winner
            load[winner] += size
            for i in g.audience[v]:
                h = hist[i]
                count = h.get(winner, 0)
                bad[i] += count
                h[winner] = count + 1
        progress.append(metrics(changes))
        if not changes:
            break
    return tuple(colors), progress
