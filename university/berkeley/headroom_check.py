"""Independent reconstruction of the two matching bounds, cost and protected schedule changes."""
from __future__ import annotations

from collections import Counter
from fractions import Fraction

from ..campus.protocol import digest
from .cancel_audit import percentile, group_name
from .econ_grid import DESIGN


def domain(audit, ccn):
    """Rebuild the eligible graph from audited course labels and the original full routes."""
    canceled = audit.labels[ccn]
    if canceled["component"] != "DIS":
        raise ValueError("Not a discussion")
    places, free, expanded = {}, {}, {}
    for k, section in audit.labels.items():
        if (k == ccn or section["component"] != "DIS" or section["parent"] != canceled["parent"]
                or not audit.caps[k]):
            continue
        room = section["meetings"][0]["room"]
        if room in DESIGN["unresolved_rooms"]:
            reported = DESIGN["unresolved_rooms"][room]
            if audit.case["policy"] != "lower_reported":
                raise ValueError("An isolated room cannot gain registrations")
            bound = min(reported[t] for t in ("standard", "rtl", "maximum"))
        elif room == "Internet/Online":
            bound = section["displayed"]["limit"]
        else:
            bound = section["room_ceiling_p61"]
        free[k] = audit.caps[k] - audit.use[k]
        expanded[k] = bound - audit.use[k]
        if (type(bound) is not int or min(bound,section["displayed"]["limit"]) != audit.caps[k]
                or not 0 <= free[k] <= expanded[k]):
            raise ValueError("Incorrect administrative or room limit")
    for i in sorted(audit.affected[ccn]):
        _, group, _ = audit.cohort[i]
        prior = audit.plan[i].split("+")
        if prior.count(ccn) != 1:
            raise ValueError("Mismatched damaged registration")
        places[i] = {}
        for k in free:
            route = "+".join(k if part == ccn else part for part in prior)
            if route in audit.routes[group]:
                before = set(audit.routes[group][audit.plan[i]][0])
                after = set(audit.routes[group][route][0])
                if after - before != {k} or before - after != {ccn}:
                    raise ValueError("Changed another registration, lecture or companion course")
                places[i][k] = route
    return places, free, expanded


def witness(places, limits, pairs, hall=None):
    """Each member of H needs a distinct seat in its neighborhood. Others number A-|H|."""
    tickets, seats = {}, Counter()
    for i, k in pairs:
        if type(i) is not int or i in tickets or i not in places or k not in places[i]:
            raise ValueError("Duplicate, invalid or ineligible route")
        tickets[i] = k
        seats[k] += 1
        if seats[k] > limits[k]:
            raise ValueError("Too many recovered registrations")
    if hall is not None:
        if (not isinstance(hall, list) or any(type(i) is not int or i not in places for i in hall)
                or len(hall) != len(set(hall))):
            raise ValueError("Not a set of affected people")
        adjacent = {k for i in hall for k in places[i]}
        upper = len(places) - len(hall) + sum(limits[k] for k in adjacent)
        if len(tickets) != upper:
            raise ValueError("Hall certificate did not match the assignment")
    return tickets, seats


def charge(seats, free):
    return {k: n-free[k] for k, n in sorted(seats.items()) if n > free[k]}


def score(audit, ccn, places, free, expanded, pairs):
    """Count complete packages, preserving every person outside the damaged set verbatim."""
    matched, counts = witness(places, expanded, pairs)
    costs = charge(counts, free)
    patch = {i: places[i][matched[i]] if i in matched else "" for i in places}
    complete = audit.K.copy()
    peak = audit.peaks.copy()
    use = audit.use.copy()
    worse, better = Counter(), Counter()
    for i, new in patch.items():
        _, group, _ = audit.cohort[i]
        before, loads = audit.routes[group][audit.plan[i]]
        use.subtract(before)
        peak[loads["peak"]] -= 1
        if not new:
            complete[group] -= 1
            continue
        after, other = audit.routes[group][new]
        use.update(after)
        peak[other["peak"]] += 1
        for key in audit.keys:
            worse[key] += int(other[key] > loads[key])
            better[key] += int(other[key] < loads[key])
    if use[ccn] or any(not 0 <= n <= audit.caps[k] + costs.get(k,0) for k,n in use.items()):
        raise ValueError("Cumulative seat use violates the new limit")
    worst = min(sorted(complete), key=lambda g: Fraction(complete[g], audit.N[g]))
    groups = [(group_name(g), n, complete[g]) for g,n in sorted(audit.N.items())]
    total = sum(complete.values())
    if total != audit.score["K"] - len(places) + len(pairs):
        raise ValueError("Wrong complete count")
    return dict(K=total, recovered=len(pairs), use_increment=costs, added=sum(costs.values()),
                student_p95=percentile(peak,total), hard_violations=0,
                instructor_p95=audit.score["teaching"]["workload"]["peak"]["p95"],
                peak_better=better["peak"], peak_worse=worse["peak"],
                adjacent_worse=worse["adjacent"], adjacent_better=better["adjacent"],
                worse=dict(worse), better=dict(better), common=total,
                worst=group_name(worst), worst_K=complete[worst], worst_N=audit.N[worst],
                below=sum(100*k < 95*n for _,n,k in groups), group_hash=digest(groups),
                assignment_hash=digest(audit.materialize(patch)), used_hash=digest(sorted(use.items())))


def certify(audit, ccn, plan, targets, *, details=False):
    places, free, expanded = domain(audit, ccn)
    for kind, allowed in (("base",free), ("expanded",expanded)):
        if not isinstance(plan[kind + "_cut"], list):
            raise ValueError("Missing proof")
        _, used = witness(places, allowed, plan[kind], plan[kind + "_cut"])
    a, lo, hi = len(places), len(plan["base"]), len(plan["expanded"])
    if lo > hi or sum(charge(used,free).values()) != hi - lo:
        raise ValueError("Maximum registration-free recovery not retained")
    results = {}
    for level in targets:
        required = (level*a + 99)//100
        target = min(max(lo,required),hi)
        pairs = plan[str(level)]
        actual = score(audit, ccn, places, free, expanded, pairs)
        # Removing all excess reservations leaves a feasible free matching.
        # Thus any matching with t registrations costs at least t - lo.
        if actual["recovered"] != target or actual["added"] != target-lo:
            raise ValueError("Target or minimum cost claim failed")
        results[str(level)] = dict(needed=required, attainable=(hi >= required if a else None),
                                   minimum_added=target-lo if a and target >= required else None,
                                   **actual)
    result = dict(affected=a, base=lo, expanded=hi, scores=results)
    return (result, places, free, expanded) if details else result
