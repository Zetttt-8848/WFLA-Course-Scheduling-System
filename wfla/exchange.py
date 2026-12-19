"""Explore a direct move or an exact-start exchange with one other day.

This function does not authorize extra starts. A problem built with only
same-day starts can never produce a cross-day suggestion.
"""
from collections import Counter

from repair import validate, verify


def scan_exchange(problem):
    """Return a verified suggestion or None, plus feasible option counts by day.

    The counts are keyed by one-based day. Each distinct time pattern is
    counted once, and the number of full assignments includes all room choices.
    The scope does not include chains or moving two events to arbitrary times.
    """
    validate(problem)
    stride = problem["periods"]
    outages = {(r["resource"], r["slot"]) for r in problem["outages"]}
    prohibited = outages | {(r["resource"], r["slot"]) for r in problem["blocked"]}
    occupied, hits = {}, []
    for event in problem["events"]:
        resources = event["resources"] + (["room:" + event["room"]] if event["room"] else [])
        affected = False
        for t in range(event["start"], event["start"] + event["duration"]):
            for resource in resources:
                occupied[resource, t] = event["id"]
                if (resource, t) in outages:
                    affected = True
        if affected:
            hits.append(event)
    if not 1 <= len(hits) <= 2 or any(event["locked"] for event in hits):
        return None, {}

    def options(event, target, released):
        if target not in event["starts"]:
            return []
        offset = target % stride
        end = offset + event["duration"]
        if end > stride or any(offset < b < end for b in problem["breaks"]):
            return []
        slots = range(target, target + event["duration"])

        def free(resource):
            return all((resource, t) not in prohibited and
                       occupied.get((resource, t)) in released for t in slots)

        if not all(free(resource) for resource in event["resources"]):
            return []
        return [r for r in event["rooms"] if problem["rooms"][r] >= event["size"] and free("room:" + r)]

    first = hits[0]
    original_day = first["start"] // stride
    hit_ids = {e["id"] for e in hits}
    counts = {}
    best = best_key = None

    def consider(target, partner=None):
        nonlocal best, best_key
        if target // stride == original_day:
            return
        moves = [(first, target)]
        if partner is not None:
            moves.append((partner, first["start"]))
        # None represents a previously unused room/resource slot.
        released = {None, *(e["id"] for e, _ in moves)}
        assignments = 1
        changes = []
        mass = distance = 0
        for e, t in moves:
            rooms = options(e, t, released)
            if not rooms:
                return
            # Distinct target days and no cross-day lessons make these sets
            # independent. Their product counts every legal room combination.
            assignments *= len(rooms)
            room = e["room"] if e["room"] in rooms else min(rooms)
            changes.append(dict(id=e["id"], direct=e["id"] in hit_ids,
                                old_start=e["start"], old_room=e["room"], start=t, room=room))
            mass += e["size"] * e["duration"]
            distance += abs(t - e["start"])
        day = counts.setdefault(1 + target // stride, Counter())
        kind = "move" if not partner else "exchange"
        day[kind] += 1
        day[kind + "_assignments"] += assignments
        metrics = dict(retimed=len(moves), changed=len(moves), student_periods=mass, distance=distance)
        key = (*metrics.values(), sum(c["old_room"] != c["room"] for c in changes),
               target, tuple(c["id"] for c in changes))
        if best_key is None or key < best_key:
            best_key = key
            best = dict(status="FEASIBLE", metrics=metrics, changes=changes, conflicts=[])

    if len(hits) == 1:
        for target in first["starts"]:
            consider(target)
    for event in (problem["events"] if len(hits) == 1 else hits[1:]):
        if not event["locked"] and event["id"] != first["id"]:
            consider(event["start"], event)
    if best is not None and verify(problem, best):
        raise RuntimeError("跨日候选未通过独立复核")
    return best, {day: dict(counts[day]) for day in sorted(counts)}


def suggest_exchange(problem):
    """A FEASIBLE candidate in this limited scope, never a claim of weekly optimality."""
    return scan_exchange(problem)[0]
