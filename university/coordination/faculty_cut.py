"""Capacity matching and conservative distinct-person losses for compulsory courses.

Any feasible timetable assigns at least one teacher to each considered
open class. A matching is only an optimistic projection of that assignment.
No particular member of a deficient set is singled out for closure.
"""
from __future__ import annotations

from collections import Counter, defaultdict, deque
from datetime import date
from itertools import combinations
from math import comb
from time import monotonic

from ..campus.audit import _calendar, _expand
from ..campus.protocol import cohort, digest
from ..campus.schema import validate
from . import duty
from .oracle import require

ID = "coordination-faculty-cut-1"
SECONDS = 120


def _tick(deadline):
    if deadline is not None and monotonic() >= deadline:
        raise TimeoutError("No complete staffing certificate in the permitted time")


def matching(edges, caps, deadline=None):
    """Increase the assignment by one along each alternating path."""
    demand = {s: tuple(sorted(set(ts))) for s, ts in edges.items()}
    require(all(type(n) is int and n >= 0 for n in caps.values()) and
            all(t in caps for ts in demand.values() for t in ts), "Invalid faculty incidence")
    assigned = {}
    occupied = {t: set() for t in caps}
    for root in sorted(demand, key=lambda s: (len(demand[s]), s)):
        _tick(deadline)
        queue = deque([root])
        parent = {}
        end = None
        while queue and end is None:
            v = queue.popleft()
            for t in demand[v]:
                if t in parent:
                    continue
                parent[t] = v
                if len(occupied[t]) < caps[t]:
                    end = t
                    break
                queue.extend(sorted(occupied[t]))
        while end is not None:
            s = parent[end]
            prev = assigned.get(s)
            if prev is not None:
                occupied[prev].remove(s)
            occupied[end].add(s)
            assigned[s] = end
            end = prev
    left = demand.keys() - assigned.keys()
    right = set()
    queue = deque(sorted(left))
    while queue:
        _tick(deadline)
        for t in demand[queue.popleft()]:
            if t not in right:
                right.add(t)
                for v in occupied[t]:
                    if v not in left:
                        left.add(v)
                        queue.append(v)
    return dict(assignment=assigned, sections=sorted(left), faculty=sorted(right),
                deficit=len(left) - sum(caps[t] for t in right))


def verify_matching(edges, caps, proof):
    """The matching and closed-neighborhood count certify one another."""
    assignment = proof["assignment"]
    used = Counter(assignment.values())
    require(all(t in edges.get(s, ()) for s, t in assignment.items()) and
            all(t in caps and n <= caps[t] for t, n in used.items()), "Invalid capacity matching")
    left = set(proof["sections"])
    require(left <= edges.keys() and len(left) == len(proof["sections"]), "Invalid cut set")
    right = {t for s in left for t in edges[s]}
    require(sorted(right) == proof["faculty"] and
            len(left) - sum(caps[t] for t in right) == len(edges) - len(assignment) == proof["deficit"] >= 0,
            "Cut and matching do not meet")
    return True


def union_floor(sections, count, compulsory):
    """Lower bound on a union over any count distinct unavailable sections."""
    universe = set(sections)
    require(type(count) is int and 0 <= count <= len(universe), "Impossible number of closures")
    frequency = Counter({s: 0 for s in universe})
    pairs = Counter()
    width = 0
    for needed in compulsory:
        values = sorted(universe.intersection(needed))
        frequency.update(values)
        pairs.update(combinations(values, 2))
        width = max(width, len(values))
    counts = sorted(frequency.values())
    total = sum(counts[:count])
    overlap = sum(sorted(pairs.values(), reverse=True)[:comb(count, 2)])
    maximum_width = min(width, count)
    multiplicity = -(-total // maximum_width) if maximum_width else 0
    single = counts[count - 1] if count else 0
    missed = max(0, total - overlap, multiplicity, single)
    return dict(min_incidence=total, max_pair_overlap=overlap, maximum_width=maximum_width,
                multiplicity_floor=multiplicity, single_floor=single, min_unserved=missed,
                classes=len(universe), closures_at_least=count)


def consequences(proof, required, affected=None):
    n = len(required)
    possible = set(proof["sections"])
    missing = proof["deficit"]
    all_losses = union_floor(possible, missing, required.values())
    result = dict(N=n, global_loss=all_losses, overall_upper=n - all_losses["min_unserved"])
    if affected is not None:
        require(affected <= required.keys(), "Unknown exposure identity")
        intact = {s for uid in required if uid not in affected for s in required[uid]}
        eligible = possible - intact
        conditional = union_floor(eligible, missing, (required[u] for u in affected)) if len(eligible) >= missing else None
        result.update(affected=len(affected), protectable_by_cut=conditional is not None,
                      protected_classes=len(possible) - len(eligible),
                      conditional_loss=conditional,
                      affected_upper=(len(affected) - conditional["min_unserved"] if conditional is not None else None))
    return result


def _activity(slots, calendar, cutoff):
    day, week = Counter(), Counter()
    for d, a, b in _expand(slots, calendar):
        if cutoff is not None and d < cutoff:
            continue
        day[d] += b - a
        week["%d-W%02d" % date.fromisoformat(d).isocalendar()[:2]] += b - a
    return sum(day.values()), day, week


def _minimum(keys):
    shared = set.intersection(*(set(x) for x in keys))
    return {k: min(x[k] for x in keys) for k in shared}


def _cardinality(costs, cap):
    remaining = cap
    for index, minutes in enumerate(sorted(costs)):
        if minutes > remaining:
            return index
        remaining -= minutes
    return len(costs)


def _window(values, amount):
    days = set().union(*(d.keys() for d in values))
    return min((_cardinality([d.get(k, 0) for d in values], amount) for k in days), default=len(values))


def graph(doc, absent=(), cutoff=None, *, deadline=None):
    validate(doc)
    require(not doc.get("history"), "Use the authorized original term")
    if cutoff is not None:
        require(doc["calendar"]["first"] <= cutoff <= doc["calendar"]["last"] and
                date.fromisoformat(cutoff).isoformat() == cutoff, "Invalid incident date")
    teachers = {t["id"]: t for t in doc["teachers"]}
    absent = set(absent)
    require(absent <= teachers.keys(), "Unknown withdrawn teacher")
    calendar = _calendar(doc["calendar"])
    periods = {p: _activity(v, calendar, cutoff) for p, v in doc["patterns"].items()}
    edges, excluded = {}, Counter()
    requirements = defaultdict(list)
    for s in doc["sections"]:
        _tick(deadline)
        if s.get("status", "scheduled") != "scheduled" or s.get("history_finished") or s.get("cancelled"):
            excluded["not_ongoing_scheduled"] += 1
            continue
        if cutoff and (not s["options"] or any(not periods[o["pattern"]][0] for o in s["options"])):
            # Even one potentially completed appointment is enough to omit the class.
            excluded["potentially_finished"] += 1
            continue
        qualified = {s["course"], s["course"] + ":" + s["component"]}
        choices = defaultdict(list)
        for o in s["options"]:
            for tid in o["teachers"]:
                if tid not in absent and qualified.intersection(teachers[tid]["qualified"]):
                    choices[tid].append(periods[o["pattern"]])
        edges[s["id"]] = tuple(sorted(choices))
        for tid, variants in choices.items():
            requirements[tid].append((min(x[0] for x in variants), _minimum([v[1] for v in variants]),
                                      _minimum([v[2] for v in variants])))
    caps = {}
    for tid, t in teachers.items():
        _tick(deadline)
        rows = requirements[tid]
        eligible = len(rows)
        term = _cardinality([v[0] for v in rows], t["max_minutes"])
        daily = _window([v[1] for v in rows], t.get("max_daily", 1440))
        weekly = _window([v[2] for v in rows], t.get("max_weekly", 10080))
        count = min(eligible, t.get("max_sections", len(doc["sections"])))
        caps[tid] = dict(eligible=eligible, count=count, term=term, daily=daily, weekly=weekly,
                         load=min(count, term, daily, weekly))
    return edges, caps, dict(excluded)


def diagnose(doc, *, absent=(), cutoff=None, affected=None, seconds=SECONDS):
    """Return proof-only upper bounds. No optimizer, prior awards or enrollment edits."""
    deadline = monotonic() + seconds
    _tick(deadline)
    edges, caps, omitted = graph(doc, absent, cutoff, deadline=deadline)
    people = cohort(doc)[0]
    need = duty.unavoidable(doc, people.keys(), set(edges))
    result = {}
    for axis in ("count", "load"):
        capacities = {t: row[axis] for t, row in caps.items()}
        certificate = matching(edges, capacities, deadline)
        verify_matching(edges, capacities, certificate)
        summary = consequences(certificate, need, affected)
        result[axis] = dict(proof=certificate, limits=summary, max_assigned=len(certificate["assignment"]))
    require(result["load"]["max_assigned"] <= result["count"]["max_assigned"],
            "A tighter capacity cannot increase matching size")
    _tick(deadline)
    return dict(N=len(people), considered=len(edges), omitted=omitted, edges=digest(edges),
                requirements=digest({u: sorted(ss) for u, ss in need.items()}),
                caps=caps, methods=result, pass_95=None)
