"""Independent integer cut and residual-cost audit. No graph package or optimizer imports."""
from __future__ import annotations

from collections import defaultdict, deque

from ...campus.protocol import digest
from ..linked_followup.source import require


def decode(counts, previous, changes):
    """An empty destination represents the shortfall in a failed diagnostic only."""
    require(type(changes) is list and len(counts) == len(previous), "Missing comparison")
    left = list(counts)
    result = [{} for _ in previous]
    order = None
    for change in changes:
        require(type(change) is list and len(change) == 3, "Malformed update")
        i, k, amount = change
        require(type(i) is int and 0 <= i < len(counts) and type(k) is str
                and k != previous[i] and type(amount) is int and 0 < amount <= left[i]
                and (order is None or order < (i, k)), "Out-of-order or invalid update")
        order = i, k
        left[i] -= amount
        if k:
            result[i][k] = amount
    for i, n in enumerate(left):
        if n:
            result[i][previous[i]] = n
    return result


def check(counts, caps, costs, prior, solution):
    require(solution["graph"] == digest([counts, caps, costs, prior]), "Graph reconstruction mismatch")
    allocations = decode(counts, prior, solution["changes"])
    source, sink = ("s",), ("t",)
    raw = []
    used = {k: 0 for k in caps}
    flow = amount = 0
    for i, (rows, quota, available) in enumerate(zip(allocations, counts, costs, strict=True)):
        require(rows.keys() <= available.keys() <= caps.keys(), "Unqualified discussion")
        n = sum(rows.values())
        raw.append((source, i, quota, n, 0))
        flow += n
        for seat, price in available.items():
            f = rows.get(seat, 0)
            raw.append((i, seat, quota, f, price))
            amount += f * price
            used[seat] += f
    raw.extend((k, sink, n, used[k], 0) for k, n in caps.items())
    expected = dict(cardinality=flow, cost=amount, arcs=len(raw), buckets=len(allocations))
    require(all(type(solution.get(k)) is int and solution[k] == v for k, v in expected.items()),
            "Flow total, graph or price disagreement")
    residual = defaultdict(list)
    for u, v, cap, f, price in raw:
        require(0 <= f <= cap, "Overbooked discussion")
        if f < cap:
            residual[u].append((v, price))
        if f:
            residual[v].append((u, -price))
    queue = deque([source])
    reached = {source}
    while queue:
        for v, _ in residual[queue.popleft()]:
            if v not in reached:
                reached.add(v)
                queue.append(v)
    require(sink not in reached, "Augmenting path")
    cut = sum(n for u, v, n, _, _ in raw if u in reached and v not in reached)
    require(flow == cut, "Cut differs from matched demand")
    nodes = {node for arc in raw for node in arc[:2]}
    # A virtual zero-price source reaches every node, including saturated components.
    potential = {v: 0 for v in nodes}
    for _ in range(len(nodes)):
        changed = False
        for u, row in residual.items():
            for v, cost in row:
                best = potential[u] + cost
                if best < potential[v]:
                    potential[v] = best
                    changed = True
        if not changed:
            break
    require(all(c + potential[u] >= potential[v] for u, row in residual.items() for v, c in row),
            "Negative-cost residual circulation")
    # For a maximum flow, the reachable request side and its neighbours expose the Hall deficit.
    demand = sum(n for i, n in enumerate(counts) if i in reached)
    supply = sum(n for k, n in caps.items() if k in reached)
    require(demand-supply == sum(counts)-flow, "Hall shortfall does not agree")
    return allocations, dict(cut=cut, demand=demand, capacity=supply, deficit=demand-supply,
                             reachable=sorted(k for k in caps if k in reached),
                             empty_menus=sum(n for n, options in zip(counts, costs, strict=True) if not options))
