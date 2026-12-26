"""Preserve the exact restored set and approval bill while balancing actual class calendars."""
from __future__ import annotations

from collections import Counter
from ortools.graph.python import min_cost_flow


def edge(before, after, another):
    peak = max(0, after["peak"]-before["peak"])
    touch = max(0, after["adjacent"]-before["adjacent"])
    other = sum(after[k] > before[k] for k in before if k not in ("peak","adjacent"))
    return int(bool(peak or touch)), int(bool(peak)), peak, touch, other, int(another)


def weights(matrix):
    """One unit of any criterion exceeds the sum of all lower-priority improvements."""
    top = [sum(max(v[j] for v in choices.values()) for choices in matrix.values()) for j in range(6)]
    out = [1]*6
    for j in range(4,-1,-1):
        out[j] = out[j+1]*(1+top[j+1])
    return out


def allocate(matrix, free, extra, budget):
    if not matrix:
        if budget:
            raise ValueError("No recipient for the added registrations")
        return {},dict(status="EMPTY",edges=0)
    flow = min_cost_flow.SimpleMinCostFlow()
    multiplier = weights(matrix)
    ids = {k:j+2 for j,k in enumerate(sorted(free))}
    supply, destination = 0,1
    for k,b in ids.items():
        flow.add_arc_with_capacity_and_unit_cost(b,supply,free[k],0)
        flow.add_arc_with_capacity_and_unit_cost(b,destination,extra[k],0)
    arcs = {}
    for j,(i,choices) in enumerate(sorted(matrix.items()),len(ids)+2):
        flow.set_node_supply(j,1)
        for k,cost in sorted(choices.items()):
            value = sum(a*b for a,b in zip(cost,multiplier,strict=True))
            position = flow.add_arc_with_capacity_and_unit_cost(j,ids[k],1,value)
            arcs[position]=(i,k)
    flow.set_node_supply(supply, budget-len(matrix))
    flow.set_node_supply(destination, -budget)
    status = flow.solve()
    if status != flow.OPTIMAL:
        raise ValueError("Valid warm assignment lost: "+str(status))
    answer = {i:k for j,(i,k) in arcs.items() if flow.flow(j)}
    return answer, dict(status="OPTIMAL",edges=flow.num_arcs())


def optimize(audit, registrants, places, free, expanded, mode):
    current = Counter(registrants.values())
    bill = {k:max(0,current[k]-limit) for k,limit in free.items()}
    more = bill if mode=="same_limits" else {k:expanded[k]-free[k] for k in free}
    matrix = {}
    for i,chosen in registrants.items():
        data = audit.routes[audit.cohort[i][1]]
        before = data[audit.plan[i]][1]
        matrix[i] = {k:edge(before,data[route][1],k!=chosen) for k,route in places[i].items()
                     if free[k]+more[k]>0}
    return allocate(matrix,free,more,sum(bill.values()))
