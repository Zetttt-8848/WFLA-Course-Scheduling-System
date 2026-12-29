"""Conservative development repair across fixed clock profiles. Never infer admission from a ticket cut."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import gc
from itertools import permutations
from time import monotonic

from ..routes import Clocks
from . import complies, digest, require
from .rules import gate, restricted


@dataclass(frozen=True)
class Block:
    size: int
    incumbent: int
    initial: int
    old_path: tuple
    before: tuple
    first: tuple
    flags: tuple
    previous_pool: int

    @property
    def affected(self):
        return bool(self.flags)

    @property
    def key(self):
        return self.incumbent, self.initial


def intake(review, prior, case):
    current = prior["cells"][case]["policies"]["all"]["value"]["blocks"]
    old = prior["cert"]["controls"][case]["first"]
    result = []
    inactive = False
    for (n, tag), (m, parent) in zip(current, old, strict=True):
        require(n == m and (tag is None) == (parent is None), "Original groups differ")
        if tag is None:
            inactive = True
            continue
        require(not inactive, "Expected trailing blank ordinals")
        course = tuple(review.names[j] for j in review.details[tag]["keys"])
        result.append(Block(n, tag, parent, course, tuple(review.details[tag]["metrics"]),
                            tuple(review.details[parent]["metrics"]), tuple(gate(review.audit, course)),
                            review.details[tag]["pool"]))
    return result


def support_pairs(book, review):
    mapping = []
    for pool in book.pools:
        distinct = {review.pools[k] for k in pool}
        require(len(distinct) == 1, "Ambiguous lecture group")
        mapping.append(next(iter(distinct)))
    require(sorted(mapping) == list(range(len(review.groups))), "Changed CS partition")
    return mapping


def objective(block, candidate, switches):
    if candidate is None:
        require(block.affected, "An unaffected student lost service")
        return (1, 0, 0, 0, 0, 0)
    return (0, -int(complies(candidate, block.first)), int(not block.affected and switches > 0),
            switches, max(0, candidate[0]-block.first[0]), candidate[0])


def totals(blocks, picks):
    costs = [0] * 6
    for block, (route, score) in zip(blocks, picks, strict=True):
        changes = sum(u != v for u, v in zip(block.old_path, route)) if route else 0
        for i, value in enumerate(objective(block, score, changes)):
            costs[i] += block.size * value
    return tuple(costs)


def expand(blocks, choices, n):
    out = [route for block, (route, _) in zip(blocks, choices, strict=True) for _ in range(block.size)]
    require(len(out) <= n, "More incumbents than requests")
    return out + [()] * (n-len(out))


def tick(deadline):
    if monotonic() >= deadline:
        raise TimeoutError("Registered budget reached")


def bounds_pool(catalog, mapping, targets, deadline):
    flags = {key: [0, 0] for key in targets}
    for group, pool in enumerate(mapping):
        # A single representative suffices for pool support. Ranking is irrelevant here.
        scores = sorted(set(s for s, _ in catalog.buckets[group]))
        for key, b in targets.items():
            for index, candidate in enumerate(scores):
                if not index % 8192:
                    tick(deadline)
                if candidate[0] > b.before[0]:
                    break
                if complies(candidate, b.before):
                    flags[key][0] |= 1 << pool
                    if complies(candidate, b.first):
                        flags[key][1] |= 1 << pool
                        break
    return flags


def histogram(catalog, mapping):
    counts = Counter((mapping[p], score) for p, items in enumerate(catalog.buckets) for score, _ in items)
    return digest(sorted(counts.items()))


class Menu:
    def __init__(self, review, prior, deadline):
        self.floor = review.floor
        self.targets = {b.key: b for i in range(len(prior["cells"])) for b in intake(review, prior, i)}
        wide = Clocks(review.study, review.floor, deadline)
        require(wide.halt is None, "Relaxation interrupted")
        mapping = support_pairs(wide, review)
        self.relaxed = bounds_pool(wide, mapping, self.targets, deadline)
        self.wide_sizes = [len(wide.buckets[mapping.index(k)]) for k in range(len(mapping))]
        self.wide_hash = histogram(wide, mapping)
        del wide
        gc.collect()
        self.live = Clocks(restricted(review.study), review.floor, deadline)
        require(self.live.halt is None, "Restricted generation interrupted")
        self.mapping = support_pairs(self.live, review)
        self.pools = tuple(range(len(review.groups)))
        self.live_sizes = [len(self.live.buckets[self.mapping.index(k)]) for k in self.pools]
        self.filtered_hash = histogram(self.live, self.mapping)
        self.filtered = bounds_pool(self.live, self.mapping, self.targets, deadline)
        self.candidates = {}
        self.cached = {}
        self.uid_bit = {u: 1 << i for i, u in enumerate(self.live.name)}
        self.build(deadline)

    def build(self, deadline):
        # Store every guarded clock. Only resolve a physical variant once earlier blocks are locked.
        for key, block in sorted(self.targets.items()):
            for pool in self.pools:
                candidates = []
                data = self.live.buckets[self.mapping.index(pool)]
                for i, (score, heads) in enumerate(data):
                    if not i % 8192:
                        tick(deadline)
                    if score[0] > block.before[0]:
                        break
                    if not complies(score, block.before):
                        continue
                    changed = [u not in self.live.choice[h] for u, h in zip(block.old_path, heads, strict=True)]
                    best = objective(block, score, sum(changed))
                    candidates.append((best, score, heads, not any(changed[:-1])))
                candidates.sort()
                self.candidates[key, pool] = candidates

    def lock(self, path, occupied):
        for u in path:
            require(u in self.uid_bit and not (self.uid_bit[u] & occupied), "Ineligible or overlapping reservation")
            occupied |= self.live.blockers[u]
        return occupied

    def choose(self, block, pool, occupied, local, deadline):
        key = block.key, pool, occupied, local
        if key in self.cached:
            return self.cached[key]
        best = chosen = None
        data = self.candidates[block.key, pool]
        for i, (lower, score, heads, preserves_prefix) in enumerate(data):
            if not i % 512:
                tick(deadline)
            if best is not None and lower >= best:
                break
            if local and not preserves_prefix:
                continue
            found = []
            locked = occupied
            for j, (old, head) in enumerate(zip(block.old_path, heads, strict=True)):
                choices = self.live.available[j][head] & ~locked
                if not choices:
                    break
                original = self.uid_bit.get(old, 0)
                if original & choices:
                    u = old
                elif local and j < len(heads)-1:
                    break
                else:
                    u = self.live.name[(choices & -choices).bit_length()-1]
                found.append(u)
                locked |= self.live.blockers[u]
            if len(found) == len(heads):
                switches = sum(u != v for u, v in zip(block.old_path, found, strict=True))
                cost = objective(block, score, switches)
                if best is None or cost < best:
                    best, chosen = cost, (tuple(found), score, locked)
        self.cached[key] = chosen
        return chosen

    @staticmethod
    def keep(blocks):
        return [((), None) if b.affected else (b.old_path, b.before) for b in blocks]

    def improve(self, blocks, fallback, local, deadline):
        best = totals(blocks, fallback)
        incumbent = fallback
        active = tuple(i for i, b in enumerate(blocks) if b.affected or not local)
        unchanged = self.keep(blocks)
        fixed = 0
        for i, b in enumerate(blocks):
            if i not in active:
                fixed = self.lock(b.old_path, fixed)
        assignments = ([tuple(blocks[j].previous_pool for j in active)] if local
                       else permutations(self.pools, len(active)))
        tested = survived = 0
        expired = False
        try:
            for slots in assignments:
                assigned = dict(zip(active, slots, strict=True))
                for order in permutations(active):
                    tick(deadline)
                    attempt = list(unchanged)
                    occupied = fixed
                    for j in order:
                        block = blocks[j]
                        picked = self.choose(block, assigned[j], occupied, local, deadline)
                        if picked is None:
                            if not block.affected:
                                break
                            continue
                        attempt[j] = picked[:2]
                        occupied = picked[2]
                    else:
                        tick(deadline)
                        survived += 1
                        cost = totals(blocks, attempt)
                        if cost < best:
                            incumbent, best = attempt, cost
                    tested += 1
        except TimeoutError:
            expired = True
        return incumbent, dict(orders=tested, accepted=survived, expired=expired, choice=list(best))

    def original_waiters(self, blocks, frozen, n, q, deadline):
        held = 0
        for route, _ in frozen:
            held = self.lock(route, held)
        guards = (10**6, None, None, None, None, None, self.floor, 0)
        waiting = n - sum(b.size for b in blocks)
        best = []
        orders, expired = 0, False
        if waiting:
            try:
                for slots in permutations(self.pools):
                    tick(deadline)
                    lock = held
                    admitted = []
                    for k in slots:
                        if len(admitted) == waiting:
                            break
                        result = self.live.choose(self.mapping.index(k), guards, lock, deadline)
                        if result:
                            _, route, lock = result
                            admitted.extend([route] * min(q, waiting - len(admitted)))
                    orders += 1
                    if len(admitted) > len(best):
                        best = admitted
            except TimeoutError:
                expired = True
        return best + [()] * (waiting - len(best)), dict(orders=orders, expired=expired)
