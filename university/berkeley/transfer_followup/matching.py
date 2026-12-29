"""Assign a single constrained discussion seat per prior path. All other components are frozen."""
from __future__ import annotations

from collections import Counter
from time import monotonic

from ortools.graph.python import min_cost_flow

from ...campus.protocol import digest
from ..linked_followup.source import require


def solve(count, seats, edges, prior):
    """Bucket numbers index a stable roster projection. Rejected units never form a schedule."""
    start = monotonic()
    model = min_cost_flow.SimpleMinCostFlow()
    origin, terminal = 0, 1
    labels = {k: 2+len(count)+j for j, k in enumerate(sorted(seats))}
    arcs = {}
    require(len(count) == len(prior) == len(edges) and all(int(n) == n > 0 for n in count),
            "Incomplete population")
    for k, node in labels.items():
        model.add_arc_with_capacity_and_unit_cost(node, terminal, seats[k], 0)
    for i, n in enumerate(count):
        model.add_arc_with_capacity_and_unit_cost(origin, 2+i, n, 0)
        for k, cost in sorted(edges[i].items()):
            require(type(cost) is int and cost >= 0, "Bad priority")
            arcs[i, k] = model.add_arc_with_capacity_and_unit_cost(2+i, labels[k], n, cost)
    model.set_node_supply(origin, sum(count))
    model.set_node_supply(terminal, -sum(count))
    state = model.solve_max_flow_with_min_cost()
    require(state == model.OPTIMAL, "Flow solver did not certify optimality")
    found = Counter()
    edits = []
    for (i, k), edge in arcs.items():
        size = model.flow(edge)
        if size:
            found[i] += size
            if k != prior[i]:
                edits.append([i, k, size])
    for i, n in enumerate(count):
        if found[i] < n:
            edits.append([i, "", n-found[i]])
    return dict(changes=sorted(edits), cardinality=model.maximum_flow(), cost=model.optimal_cost(),
                arcs=model.num_arcs(), buckets=len(count),
                graph=digest([count, seats, edges, prior]), engine_s=monotonic()-start)
