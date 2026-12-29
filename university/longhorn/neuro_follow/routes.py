"""Enumerate the workload-preserving clocks and postpone physical choices.

The only relaxation used for the capacity proof is the shared CS lecture cut.
For welfare we search a subset of block assignments. A later block may never
take a registration, or a simultaneous room seat, locked by an earlier one.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from functools import lru_cache
from itertools import chain, permutations
from math import perm, factorial
from time import monotonic

from ...campus.runner import peak_mib
from ..diagram import bits
from ..neuro_pack import Paths
from . import FOLLOW, KEYS, PROTECT, require


def guard(old, policy):
    return tuple(old[i] if i in PROTECT[policy] else None for i in range(len(KEYS)))


def allowed(score, limits):
    return all(u is None or v <= u for v, u in zip(score, limits, strict=True))


def cost(blocks):
    """Lexicographic sums over the same complete individuals, never an unweighted mean of blocks."""
    return tuple(sum(count * score[i] for count, score in blocks) for i in range(5))


@lru_cache(maxsize=32768)
def daily(spans):
    # Times reserve the printed intervals. Neither exams nor gaps are course minutes here.
    gaps = changes = off = total = consecutive = 0
    free = 690
    meal = False
    end = None
    run = 0
    site = None
    for s, e, here in spans:
        if end is None or s > end + 10:
            run = s
        if end is not None:
            require(s >= end, "Clock overlap")
            changes += here != site
            gaps += s - end >= 90
        meal |= min(840, s) - free >= 30
        free = max(free, e)
        total += e - s
        consecutive = max(consecutive, e - run)
        off += max(0, min(e, 540) - s) + max(0, e - max(s, 1020))
        end = e
        site = here
    return gaps, int(not meal and free > 810), consecutive, off, changes, int(bool(spans)), total


def weighted(days):
    total = [0] * len(KEYS)
    for count, spans in days:
        data = daily(spans)
        for i in (0, 1, 3, 4, 5):
            total[i] += count * data[i]
        for i in (2, 6):
            total[i] = max(total[i], data[i])
    # Zero close pairs of long meetings is enforced by the compatibility masks.
    return tuple(total)


def warning(deadline):
    if monotonic() >= deadline:
        return "time_limit"
    peak = peak_mib()
    if peak is None or peak >= FOLLOW["memory_mib"] * 0.9:
        return "memory_guard"
    return None


class Clocks:
    """Clock profiles ignore room numbers only for individual workload. Keep every room option."""

    def __init__(self, study, ceiling, deadline=float("inf")):
        paths = Paths(study)
        self.pools = paths.pool
        pool = {uid: p for p, members in enumerate(self.pools) for uid in members}
        require(set(pool) == set(paths.domains[0]), "Unique principal pool required for each CS option")
        self.available = []
        self.blockers = {}
        bit = {u: 1 << i for i, u in enumerate(sorted(paths.options))}
        for u, conflicts in paths.competes.items():
            self.blockers[u] = sum(bit[v] for v in conflicts)
        # Different rooms can have the same clock. The pool key must agree for the first slot.
        layers = []
        self.choice = {}
        for order, names in enumerate(paths.domains):
            layer = defaultdict(list)
            for u in names:
                if not paths.intra[u]:
                    layer[paths.keys[u], pool.get(u)].append(u)
            self.available.append({})
            for members in layer.values():
                head = members[0]
                self.choice[head] = tuple(members)
                self.available[order][head] = sum(bit[k] for k in members)
            layers.append(tuple(self.available[order]))
        self.name = tuple(sorted(bit))
        self.layer_sizes = list(map(len, layers))
        self.buckets = [[] for _ in self.pools]
        self.visits = 0
        self.hits = 0
        self.lookups = 0
        self.unit = {}
        self.halt = None
        self._compile(paths, layers, pool, ceiling, deadline)
        for batch in self.buckets:
            batch.sort()

    def _compile(self, paths, layers, pool, ceiling, deadline):
        masks = {}
        for i, heads in enumerate(layers):
            for u in heads:
                future = []
                for l, after in enumerate(layers[i + 1:], i + 1):
                    ids = {k: j for j, k in enumerate(paths.domains[l])}
                    keep = paths.room[u][l - i - 1]
                    # Every meeting in this study lasts at least 20 min (checked by Paths).
                    # Thus no third meeting can fit between two long classes under 20 min apart.
                    future.append(sum(1 << j for j, v in enumerate(after)
                                      if keep & (1 << ids[v]) and not paths.pair[v].get(u)))
                masks[u] = tuple(future)

        # Collapse only dates that are identical for every retained clock. Use multiplicities
        # in all term sums. CH laboratory room rotation is still in the resource conflict map.
        calendars = {cal for u in self.choice for _, cal in paths.keys[u][0]}
        patterns = Counter(tuple(c for c in calendars if c & (1 << i))
                           for i in range(len(paths.study.dates)))
        weights = tuple(patterns.values())
        spells = {u: tuple(tuple(span for span, cal in paths.keys[u][0] if cal in day)
                            for day in patterns) for u in self.choice}
        self.patterns = len(weights)
        minutes = {u: tuple(sum(b - a for a, b, _ in spans) for spans in spells[u])
                   for u in self.choice}
        # One mask per vector of daily totals. Dynamic programming on the remaining
        # day budgets discards prefixes even an otherwise unrestricted suffix cannot complete.
        profiles = []
        for heads in layers:
            grouped = defaultdict(int)
            for j, u in enumerate(heads):
                grouped[minutes[u]] |= 1 << j
            profiles.append(grouped)

        @lru_cache(maxsize=16384)
        def fitting(i, left):
            out = []
            for need, mask in profiles[i].items():
                remain = tuple(x-y for x, y in zip(left, need, strict=True))
                if min(remain) < 0 or (i + 1 < len(layers) and not fitting(i + 1, remain)):
                    continue
                out.append((mask, remain))
            return out

        stack = []
        active = []

        def walk(i, live, left):
            for mask, remain in fitting(i, left):
                for j in bits(mask & live[0]):
                    self.visits += 1
                    if not self.visits % 1024:
                        self.halt = warning(deadline)
                        if self.halt:
                            raise TimeoutError
                    u = layers[i][j]
                    tail = tuple(a & b for a, b in zip(live[1:], masks[u], strict=True))
                    if 0 in tail:
                        continue
                    stack.append(u)
                    active.append(spells[u])
                    if tail:
                        walk(i + 1, tail, remain)
                    else:
                        score = weighted((w, tuple(sorted(chain.from_iterable(parts))))
                                         for w, parts in zip(weights, zip(*active, strict=True), strict=True))
                        require(score[6] == ceiling, "Unexpected peak or invalid primary lower bound")
                        self.buckets[pool[stack[0]]].append((score, tuple(stack)))
                    active.pop()
                    stack.pop()

        self.halt = warning(deadline)
        if not self.halt:
            try:
                walk(0, tuple((1 << len(l)) - 1 for l in layers), (ceiling,) * len(weights))
            except TimeoutError:
                pass
        self.states = fitting.cache_info().currsize
        fitting.cache_clear()

    def stats(self):
        return dict(status=self.halt or "complete", candidate_profiles=list(map(len, self.buckets)),
                    layer_sizes=self.layer_sizes, date_patterns=self.patterns, states=self.states,
                    nodes=self.visits, queries=self.lookups, repeated=self.hits)

    def choose(self, pool, limits, blocked, deadline):
        """First legal sorted profile dominates later options for this locked one-block subproblem."""
        key = pool, limits, blocked
        self.lookups += 1
        if key in self.unit:
            self.hits += 1
            return self.unit[key]
        pick = None
        for idx, (score, heads) in enumerate(self.buckets[pool]):
            if not idx % 512 and monotonic() >= deadline:
                raise TimeoutError
            if score[0] > limits[0]:
                break
            if not allowed(score, limits):
                continue
            concrete = []
            locked = blocked
            for j, u in enumerate(heads):
                free = self.available[j][u] & ~locked
                if not free:
                    break
                selected = self.name[(free & -free).bit_length() - 1]
                concrete.append(selected)
                locked |= self.blockers[selected]
            if len(concrete) == len(heads):
                pick = (score, tuple(concrete), locked)
                break
        self.unit[key] = pick
        return pick

    def improve(self, blocks, policy, deadline):
        """Run every injective CS mapping and block order until the common cohort budget expires."""
        positions = tuple(range(len(blocks)))
        before = cost([(m, score) for m, route, score in blocks])
        best = before
        result = [route for _, route, _ in blocks]
        expected = perm(len(self.pools), len(positions)) * factorial(len(positions))
        attempted = completed = better = 0
        expired = False
        limits = [guard(score, policy) for m, route, score in blocks]
        try:
            for assigning in permutations(range(len(self.pools)), len(blocks)):
                for order in permutations(positions):
                    if monotonic() >= deadline:
                        raise TimeoutError
                    locked = 0
                    selected = {}
                    for j in order:
                        picked = self.choose(assigning[j], limits[j], locked, deadline)
                        if picked is None:
                            break
                        selected[j] = picked
                        locked = picked[2]
                    if monotonic() >= deadline:
                        raise TimeoutError
                    attempted += 1
                    if len(selected) == len(blocks):
                        completed += 1
                        total = cost([(blocks[j][0], selected[j][0]) for j in positions])
                        if total < best:
                            better += 1
                            best = total
                            result = [selected[j][1] for j in positions]
        except TimeoutError:
            expired = True
        expanded = [route for (m, _, _), route in zip(blocks, result, strict=True) for _ in range(m)]
        return expanded, dict(orders=attempted, expected=expected, feasible=completed, improvements=better,
                              expired=expired, start_cost=list(before), chosen_cost=list(best))


def quota_plan(n, q, witness):
    """Replicate a unit-quota simultaneous witness. Never fill by merging different plans."""
    require(type(q) is int and q >= 0 and type(n) is int and n > 0, "Bad quota panel")
    require(all(witness), "Witness contains incomplete demand")
    assigned = [row for row in witness for _ in range(q)][:n]
    return assigned + [()] * (n - len(assigned))
