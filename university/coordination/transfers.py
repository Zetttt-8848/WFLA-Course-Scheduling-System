"""Assignment sensitivity with a fixed multiset of complete four-section packages.

The retained comparator is immutable. Alternative rosters are separate,
unpublished synthetic first allocations. Never call this a repair.
"""
from __future__ import annotations

from collections import defaultdict
from fractions import Fraction
from heapq import merge
from time import monotonic

from ..scale.audit import _groups
from ..scale.balance import _concentrated
from ..scale.solver import _overlap, _routes

ARMS = ("delay", "combined")
POLICIES = ("original_protected", "prepublication")
SEARCH_SECONDS = 30
TOTAL_SECONDS = 60
MEMORY_MIB = 768
PASSES = 3


def choose(available, recipient, labels, counts, target, candidates, deadline):
    """Find the best single donor for this recipient with no new group gap.

    Incoming and outgoing memberships may overlap. In a recipient-only
    membership below target one unit of service erases exactly one unit
    of the true 95% shortfall. No donor-only group may incur a larger gap.
    Candidate IDs are merged in ascending order, so an upper-bound tie
    can safely terminate the scan.
    """
    receiver = set(labels[recipient])
    hungry = [i for i in receiver if counts[i] < target[i]]
    if not hungry or not candidates:
        return None
    # Any membership common to all route-compatible donors cannot change.
    shared = set.intersection(*(common for _, common in candidates))
    active = set(hungry) - shared
    if not active:
        return None
    almost = {i for i in active if counts[i] + 1 == target[i]}
    ceiling = (len(almost), len(active))
    incumbent, best = None, (0, 0)
    for j, donor in enumerate(merge(*(ids for ids, _ in candidates))):
        if j % 1024 == 0 and monotonic() >= deadline:
            raise TimeoutError("Transfer search time exhausted")
        if not available[donor]:
            continue
        src = labels[donor]
        if any(k not in receiver and counts[k] <= target[k] for k in src):
            continue
        score = (len(almost.difference(src)), len(active.difference(src)))
        if score > best:
            incumbent = donor
            best = score
            if score == ceiling:
                break
    return incumbent


def search(doc, v3, review, protected, *, seconds=SEARCH_SECONDS):
    """One complete input order, fixed one-to-one package transfers only."""
    start = monotonic()
    deadline = start + seconds
    transfers = []
    attempted, passes = 0, 0
    timed_out = False
    try:
        people, entries = doc["students"], v3["assignments"]
        rows = review["groups"]
        lookup = {tuple(g["group"]): i for i, g in enumerate(rows)}
        sizes = [g["N"] for g in rows]
        counts = [g["K"] for g in rows]
        target = [(95 * n + 99) // 100 for n in sizes]
        possible = [0] * len(rows)
        by_id = {s["id"]: s["pool"] for s in v3["sections"]}
        high = _concentrated(doc)
        clashing = _overlap(doc)
        labels = []
        availability = [False] * len(people)
        donors = defaultdict(list)
        catalog, pending = {}, {}
        for uid, (p, held) in enumerate(zip(people, entries, strict=True)):
            if uid % 512 == 0 and monotonic() >= deadline:
                raise TimeoutError("Catalog time exhausted")
            indices = tuple(lookup[k] for k in _groups(p))
            labels.append(indices)
            key = tuple(p[k] for k in ("band", "blocked", "ready", "preferred", "alternate"))
            if key not in catalog:
                all_routes = list(_routes(doc, key, clashing))
                cool = [r for r in all_routes if not high(r)]
                catalog[key] = tuple((r, doc["pools"][r[-1]]["track"] == p["preferred"])
                                     for r in cool or all_routes)
            if catalog[key]:
                for j in indices:
                    possible[j] += 1
            if held and not protected[uid]:
                path = tuple(by_id[k] for k in held)
                preference = doc["pools"][path[-1]]["track"] == p["preferred"]
                donors[path, preference].append(uid)
                availability[uid] = True
            if not held and catalog[key]:
                pending[uid] = key
        common = {}
        for path, ids in donors.items():
            shared = set(labels[ids[0]])
            for uid in ids[1:]:
                shared.intersection_update(labels[uid])
            common[path] = shared
        options = {key: [(donors[r], common[r]) for r in menu if r in donors]
                   for key, menu in catalog.items()}

        def priority(uid):
            group = labels[uid]
            gap = max(Fraction(max(0, min(target[i], possible[i]) - counts[i]), sizes[i])
                      for i in group)
            near = sum(counts[i] + 1 == target[i] for i in group)
            return -gap, -near, uid

        for _ in range(PASSES):
            if not pending:
                break
            passes += 1
            previous = len(transfers)
            for receiver in sorted(pending, key=priority):
                if monotonic() >= deadline:
                    raise TimeoutError("Transfer round exhausted")
                attempted += 1
                donor = choose(availability, receiver, labels, counts, target,
                               options[pending[receiver]], deadline)
                if donor is None:
                    continue
                transfers.append([donor + 1, receiver + 1])
                availability[donor] = False
                pending.pop(receiver)
                for j in labels[donor]:
                    counts[j] -= 1
                for j in labels[receiver]:
                    counts[j] += 1
            if previous == len(transfers):
                break
    except TimeoutError:
        timed_out = True
    return dict(pairs=transfers, search_s=monotonic() - start, attempted=attempted,
                passes=passes, timed_out=timed_out)
