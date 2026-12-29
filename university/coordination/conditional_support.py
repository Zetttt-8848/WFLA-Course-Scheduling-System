"""Whole-roster necessary conditions on the same dated grid as the target group.

A legal complete enrollment projects to one physical choice per mandatory
component of one course per request. A grid support is the set of projected
baskets available on that grid. These supports are relaxations only.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from itertools import combinations, product
from math import prod

from ..campus import choices
from ..campus.protocol import digest
from .oracle import require

MAX_LEAVES = 500_000
MAX_BASKETS = 25_000
REASONS = ("required_closed", "unavailable", "room", "teacher")


class Unsupported(ValueError):
    """A bound was not computed. This never means infeasible."""


def _menus(inst):
    # All raw options and closures have a rank, even those rejected at the root.
    domain = {sid: [None, *sorted((sid, p["id"]) for p in s["options"])]
              for sid, s in sorted(inst.sections.items())}
    if prod(map(len, domain.values())) > MAX_LEAVES:
        raise Unsupported("grid_limit")
    denied = {}
    for sid, values in domain.items():
        s = inst.sections[sid]
        if s.get("required") or s.get("occupied") or s.get("locked") not in (None, "CLOSED"):
            denied[sid, None] = "required_closed"
        for k in values[1:]:
            if k not in inst.placements:
                denied[sid, k] = "unavailable"
    room, teacher, collision = defaultdict(set), defaultdict(set), set()
    for a, b in combinations(inst.placements.values(), 2):
        if a.sec == b.sec:
            continue
        if choices.intersect(a.events, b.events, inst.travel):
            collision.add(frozenset((a.key, b.key)))
            if set(a.teachers).intersection(b.teachers):
                teacher[a.key].add(b.key)
                teacher[b.key].add(a.key)
        if a.room and a.room == b.room and choices.intersect(a.events, b.events, None):
            room[a.key].add(b.key)
            room[b.key].add(a.key)
    return domain, denied, room, teacher, collision


def _baskets(inst, collision):
    # Every full person supplies one chosen course even if the request asks
    # for several. Drop extra requirements only from this *upper bound*.
    labels = {}
    for uid, person in inst.people.items():
        requests = person.get("requests", ())
        labels[uid] = tuple(sorted(tuple(sorted({inst.alias[c] for c in req["courses"]}))
                                   for req in requests)) if not person.get("incomplete") else ()
    signatures = sorted(set(labels.values()))
    if len(signatures) > 18:
        raise Unsupported("signature_limit")
    owners = {uid: signatures.index(key) for uid, key in labels.items()}
    paths, counts = [], []
    for i, sig in enumerate(signatures):
        menus = []
        for candidates in sig:
            alternatives = []
            for cid in candidates:
                parts = [inst.units[cid, kind] for kind in inst.courses[cid]["components"]]
                if len(alternatives) + prod(map(len, parts)) > MAX_BASKETS:
                    raise Unsupported("bundle_limit")
                alternatives.extend((cid, tuple(item.key for item in pack)) for pack in product(*parts))
            menus.append(alternatives)
        total = prod(map(len, menus)) if menus else 0
        if total > MAX_BASKETS:
            raise Unsupported("basket_limit")
        kept = set()
        checked = 0
        if menus:
            for take in product(*menus):
                checked += 1
                if len({cid for cid, _ in take}) != len(take):
                    continue
                row = tuple(sorted(k for _, keys in take for k in keys))
                if all(frozenset((a, b)) not in collision for a, b in combinations(row, 2)):
                    kept.add(row)
        require(total == checked, "Incomplete request product")
        paths.extend((i, r) for r in sorted(kept))
        counts.append(dict(people=sum(x == i for x in owners.values()), combinations=total, baskets=len(kept)))
    return signatures, owners, paths, counts


def _enumerate(domain, denied, room, teacher, paths):
    """Partition the entire Cartesian product. Blocking a prefix counts its full suffix."""
    usage = Counter()
    for i, (_, row) in enumerate(paths):
        for key in row:
            usage[key] |= 1 << i
    ordered = list(domain)
    radix = [len(v) for v in domain.values()]
    tail = [prod(radix[i+1:]) for i in range(len(radix))]
    removed = [{k: sum(usage[o] for o in opts if o != k) for k in opts}
               for opts in domain.values()]  # a basket has at most one option per section
    bad = Counter(dict.fromkeys(REASONS, 0))
    count, first = Counter(), {}
    active = set()

    def visit(i, rid, live):
        if i == len(ordered):
            count[live] += 1
            first.setdefault(live, rid)
            return
        sid = ordered[i]
        for j, k in enumerate(domain[sid]):
            why = denied.get((sid, k))
            if not why and k:
                if not room[k].isdisjoint(active):
                    why = "room"
                elif not teacher[k].isdisjoint(active):
                    why = "teacher"
            if why:
                bad[why] += tail[i]
                continue
            if k:
                active.add(k)
            visit(i+1, rid+j*tail[i], live & ~removed[i][k])
            if k:
                active.remove(k)

    visit(0, 0, (1 << len(paths))-1)
    require(sum(bad.values())+sum(count.values()) == prod(radix), "Missing grid leaves")
    return dict(bad), count, first


def _limits(live, paths, inst, demands):
    """For each required component, count every reachable seat no more than once.

    For a subset of request signatures whose paths all require the component,
    at most the sum of the accessible section capacities can be served.
    Everyone outside that subset with a path is granted optimistic service.
    """
    options = defaultdict(list)
    while live:
        bit = live & -live
        i, keys = paths[bit.bit_length()-1]
        options[i].append({(inst.placements[k].course, inst.placements[k].component): k for k in keys})
        live ^= bit
    links = defaultdict(dict)
    for i, rows in options.items():
        for unit in set.intersection(*(set(r) for r in rows)):
            links[unit][i] = {r[unit] for r in rows}
    eligible = [sum(d[i] for i in options) for d in demands]
    bound = eligible.copy()
    for edge in links.values():
        for size in range(1, len(edge)+1):
            for subset in combinations(edge, size):
                positions = set().union(*(edge[v] for v in subset))
                seats = sum(inst.placements[k].seats for k in positions)
                for j, demand in enumerate(demands):
                    outside = eligible[j]-sum(demand[v] for v in subset)
                    bound[j] = min(bound[j], outside+seats)
    return bound


def covers(doc, members, floors):
    """Return every support, its count and the tightest accepted common-grid cuts."""
    if doc.get("history") or "seat_expansion" in doc:
        raise Unsupported("fixed_term_only")
    inst = choices.Instance(doc)
    require(members and members[0] == set(inst.people) and all(set(g) <= members[0] for g in members)
            and all(type(k) is int and 0 <= k <= len(members[0]) for k in floors), "Wrong roster or floor")
    domain, denied, room, teacher, collision = _menus(inst)
    sigs, owners, paths, counts = _baskets(inst, collision)
    bad, histogram, first = _enumerate(domain, denied, room, teacher, paths)
    demands = [Counter(owners[uid] for uid in group) for group in members]
    rows, maximal = [], []
    for mask in sorted(histogram, key=lambda x: (-x.bit_count(), x)):
        larger = next((j for j, other in maximal if mask & other == mask), None)
        if larger is None:
            larger = len(rows)
            maximal.append((larger, mask))
        upper = _limits(mask, paths, inst, demands)
        rows.append(dict(mask=hex(mask), grids=histogram[mask], first_rank=first[mask],
                         covered_by=larger, upper=upper))
    by_floor = []
    for k in sorted(set(floors)):
        possible = [i for i, row in enumerate(rows) if row["upper"][0] >= k]
        keep = [j for j, _ in maximal if rows[j]["upper"][0] >= k]
        limits = [max((rows[i]["upper"][j] for i in keep), default=None) for j in range(len(members))]
        by_floor.append(dict(minimum=k, possible_grids=sum(rows[i]["grids"] for i in possible),
                             retained_supports=len(possible), maximal_supports=len(keep), upper=limits))
    return dict(input_hash=digest(doc), members=[digest(sorted(g)) for g in members],
                signatures=digest(sigs), per_signature=counts, paths=digest(paths), baskets=len(paths),
                product=prod(map(len, domain.values())), failures=bad,
                compatible=sum(histogram.values()), distinct=len(rows), maximal=len(maximal),
                dominated_grids=sum(row["grids"] for j, row in enumerate(rows) if j != row["covered_by"]),
                supports=rows, floors=by_floor)
