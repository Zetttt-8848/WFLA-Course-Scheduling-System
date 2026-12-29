"""Individual routes, immutable items and exact fixed-grid seat-price certificates."""
from __future__ import annotations

from collections import Counter
from typing import NamedTuple

from ..campus import choices, metrics, rest
from ..campus.protocol import digest
from .oracle import require

REGIMES = ("P", "Q", "P+", "Q+")
CRITERIA = ("mandatory_units", "request_units", "credits", "components", "first_choice_units")
EXTRA = ("gap_minutes", "high_same_day", "prep_variety", "homework_minutes", "grading_minutes",
         "prep_minutes", "async_minutes")


def items(allocation):
    """A signature binds the request, exact label and whole approved component set."""
    return tuple(sorted((rid, x["course"], tuple(sorted(x["sections"])))
                        for rid, selections in allocation.items() for x in selections))


class Way(NamedTuple):
    signed: tuple
    vector: tuple
    full: bool

    @property
    def parts(self):
        return tuple(sorted(s for _, _, ss in self.signed for s in ss))

    def assignment(self):
        result = {}
        for rid, course, parts in self.signed:
            result.setdefault(rid, []).append(dict(course=course, sections=list(parts)))
        return result


def vector(row):
    return (row["required_met"], row["assigned"], row["credits"], len(row["sections"]), row["first_choices"])


def sums(review):
    return dict(zip(CRITERIA, map(sum, zip(*(vector(r) for r in review["outcomes"].values()), strict=True)),
                    strict=True))


def _load_ok(a, b):
    if (a["class_minutes"], a["meetings"]) != (b["class_minutes"], b["meetings"]):
        return False
    if a["days"] != b["days"] and a["pace"] != ("compact" if a["days"] > b["days"] else "spread"):
        return False
    for k in (*rest.CAPPED, *rest.FLOORED, *EXTRA):
        if (a[k] is None) != (b[k] is None):
            return False
        if a[k] is not None and ((a[k] > b[k]) if k in rest.FLOORED else (a[k] < b[k])):
            return False
    return True


def _routes(inst, uid, old, source, loads, issued, no_new):
    out = {k: {old} for k in REGIMES}
    if old.full:
        return out
    student = inst.people[uid]
    locks = set(student.get("locked_sections", []))
    required = {entry for entry in old.signed if entry[0] in issued or locks.intersection(entry[2])}
    previous = {entry[0] for entry in old.signed}
    campus = {r["building"]: r["campus"] for r in inst.raw["rooms"]}
    for route in inst.routes(uid):
        if no_new and route.complete:
            continue
        ident = items(route.allocation)
        if ident == old.signed or not required.issubset(ident):
            continue
        parts = {x.sec: x for x in route.choices}
        credits = 0
        for _, _, ids in ident:
            data = [parts[s] for s in ids]
            course = inst.courses[data[0].course]
            kinds = course["components"] + course.get("additional_components", [])
            credits += inst.bundle_credits(sorted(data, key=lambda x: kinds.index(x.component)))
        values = route.required, len(ident), credits, len(parts), route.preferred
        if any(earlier > current for earlier, current in zip(old.vector, values, strict=True)):
            continue
        way = Way(ident, values, bool(route.complete))
        permit = tuple(entry for entry in ident if entry[0] in previous) == old.signed
        out["Q"].add(way)
        if permit:
            out["P"].add(way)
        # Preserve the calendar-comfort academic guards in addition to the
        # five monotone academic criteria. A swap still needs term guards.
        if way.full != old.full or any(values[i] != old.vector[i] for i in (0, 1, 4)):
            continue
        after = metrics._measure(student, way.parts, source, inst.sections, campus, inst.travel, False, False)
        if _load_ok(loads["student"]["people"][uid], after):
            out["Q+"].add(way)
            if permit:
                out["P+"].add(way)
    return out


def menus(doc, plan, source, loads, *, no_new, signed=()):
    """P locks every enrolled request. Q only exchanges explicitly hypothetical unsigned entries.

    Additional signatures, where supplied, are (student, request) pairs. A
    personal section lock also protects the original course and its companions.
    """
    require(source["valid"] and plan["input_hash"] == digest(doc), "Bad reference for rights")
    inst = choices.Instance(doc, fixed={s["id"]: plan["open"].get(s["id"]) for s in doc["sections"]})
    signed = set(signed)
    require(all(uid in inst.people and plan["assignments"][uid].get(rid) for uid, rid in signed),
            "Unknown issued item")
    seats = {s: inst.placements[s, k].seats for s, k in plan["open"].items()}
    domains = {r: {} for r in REGIMES}
    cache = {}
    for uid, p in sorted(inst.people.items()):
        row = source["outcomes"][uid]
        original = Way(items(plan["assignments"][uid]), vector(row), row["complete"])
        issued = {r for s, r in signed if s == uid}
        key = digest([{k: v for k, v in p.items() if k != "id"}, original, sorted(issued)])
        if key not in cache:
            cache[key] = _routes(inst, uid, original, source, loads, issued, no_new)
        for version, options in cache[key].items():
            domains[version][uid] = (original, *sorted(options - {original}))
    return seats, domains


def _summary(domain):
    return dict(people=len(domain), alternatives=sum(map(len, domain.values())),
                with_choice=sum(len(v) > 1 for v in domain.values()), menu_hash=digest(domain))


def _prices(rows, capacities):
    """GLOP proposes prices only. A primal or dual numerical result never proves a ceiling."""
    from ortools.linear_solver import pywraplp
    solver = pywraplp.Solver.CreateSolver("GLOP")
    if not solver:
        return "unavailable", []
    # The GLOP simplex implementation runs serially.
    infinity = solver.infinity()
    cost = {sid: solver.NumVar(0, infinity, "seat"+str(i)) for i, sid in enumerate(sorted(capacities))}
    dual = sum(capacities[sid] * x for sid, x in cost.items())
    for i, (group, weight) in enumerate(rows.items()):
        floor = solver.NumVar(-infinity, infinity, "adjustment"+str(i))
        for parts, score in group:
            solver.Add(floor + sum(cost[s] for s in parts) >= score)
        dual += floor * weight
    solver.Minimize(dual)
    status = solver.Solve()
    if status != pywraplp.Solver.OPTIMAL:
        return "no_optimal_proposal", []
    result = []
    for scale in (1, 1_000_000):
        prices = {k: max(0, round(x.solution_value()*scale)) for k, x in cost.items()}
        result.append((scale, {k: v for k, v in prices.items() if v}))
    return "proposed", result


def _charge(rows, seats, scale, prices):
    capacity = sum(seats[s]*q for s, q in prices.items())
    profit = sum(weight*max(score*scale - sum(prices.get(s, 0) for s in parts)
                            for parts, score in paths) for paths, weight in rows.items())
    return dict(scale=scale, prices=prices, capacity=capacity, individual_profit=profit,
                upper=(capacity+profit)//scale)


def price_certificate(domain, seats):
    """For nonnegative prices, pay once for every seat and add the best net payoff per person."""
    bounds = {}
    for i, name in enumerate(CRITERIA):
        rows = Counter(tuple((way.parts, way.vector[i]) for way in paths) for paths in domain.values())
        current = sum(paths[0].vector[i] for paths in domain.values())
        price = _charge(rows, seats, 1, {})
        zero = price["upper"]
        status = "not_needed"
        if zero > current:
            status, attempts = _prices(rows, seats)
            for scale, prices in attempts:
                trial = _charge(rows, seats, scale, prices)
                if trial["upper"] < price["upper"]:
                    price = trial
        require(price["upper"] >= current, "A seat price excluded an audited enrollment")
        bounds[name] = dict(current=current, individual=zero, proposed=status, **price)
    return dict(_summary(domain), certificates=bounds, seats=seats)
