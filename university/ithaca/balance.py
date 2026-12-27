"""Improve registration balance while preserving every enrollment pair's separation."""
from __future__ import annotations

from time import monotonic

from .coloring import require


def floors(total, largest, slots):
    q, r = divmod(total,slots)
    return dict(peak=max(largest,q+int(r>0)), dispersion=(slots-r)*q*q + r*(q+1)*(q+1))


def balance(g, initial, slots, *, max_steps=512, deadline=None):
    """Improve squared loads by moving a class or exchanging two classes at a time."""
    when = list(initial)
    load = [0]*slots
    hist = [[0]*slots for _ in when]
    for v,t in enumerate(when):
        load[t] += g.sizes[v]
        for w in g.adjacent[v]:
            hist[w][t] += 1
    require(all(hist[v][t] == 0 for v,t in enumerate(when)), "Balance requires a proper coloring")
    low = floors(sum(g.sizes),max(g.sizes),slots)
    before = max(load),sum(x*x for x in load)
    removals = exchanges = sweeps = 0
    halt = "stalled"
    order = sorted(range(g.nodes),key=lambda v:(-g.sizes[v],v))

    def move(v,t):
        old = when[v]
        for u in g.adjacent[v]:
            hist[u][old] -= 1
            hist[u][t] += 1
        when[v] = t
        load[old] -= g.sizes[v]
        load[t] += g.sizes[v]

    def exchange():
        # In a pair move, the departing class is allowed to be the only one
        # currently blocking its partner's destination.
        members = [[] for _ in load]
        for v in order:
            members[when[v]].append(v)
        cold = sorted(range(slots),key=lambda t:(load[t],t))
        for hot in reversed(cold):
            for dest in cold:
                difference = load[hot]-load[dest]
                if difference < 2:
                    break
                for a in members[hot]:
                    if hist[a][dest] > 1:
                        continue
                    for b in members[dest]:
                        d = g.sizes[a] - g.sizes[b]
                        if d >= difference:
                            break
                        if d <= 0 or hist[b][hot] != hist[a][dest]:
                            continue
                        if hist[a][dest] and b not in g.adjacent[a]:
                            continue
                        move(a,dest)
                        move(b,hot)
                        return True
        return False

    while sweeps < max_steps:
        if max(load) - min(load) <= 1:
            halt = "balanced"
            break
        if deadline is not None and monotonic() >= deadline:
            halt = "wall"
            break
        sweeps += 1
        count = 0
        for v in order:
            t = when[v]
            destinations = (d for d in range(slots)
                            if load[t] > load[d]+g.sizes[v] and not hist[v][d])
            next_slot = min(destinations,key=lambda d:(load[d],d),default=None)
            if next_slot is not None:
                move(v,next_slot)
                count += 1
        removals += count
        if not count:
            if not exchange():
                break
            exchanges += 1
    else:
        halt = "steps"
    require(all(hist[v][t] == 0 for v,t in enumerate(when)) and max(load) <= before[0] and
            sum(x*x for x in load) <= before[1], "Balancing introduced a conflict or load regression")
    return tuple(when), dict(sweeps=sweeps, moves=removals, swaps=exchanges, stop=halt,
                             peak_bound=low["peak"], dispersion_bound=low["dispersion"])
