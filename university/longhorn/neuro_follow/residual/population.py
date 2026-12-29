"""Reconstruct all prior ordinal decisions, independent of the new allocation method."""

from __future__ import annotations

from dataclasses import dataclass

from ..events.review import certificate
from ..review import expand
from . import require


@dataclass
class Case:
    n: int
    q: int
    initial: list
    prior: list
    start: list
    route: list
    before: list
    permanent: tuple
    pending: tuple
    supplied: tuple
    wait: tuple
    cap: int
    additional: int
    disrupted: tuple

    def fixed(self, tier):
        return self.permanent + (self.supplied if tier == "locked" else ())


def case(parent, predecessor, index):
    people, n, q = certificate(predecessor, parent["evidence"], index)
    initial = [a["pair"][1] if a else None for a in people]
    prior = [a["pair"][0] if a else None for a in people]
    original = parent["cells"][index]
    r = original["stages"]["residual"]
    start = expand(parent["cert"], r["witness"]["blocks"], n)
    records = parent["cert"]["routes"]
    hold = tuple(i for i, j in enumerate(start) if j is not None and prior[i] is not None)
    pending = tuple(i for i, j in enumerate(start) if j is None and prior[i] is not None)
    first_service = tuple(i for i, j in enumerate(start) if j is not None and prior[i] is None)
    wait = tuple(i for i, j in enumerate(start) if j is None and prior[i] is None)
    disruptions = tuple(i for i, a in enumerate(people) if a and a["flags"])
    require(len(hold) == r["result"]["held_over"] == original["ceilings"]["restricted_retained"]["upper"]
            and len(first_service) == r["result"]["first_service"] and set(pending) <= set(disruptions),
            "Recovery frontier or predecessor count changed")
    capacity = min(n, q * len(parent["cert"]["principal"]))
    extra = min(len(wait), capacity - len(hold) - len(first_service))
    require(extra >= 0, "Prior plan exceeds capacity")
    routes = [tuple(records[j]["keys"]) if j is not None else () for j in start]
    loads = [tuple(records[j]["metrics"]) if j is not None else None for j in start]
    if extra:
        require(0 < extra <= q == len(hold) == len(first_service) and
                all(len({start[t] for t in group}) == 1 for group in (hold, first_service)),
                "The protected cohorts require a more general block model")
    return Case(n, q, initial, prior, start, routes, loads, hold, pending, first_service, wait,
                capacity, extra, disruptions)


def encode(data, paths):
    require(len(paths) == data.n, "Dropped an applicant")
    return [[j, list(new)] for j, (old, new) in enumerate(zip(data.route, paths, strict=True)) if old != new]


def decode(data, edits):
    result = list(data.route)
    earlier = -1
    for ordinal, selection in edits:
        require(type(ordinal) is int and earlier < ordinal < data.n
                and len(selection) == len(set(selection)) == 6
                and all(type(uid) is int and uid >= 0 for uid in selection), "Bad ordinal edit")
        earlier = ordinal
        result[ordinal] = tuple(selection)
    require(encode(data, result) == edits, "Redundant edit")
    return result
