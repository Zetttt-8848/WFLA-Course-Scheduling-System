"""Independent direct checks from the anonymous incidence lists. Never import the solver."""
from __future__ import annotations
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from itertools import combinations
from math import comb
import json


def ensure(condition, message):
    if not condition:
        raise ValueError(message)


def fingerprint(values):
    return sha256(json.dumps(values, sort_keys=True, allow_nan=False,
                             separators=(",", ":")).encode("ascii")).hexdigest()


def group(n):
    return "1-3" if n < 4 else "4-5" if n < 6 else "6-7" if n < 8 else "8+"


@dataclass(slots=True, repr=False)
class Original:
    people: tuple
    levels: tuple
    classes: int
    sizes: tuple
    weight: Counter


def rebuild(baskets, flags, scope):
    ensure(scope in ("joint", "bracket") and len(baskets) == len(flags), "Bad input scope")
    keep = [i for i, level in enumerate(flags) if level == "0" or scope == "joint"]
    selected = sorted(set().union(*(set(baskets[i]) for i in keep)))
    ensure(selected and all(type(i) is int and i >= 0 for i in selected), "Wrong class keys")
    index = dict(zip(selected, range(len(selected))))
    people = []
    levels = []
    weights = Counter()
    seats = [0] * len(index)
    for i in keep:
        row = tuple(sorted(index[c] for c in baskets[i]))
        ensure(len(row) > 0 and len(set(row)) == len(row) and flags[i] in ("0", "1"),
               "Bad enrollment")
        people.append(row)
        levels.append(flags[i])
        for v in row:
            seats[v] += 1
        weights.update(combinations(row, 2))
    ensure(min(seats) > 0 and sum(seats) == sum(map(len, people))
           and sum(weights.values()) == sum(comb(len(p), 2) for p in people), "Broken incidence")
    return Original(tuple(people), tuple(levels), len(index), tuple(seats), weights)


def reconcile(source, g):
    ensure(source.classes == g.nodes and source.levels == g.levels and source.sizes == g.sizes
           and len(g.audience) == len(g.adjacent) == g.nodes
           and sorted(g.degree_order) == list(range(source.classes)), "Course or level discrepancy")
    for i, (a, b) in enumerate(zip(source.people, g.baskets, strict=True)):
        ensure(a == tuple(sorted(b)) and all(i in g.audience[v] for v in a), "Enrollment changed")
    ensure(sum(map(len, g.audience)) == sum(source.sizes), "Extra enrollment")
    neighbors = [set() for _ in g.adjacent]
    for a, b in source.weight:
        neighbors[a].add(b)
        neighbors[b].add(a)
    ensure(all(ref == set(row) and len(ref) == len(row)
               for ref, row in zip(neighbors, g.adjacent, strict=True)), "Lost or invented edge")
    return dict(people=len(source.people), classes=source.classes, registrations=sum(source.sizes),
                edges=len(source.weight), singletons=sum(w == 1 for w in source.weight.values()),
                weighted=sum(source.weight.values()), largest_basket=max(map(len, source.people)),
                levels=dict(sorted(Counter(source.levels).items())))


def inevitable(n, limit):
    q, r = divmod(n, limit)
    return limit * comb(q, 2) + q*r


def fewest(cost, capacities):
    # Each person can explain at most their listed nonnegative share of the shortage.
    if cost <= 0:
        return 0
    for i, credit in enumerate(sorted(capacities, reverse=True), 1):
        cost -= credit
        if cost <= 0:
            return i
    raise ValueError("Capacity accounting inconsistent")


def proof(source, witness, limits):
    """A verified clique forces duplicate colors, incidences and people.

    Count all forced long baskets first. For an additional bound, remove all
    but one clique vertex from each affected person's intersection. This must
    leave at most one vertex per color, so all removals together cover at
    least |C| - slots. A second check prices the cheapest colliding edges.
    Capacities can overlap and are used only on the optimistic side.
    """
    group_set = set(witness)
    d = len(witness)
    ensure(len(group_set) == d > 0 and all(type(v) is int and 0 <= v < source.classes for v in witness),
           "Malformed clique")
    weights = sorted(source.weight[pair] for pair in combinations(sorted(group_set), 2))
    ensure(not weights or min(weights) > 0, "False clique")
    sizes = [(len(p), len(group_set.intersection(p))) for p in source.people]
    check = sum(comb(m, 2) for _, m in sizes)
    ensure(check == sum(weights), "Clique weight mismatch")
    tests = {}
    for limit in limits:
        ensure(type(limit) is int and limit > 0, "Bad budget")
        forced = sum(n > limit for n, _ in sizes)
        pair_floor = sum(inevitable(n, limit) for n, _ in sizes)
        repeats = inevitable(d, limit)
        edge_price = sum(weights[:repeats])
        excess = d-limit
        pair_cost = edge_price
        vertex_caps = []
        pair_caps = []
        for n, m in sizes:
            if m < 2:
                continue
            if n > limit:
                excess -= m-1
                pair_cost -= comb(m, 2)
            else:
                vertex_caps.append(m-1)
                pair_caps.append(comb(m, 2))
        deficit = forced + fewest(excess, vertex_caps)
        incidence = forced + fewest(pair_cost, pair_caps)
        tests[str(limit)] = dict(long=forced, long_weighted=pair_floor, edges=repeats,
                                 clique_weighted=edge_price, weighted=max(edge_price, pair_floor),
                                 deletion_people=deficit, weighted_people=incidence,
                                 people=max(deficit, incidence))
    return dict(size=d, covered_edges=len(weights), weights=check,
                digest=fingerprint(sorted(group_set)), bounds=tests)


def buckets():
    return dict(people=0, registrations=0, affected=0, gained=0, lost=0, weighted=0)


def finish(row):
    row["clean"] = row["people"] - row["affected"]
    row["clean_share"] = row["clean"] / row["people"] if row["people"] else None
    return row


def audit(source, assignment, slots, *, prior=None, proofs=(), unrestricted=False):
    """Count one person at most once and verify the projected pairs separately."""
    ensure(type(slots) is int and slots > 0 and isinstance(assignment, tuple)
           and len(assignment) == source.classes
           and all(type(c) is int and 0 <= c < slots for c in assignment), "Invalid assignment")
    if prior is not None:
        ensure(len(prior) == len(source.people) and all(type(v) is bool for v in prior),
               "Unpaired result")
    occupancy = [0]*slots
    events = [0]*slots
    for slot in assignment:
        events[slot] += 1
    population = buckets()
    levels = {k:buckets() for k in sorted(set(source.levels))}
    loads = {k:buckets() for k in ("1-3", "4-5", "6-7", "8+")}
    joint = {f"{l}/{k}":buckets() for l in levels for k in loads}
    hits = []
    for i, course_list in enumerate(source.people):
        placed = [assignment[v] for v in course_list]
        for c in placed:
            occupancy[c] += 1
        tally = Counter(placed)
        weighted = sum(comb(cnt, 2) for cnt in tally.values())
        hit = len(tally) < len(placed)
        hits.append(hit)
        ensure(hit == (weighted > 0), "Bad overlap count")
        before = None if prior is None else prior[i]
        level = source.levels[i]
        band = group(len(course_list))
        for record in (population, levels[level], loads[band], joint[f"{level}/{band}"]):
            record["people"] += 1
            record["registrations"] += len(placed)
            record["affected"] += hit
            record["weighted"] += weighted
            if before is not None:
                record["gained"] += before and not hit
                record["lost"] += not before and hit
    count = 0
    weight = 0
    for (a, b), w in source.weight.items():
        if assignment[a] == assignment[b]:
            count += 1
            weight += w
    ensure(sum(events) == source.classes and weight == population["weighted"] and
           sum(occupancy) == population["registrations"] == sum(source.sizes), "Cross-check differs")
    if unrestricted:
        ensure(count == 0 and not any(hits) and all(events), "Incomplete conflict-free coloring")
    for obj in proofs:
        if unrestricted:
            ensure(slots >= obj["size"], "Too few slots for the clique")
        else:
            floor = obj["bounds"][str(slots)]
            ensure(population["affected"] >= floor["people"] and weight >= floor["weighted"]
                   and count >= floor["edges"], "Claim below proven minimum")
    for groups in (levels, loads, joint):
        for key, value in population.items():
            ensure(sum(x[key] for x in groups.values()) == value, "Incomplete partition")
        for row in groups.values():
            finish(row)
    if prior is not None:
        ensure(sum(prior) - population["gained"] + population["lost"] == sum(hits), "Bad match")
    report = dict(slots=slots, occupied=sum(v > 0 for v in events),
                  peak=max(occupancy), dispersion=sum(n*n for n in occupancy),
                  occupancy=occupancy, simultaneous=events, edges=count, totals=finish(population),
                  by_level=levels, by_load=loads, by_level_load=joint, compared=prior is not None,
                  assignment_digest=fingerprint(assignment))
    return report, tuple(hits)
