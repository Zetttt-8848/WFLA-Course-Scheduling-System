"""Separate instructional eligibility from overlapping demographic service counts."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from itertools import islice
from math import ceil

from ..campus.coverage_floor import resolution
from ..campus.protocol import UNKNOWN, digest
from ..campus.schema import Invalid


# In campus-1, authorization is by requests, completed courses, tags, individual
# locks, accommodations and dated availability. Explicitly retain everything
# outside this short list, including future unknown attributes.
REPORT_ONLY = frozenset({"id", "campus", "year", "majors", "disciplines"})


def memberships(p, affected):
    year = str(p.get("year") or UNKNOWN)
    keys = {("year", year), ("campus", str(p.get("campus") or UNKNOWN))}
    for major in p.get("majors") or [UNKNOWN]:
        keys.update((("major", major), ("major_year", major, year)))
    for field in p.get("disciplines") or [UNKNOWN]:
        keys.add(("discipline", field))
    if affected:
        keys.add(("affected", "direct"))
    return tuple(sorted(keys))


def partitions(inst, preserve, affected, expand):
    """Each block admits a permutation of complete and other assignments."""
    blocks = defaultdict(lambda: defaultdict(list))
    old = inst.before["assignments"] if inst.before else {}
    for uid, p in sorted(inst.people.items()):
        inst.check_time()
        attributes = {k: v for k, v in p.items() if k not in REPORT_ONLY}
        key = uid if expand else digest([
            attributes, old.get(uid), uid in inst.locked_people, uid in preserve,
            uid in affected, uid in inst.new_entries, inst.mandatory_minimum.get(uid)
        ])
        blocks[key][memberships(p, uid in affected)].append(uid)
    return blocks.values()


@dataclass
class Block:
    graph: object
    lots: list
    ids: list

    def decode(self, solver, selected):
        """Flow.decode emits its final lots in the last layer's arc order.

        First allocate IDs to the complete or incomplete queue for each
        membership lot. Consume the matching queue on each terminal arc.
        No path is copied or reweighted and no seat demand changes.
        """
        wins, other = [], []
        for members, count in self.lots:
            k = solver.value(count)
            if not 0 <= k <= len(members):
                raise Invalid("Invalid completion count")
            wins.extend(members[:k])
            other.extend(members[k:])
        selected.update(wins)
        if not self.graph.layers:
            if wins:
                raise Invalid("Empty path credited as success")
            return self.graph.decode(solver, other)
        terminal = {v.index for v in self.graph.complete}
        won, lost = iter(wins), iter(other)
        order = []
        for var, *_ in self.graph.layers[-1]:
            source = won if var.index in terminal else lost
            order.extend(islice(source, solver.value(var)))
        if len(order) != len(self.ids):
            raise Invalid("Unmatched completion flow")
        return self.graph.decode(solver, order)


def register(model, graph, cells, ids, counts):
    possible = bool(graph.complete)
    served = sum(graph.complete)
    partitions = []
    for keys, members in cells.items():
        n = len(members)
        k = served if len(cells) == 1 or not possible else model.new_int_var(0, n, "complete")
        for key in keys:
            counts[key].append((n, n if possible else 0, k))
        partitions.append((members, k))
    if len(cells) > 1 and possible:
        model.add(sum(k for members, k in partitions) == served)
    return Block(graph, partitions, ids)


def fairness(model, counts, log, check_time):
    """Exact max-min, then reduce gaps to attainable 95% counts.

    H ignores constraints between people and is an optimistic ceiling.
    The second and third objectives do not change group denominators or
    cancel deficits against the original target in the reported audit.
    """
    if not counts:
        return
    rows = {}
    for name, terms in sorted(counts.items()):
        check_time()
        n = sum(n for n, _, _ in terms)
        h = sum(h for _, h, _ in terms)
        k = sum(v for _, _, v in terms)
        if type(k) is not int and len(terms) > 1:
            count = model.new_int_var(0, h, "group K")
            model.add(count == k)
            k = count
        rows[name] = (n, h, k)
    scale = resolution([n for n, _, _ in rows.values()])
    log["ratio_scale"] = scale
    # The exact minimum is identically zero as soon as any nonempty
    # demographic group cannot possibly be served.
    if all(h for n, h, k in rows.values()):
        floor = model.new_int_var(0, scale, "floor")
        for n, h, k in rows.values():
            model.add(scale * k >= n * floor)
        yield "worst_group_scaled", -floor
    else:
        yield "worst_group_scaled", 0

    loss = model.new_int_var(0, scale, "largest avoidable shortfall")
    for n, h, k in rows.values():
        check_time()
        target = min(h, (95 * n + 99) // 100)
        if target:
            model.add(scale * (target - k) <= n * loss)
    yield "largest_capped_shortfall_scaled", loss

    missing, below = [], []
    for n, h, k in rows.values():
        check_time()
        target = (95 * n + 99) // 100
        cap = min(target, h)
        if h == cap:
            missing.append(cap - k)
        else:
            # Tight at the optimum. Later stages pin the globally minimal sum.
            gap = model.new_int_var(0, cap, "gap")
            model.add(gap >= cap - k)
            missing.append(gap)
        if h < target:
            below.append(1)
        else:
            marker = model.new_bool_var("below")
            model.add(k >= target).only_enforce_if(marker.Not())
            model.add(k < target).only_enforce_if(marker)
            below.append(marker)
    yield "capped_shortfall_sum", sum(missing)
    yield "groups_below", sum(below)


def limits(counts):
    """Keep every actual denominator in the bound, even if H = 0."""
    return [[list(key), sum(n for n, _, _ in terms), sum(h for _, h, _ in terms)]
            for key, terms in sorted(counts.items())]


def gaps(review, upper):
    """Score the independently verified roster, preserving the true threshold."""
    from fractions import Fraction
    rows = {(g["axis"], *g["labels"]): g for g in review["groups"]}
    if len(rows) != len(upper) or set(rows) != {tuple(row[0]) for row in upper}:
        raise Invalid("Group set changed")
    unreachable, zero, full_gap, capped = [], [], 0, []
    for key, n, h in upper:
        g = rows[tuple(key)]
        k = g["K"]
        if n != g["N"] or not 0 <= k <= h <= n:
            raise Invalid("Group denominators or individual limit inconsistent")
        target = (95 * n + 99) // 100
        full_gap += max(0, target - k)
        capped.append(Fraction(max(0, min(h, target) - k), n))
        if h < target:
            unreachable.append([key, n, h, target])
        if h == 0:
            zero.append([key, n])
    largest = max(capped, default=Fraction(0))
    raw = min((Fraction(g["K"], g["N"]) for g in rows.values()), default=None)
    return dict(
        worst=None if raw is None else [raw.numerator, raw.denominator],
        largest_capped_shortfall=[largest.numerator, largest.denominator],
        capped_shortfall_sum=full_gap - sum(t - h for _, _, h, t in unreachable),
        shortfall_sum=full_gap, groups_below=sum(not g["threshold_met"] for g in rows.values()),
        unreachable=unreachable, zero_possible=zero
    )
