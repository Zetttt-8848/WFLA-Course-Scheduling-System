"""Rebuild fixed-grid choices by subsets of open sections and verify integer prices."""
from __future__ import annotations

from collections import Counter, defaultdict
from itertools import combinations, product

from ..campus import metrics, rest
from ..campus.audit import audit
from ..campus.protocol import cohort, digest
from .conditional_rights import CRITERIA, REGIMES, Way
from .oracle import require


def _entry(allocation, row):
    entries = []
    for rid in sorted(allocation):
        for item in allocation[rid]:
            entries.append((rid, item["course"], tuple(sorted(item["sections"]))))
    v = (row["required_met"], row["assigned"], row["credits"], len(row["sections"]), row["first_choices"])
    return Way(tuple(sorted(entries)), v, row["complete"])


def _raw(doc, opened, person):
    courses = {r["id"]: r for r in doc["courses"]}
    sections = {s["id"]: s for s in doc["sections"]}
    requests = defaultdict(list)
    for req in person.get("requests", []):
        for raw in req["courses"]:
            cid, = (c for c, rec in courses.items() if raw == c or raw in rec.get("aliases", []))
            requests[cid].append((req["id"], raw))
    units = sorted(k for k in opened if sections[k]["course"] in requests)
    require(len(units) <= 18, "Raw per-person enumeration too large")
    for count in range(len(units)+1):
        for group in combinations(units, count):
            by_course = defaultdict(list)
            for sid in group:
                by_course[sections[sid]["course"]].append(sid)
            if any(not set(courses[c]["components"]).issubset(sections[k]["component"] for k in ids)
                   for c, ids in by_course.items()):
                continue
            for labels in product(*(requests[c] for c in by_course)):
                allocation = {}
                for (rid, raw), ids in zip(labels, by_course.values(), strict=True):
                    allocation.setdefault(rid, []).append(dict(course=raw, sections=ids))
                yield allocation


def _personal_guard(a, b):
    if a["days"] > b["days"] and a["pace"] != "compact":
        return False
    if a["days"] < b["days"] and a["pace"] != "spread":
        return False
    extras = ("gap_minutes", "prep_variety", "homework_minutes", "prep_minutes", "grading_minutes",
              "async_minutes")
    for key in (*rest.FLOORED, *rest.CAPPED, *extras):
        if (a[key] is None) != (b[key] is None):
            return False
        if a[key] is not None and a[key] != b[key] and (b[key] > a[key]) != (key in rest.FLOORED):
            return False
    return b["class_minutes"] == a["class_minutes"] and b["meetings"] == a["meetings"]


def guards(before, after):
    for role in ("student", "instructor"):
        left, right = before[role], after[role]
        if left["active_ids"] != right["active_ids"] or left["people"].keys() != right["people"].keys():
            return False
        if not all(_personal_guard(x, right["people"][u]) for u, x in left["people"].items()):
            return False
    return not next(rest.losses(before, after), None)


def _one(doc, opened, p, frozen, old, personal, issued, no_new):
    """Remove other people's seat competition only inside this necessary per-person bound."""
    pools = {r: set() for r in REGIMES}
    uid = p["id"]
    if old.full:
        return {r: (old,) for r in REGIMES}
    # A full grid witness stays valid on the single-person projection when
    # joint minimum sizes and quotas are omitted. They remain mandatory for
    # any actual candidate and its complete, separate, unaltered audit.
    single = dict(doc, students=[p], sections=[dict(s, min_size=0, reserves={}) for s in doc["sections"]],
                  seat_pools=[])
    original_hash = digest(single)
    fixed = {rid for rid, _, _ in old.signed}
    locked = set(p.get("locked_sections", []))
    for allocation in _raw(doc, opened, p):
        plan = dict(open=opened, assignments={uid: allocation}, input_hash=original_hash)
        reviewed = audit(single, plan)
        if not reviewed["valid"]:
            continue
        assignment = _entry(allocation, reviewed["outcomes"][uid])
        if no_new and assignment.full:
            continue
        if any(a < b for a, b in zip(assignment.vector, old.vector, strict=True)):
            continue
        if any(item not in assignment.signed for item in old.signed
               if item[0] in issued or not locked.isdisjoint(item[2])):
            continue
        p_ok = all({(e["course"], tuple(sorted(e["sections"]))) for e in frozen[rid]}
                   == {(e["course"], tuple(sorted(e["sections"]))) for e in allocation.get(rid, [])}
                   for rid in fixed)
        pools["Q"].add(assignment)
        if p_ok:
            pools["P"].add(assignment)
        if (assignment.full, *assignment.vector[:2], assignment.vector[4]) != (
                old.full, *old.vector[:2], old.vector[4]):
            continue
        candidate = metrics.measure(single, reviewed)["student"]["people"][uid]
        if _personal_guard(personal, candidate):
            pools["Q+"].add(assignment)
            if p_ok:
                pools["P+"].add(assignment)
    require(all(old in rows for rows in pools.values()), "Original enrollment excluded")
    return {r: (old, *sorted(rows-{old})) for r, rows in pools.items()}


def rebuild(doc, old, review, loads, *, no_new, signed=()):
    people = cohort(doc)[0]
    require(set(old["assignments"]) == set(people) and review == audit(doc, old)
            and review["valid"] and review["N"] == len(people), "Altered fixed enrollment")
    seats = {s: row["capacity"] - row["external"] for s, row in review["occupancy"].items()}
    domains = {r: {} for r in REGIMES}
    cache = {}
    for uid, p in sorted(people.items()):
        given = old["assignments"][uid]
        previous = _entry(given, review["outcomes"][uid])
        issued = {rid for i, rid in signed if i == uid}
        require(all(given.get(rid) for rid in issued), "Unknown signed request")
        identity = digest([dict(p, id=""), given, sorted(issued)])
        if identity not in cache:
            cache[identity] = _one(doc, old["open"], p, given, previous,
                                   loads["student"]["people"][uid], issued, no_new)
        for r in REGIMES:
            domains[r][uid] = cache[identity][r]
    require(all(uid in people for uid, _ in signed), "Unknown signed person")
    return seats, domains


def verify_prices(domain, seats, proof):
    require(proof["people"] == len(domain) and proof["alternatives"] == sum(len(r) for r in domain.values())
            and proof["with_choice"] == sum(len(r) > 1 for r in domain.values())
            and proof["menu_hash"] == digest(domain) and proof["seats"] == seats
            and set(proof["certificates"]) == set(CRITERIA), "Changed route, rights or room support")
    for i, key in enumerate(CRITERIA):
        row = proof["certificates"][key]
        scale, prices = row["scale"], row["prices"]
        require(type(scale) is int and scale in (1, 1_000_000) and prices.keys() <= seats.keys()
                and all(type(v) is int and v > 0 for v in prices.values()), "Invalid seat prices")
        cost = sum(prices.get(k, 0) * seats[k] for k in seats)
        achieved, optimistic, net = 0, 0, 0
        for paths in domain.values():
            achieved += paths[0].vector[i]
            optimistic += max(r.vector[i] for r in paths)
            reduced = []
            for option in paths:
                bill = Counter(s for _, _, ids in option.signed for s in ids)
                require(all(n == 1 and s in seats for s, n in bill.items()), "Duplicate or absent component")
                reduced.append(option.vector[i] * scale - sum(bill[k] * rate for k, rate in prices.items()))
            net += max(reduced)
        upper = (net+cost)//scale
        require(row["proposed"] in ("not_needed", "unavailable", "proposed", "no_optimal_proposal")
                and (row["proposed"] == "not_needed") == (achieved == optimistic)
                and (not prices or row["proposed"] == "proposed")
                and all(type(row[k]) is int for k in ("current", "individual", "capacity", "individual_profit", "upper"))
                and row["current"] == achieved <= upper == row["upper"] <= optimistic == row["individual"]
                and row["capacity"] == cost and row["individual_profit"] == net, "Incorrect exact price bound")
    return True
