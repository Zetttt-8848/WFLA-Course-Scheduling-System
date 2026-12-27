"""Proved coverage bounds and integer multiplicities for repeated major profiles."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import product
from math import prod

from ..campus.coverage_floor import resolution
from ..campus.schema import Invalid
from .allocation import Block, memberships

LOCAL = {"major", "major_year"}
MAX_PER_TYPE, MAX_TOTAL = 4096, 20000


def ceiling(a, b):
    return (a + b - 1) // b


def _last_true(upper, valid):
    lo, hi = 0, upper + 1
    while hi > lo + 1:
        mid = (hi + lo) // 2
        if valid(mid):
            lo = mid
        else:
            hi = mid
    return lo


@dataclass(frozen=True)
class Bounds:
    grid: int
    floor: int
    gap: int
    total: int
    directions: dict

    def interval(self, axis, n, h):
        t = min(h, ceiling(95 * n, 100))
        low = max(ceiling(self.floor * n, self.grid), t - (self.gap * n // self.grid))
        high = h
        direction = self.directions.get(axis, -1)
        if direction <= 0:
            low = max(low, t)
        if direction >= 0:
            high = min(high, t)
        return low, high


def bounds(limits, partition, k):
    """Necessary integer inequalities. A witness is required for equality."""
    if not limits:
        raise Invalid("No group to project")
    grid = resolution([n for key, n, h in limits])
    rows = {axis: Counter() for axis in sorted(partition)}
    upper = grid
    for key, n, h in limits:
        upper = min(upper, grid * h // n)
        if key[0] in rows:
            rows[key[0]][n, min(h, ceiling(95 * n, 100))] += 1

    def space(floor, gap):
        return all(sum(count * max(ceiling(floor * n, grid), t - gap * n // grid)
                       for (n, t), count in axis.items()) <= k for axis in rows.values())

    floor = _last_true(upper, lambda f: space(f, grid))
    gap = grid - _last_true(grid, lambda remaining: space(floor, grid - remaining))
    differences = {axis: sum(t * count for (_, t), count in terms.items()) - k
                   for axis, terms in rows.items()}
    return Bounds(grid, floor, gap, sum(max(0, x) for x in differences.values()), differences)


def _patterns(signature, bound, check):
    """Return all local count vectors attaining the optimistic restrictions."""
    local = defaultdict(list)
    for index, (_, keys, n, h) in enumerate(signature):
        year = next(values[1] for values in keys if values[0] == "year")
        local["major", None].append(index)
        local["major_year", year].append(index)
    constraints = []
    for (axis, _label), indices in local.items():
        n = sum(signature[i][2] for i in indices)
        h = sum(signature[i][3] for i in indices)
        lo, hi = bound.interval(axis, n, h)
        constraints.append((indices, lo, hi, ceiling(95 * n, 100)))
    for ix, values in enumerate(product(*(range(h + 1) for b, keys, n, h in signature))):
        if ix % 256 == 0:
            check()
        count = 0
        for indices, lo, hi, t in constraints:
            k = sum(values[i] for i in indices)
            if not lo <= k <= hi:
                break
            count += k < t
        else:
            yield values, count


class Projection:
    """No academic decision is approximated. Only symmetric major names are pooled."""
    def __init__(self, job, affected, k):
        self.job = job
        self.types = defaultdict(list)
        self.programs = []
        self.reason = None
        partition = {"campus", "year", "discipline", "major", "major_year", "affected"}
        by_major = defaultdict(list)
        for b, block in enumerate(job.blocks):
            job.inst.check_time()
            for j, (ids, _) in enumerate(block.lots):
                keys = memberships(job.inst.people[ids[0]], ids[0] in affected)
                labels = [key[1] for key in keys if key[0] == "major"]
                if len(labels) != 1:
                    self.reason = "overlapping_major"
                    return
                frequency = Counter(key[0] for key in keys)
                partition = {axis for axis in partition if frequency[axis] == 1}
                common = tuple(key for key in keys if key[0] not in LOCAL)
                n = len(ids)
                by_major[labels[0]].append(((b, common, n, n if block.graph.complete else 0),
                                            (b, j)))
        if not by_major:
            self.reason = "no_demand"
            return
        for _major, group in sorted(by_major.items()):
            ordered = sorted(group)
            signature = tuple(part for part, _ in ordered)
            self.types[signature].append([position for _, position in ordered])
        total = 0
        for signature in self.types:
            size = prod(h + 1 for _, _, _, h in signature)
            total += size
            if size > MAX_PER_TYPE or total > MAX_TOTAL:
                self.reason = "pattern_limit"
                return
        self.bounds = bounds(job.log["individual_bounds"], partition, k)
        self.detail = dict(types=len(self.types), majors=len(by_major), enumerated=total,
                           partition=sorted(partition), K=k, grid=self.bounds.grid,
                           best_floor=self.bounds.floor, minimum_gap=self.bounds.gap,
                           minimum_capped_sum=self.bounds.total)

    def build(self, model):
        """Conserve the graph terminals and all non-local demographic counts."""
        global_totals, served = defaultdict(list), defaultdict(list)
        lost = []
        count = 0
        for signature, majors in self.types.items():
            self.job.inst.check_time()
            terms = []
            for values, missed in _patterns(signature, self.bounds, self.job.inst.check_time):
                x = model.new_int_var(0, len(majors), "majors with this profile")
                terms.append((x, values))
                count += 1
                if missed:
                    lost.append(x * missed)
                for (block, groups, n, h), k in zip(signature, values, strict=True):
                    if not k:
                        continue
                    served[block].append(x * k)
                    for key in groups:
                        global_totals[key].append(x * k)
            if not terms:
                self.reason = "no_local_profile_at_bounds"
                return None
            self.programs.append((majors, terms))
            model.add(sum(x for x, _ in terms) == len(majors))
        for j, block in enumerate(self.job.blocks):
            model.add(sum(served[j]) == sum(block.graph.complete))
        for key, n, h in self.job.log["individual_bounds"]:
            if key[0] in LOCAL:
                continue
            lo, hi = self.bounds.interval(key[0], n, h)
            if lo > hi:
                self.reason = "inconsistent_bounds"
                return None
            k = model.new_int_var(lo, hi, "global group K")
            model.add(k == sum(global_totals[tuple(key)]))
            target = ceiling(95 * n, 100)
            if hi < target:
                lost.append(1)
            elif lo < target:
                below = model.new_bool_var("global 95 shortfall")
                model.add(k < target).only_enforce_if(below)
                model.add(k >= target).only_enforce_if(below.Not())
                lost.append(below)
        self.detail["retained_profiles"] = count
        return sum(lost)

    def capture(self, solver):
        original = self.job.blocks
        selected = {}
        for majors, terms in self.programs:
            cursor = 0
            for x, counts in terms:
                amount = solver.value(x)
                for row in majors[cursor:cursor + amount]:
                    selected.update(zip(row, counts, strict=True))
                cursor += amount
            if cursor != len(majors):
                raise Invalid("Profile failed to cover all majors")
        rebuilt = []
        for b, block in enumerate(original):
            lots = [(ids, selected[b, j]) for j, (ids, _) in enumerate(block.lots)]
            rebuilt.append(Block(block.graph, lots, block.ids))
        self.job.blocks = rebuilt
        try:
            self.job.capture(solver)
        finally:
            self.job.blocks = original
