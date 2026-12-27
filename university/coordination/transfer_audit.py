"""Replay complete synthetic timetables and exchange ledgers independently of search."""
from __future__ import annotations

from collections import Counter
from fractions import Fraction
from itertools import product

from ..campus.protocol import digest
from ..campus.schema import Invalid
from ..scale.audit import _check_route, _groups, _peak, _tables, audit
from ..scale.balance import TARGET
from ..scale.paired import contrasts, loads


def check(ok, reason):
    if not ok:
        raise Invalid(reason)


def reconstruct(plan, pairs, protected):
    """Apply disjoint one-based synthetic ID pairs to the checked v3 allocation."""
    entries = plan["assignments"].copy()
    n = len(entries)
    check(len(protected) == n, "Wrong protection denominator")
    used = set()
    for pair in pairs:
        check(isinstance(pair, list) and len(pair) == 2 and
              all(type(v) is int and 1 <= v <= n for v in pair), "Bad synthetic IDs")
        x, y = pair
        check(x != y and x not in used and y not in used, "Repeated exchange ID")
        check(entries[x - 1] and not entries[y - 1] and not protected[x - 1],
              "Inconsistent transfer or protected award")
        entries[x - 1], entries[y - 1] = entries[y - 1], entries[x - 1]
        used.update(pair)
    return dict(sections=plan["sections"], assignments=entries)


def individually_possible(doc, plan, review):
    """Independently enumerate the raw component product, ignoring shared supply."""
    dates, clashes, _ = _tables(doc)
    courses = {row["id"]: row["pool"] for row in plan["sections"]}
    cache, result = {}, Counter()
    for p, selected, outcome in zip(doc["students"], plan["assignments"],
                                    review["outcomes"], strict=True):
        signature = tuple(p[k] for k in ("band", "blocked", "ready", "preferred", "alternate", "credits"))
        if signature not in cache:
            choices = [[name for name, x in doc["pools"].items() if x["role"] == role
                        and x["band"] in (None, p["band"])]
                       for role in ("core", "lecture", "lab", "elective")]
            valid = {route: _peak(doc, dates, route) for route in product(*choices)
                     if _check_route(p, route, doc, clashes) is None}
            cache[signature] = valid, min(valid.values(), default=None)
        valid, lowest = cache[signature]
        check(bool(valid) == (outcome in ("compatible_not_selected", "primary", "alternative")),
              "Independent individual feasibility differs")
        if valid:
            result.update(_groups(p))
        if selected:
            route = tuple(courses[s] for s in selected)
            check(route in valid and (valid[route] <= TARGET or lowest > TARGET),
                  "Ineligible package or avoidable personal peak")
    return result


def demographics(doc, review, possible):
    rows = sorted(review["groups"], key=lambda g: g["group"])
    values = []
    capped, actual, unavoidable, unreachable = [], 0, 0, 0
    for g in rows:
        key, n, k = g["group"], g["N"], g["K"]
        h = possible[tuple(key)]
        check(0 <= k <= h <= n and h == k + g["reasons"].get("compatible_not_selected", 0),
              "Wrong demographic upper bound")
        target = (95 * n + 99) // 100
        unavoidable += max(0, target - h)
        unreachable += h < target
        actual += max(0, target - k)
        capped.append(Fraction(max(0, min(h, target) - k), n))
        values.append([key, n, h, k])
    worst = min(Fraction(k, n) for key, n, h, k in values)
    limited = max(capped)
    return dict(group_count=len(rows), raw_deficit=actual, capped_deficit=actual - unavoidable,
                structural_deficit=unavoidable, below=review["groups_below"], unreachable=unreachable,
                zero_possible=sum(h == 0 for _, _, h, _ in values),
                worst=[worst.numerator, worst.denominator],
                largest_capped_gap=[limited.numerator, limited.denominator]), values


def changes(doc, source, destination, indexes):
    lost, gained = [], []
    lost_groups, gained_groups = Counter(), Counter()
    for p, old, new in zip(doc["students"], source, destination, strict=True):
        if bool(old) == bool(new):
            continue
        target, stats = (lost, lost_groups) if old else (gained, gained_groups)
        target.append(p["id"])
        stats.update(indexes[k] for k in _groups(p))
    return dict(lost=lost, gained=gained,
                groups=[[i, lost_groups[i], gained_groups[i]] for i in sorted(lost_groups | gained_groups)])


def verify_transfers(doc, v3, earlier, before, pairs, protected, candidate, *, old_loads=None):
    expected = reconstruct(v3, pairs, protected)
    selected = candidate["assignments"]
    check(candidate == expected and candidate["sections"] == v3["sections"],
          "Unauthorized timetable or roster difference")
    check(Counter(map(tuple, selected)) == Counter(map(tuple, v3["assignments"])),
          "Package multiset changed")
    current = audit(doc, candidate)
    check(current["valid"] and current["hard_violations"] == 0, "New timetable failed raw audit")
    fields = ("K", "N", "preferred", "alternatives", "occupied_by_section", "student_load_p95",
              "instructor_load_p95", "rooms", "teachers", "sections")
    check(all(current[k] == before[k] for k in fields), "Totals changed")
    possible = individually_possible(doc, candidate, current)
    stats, rows = demographics(doc, current, possible)
    prior, old = demographics(doc, before, possible)
    check(prior["raw_deficit"] - stats["raw_deficit"] >= len(pairs), "Missing strict gains")
    indexes = {tuple(k): i for i, (k, n, h, c) in enumerate(old)}
    targets = [(95 * n + 99) // 100 for _, n, _, _ in old]
    live = [k for _, _, _, k in old]
    for donor, recipient in pairs:
        check(before["outcomes"][donor - 1] == current["outcomes"][recipient - 1],
              "Changed elective preference status")
        outgoing = {indexes[k] for k in _groups(doc["students"][donor - 1])}
        incoming = {indexes[k] for k in _groups(doc["students"][recipient - 1])}
        check(any(live[j] < targets[j] for j in incoming - outgoing),
              "Transfer does not strictly reduce any gap")
        for j in outgoing - incoming:
            check(live[j] > targets[j], "A group deficit increased")
            live[j] -= 1
        for j in incoming - outgoing:
            live[j] += 1
    for j, (x, y) in enumerate(zip(old, rows, strict=True)):
        check(x[:3] == y[:3] and y[3] == live[j], "Group replay differs")
    previous = old_loads if old_loads is not None else loads(doc, v3)
    updated = loads(doc, candidate)
    for role in ("student", "instructor"):
        common = previous[role].keys() & updated[role].keys()
        check(all(previous[role][uid] == updated[role][uid] for uid in common) and
              Counter(previous[role].values()) == Counter(updated[role].values()),
              "Retained award or load distribution changed")
    comparison = contrasts(previous, updated)
    experience = {role: dict(population=values["current"], paired=values["paired"],
                              peak=values["metrics"]["peak"])
                  for role, values in comparison.items()}
    transitions = {key: changes(doc, base["assignments"], selected, indexes)
                   for key, base in {**earlier, "v3": v3}.items()}
    return dict(plan_sha256=digest(candidate), audit_sha256=digest(current), fairness=stats,
                K=current["K"], N=current["N"], hard_violations=0, primary=current["preferred"],
                changes=transitions, load_sha256=digest(updated), experience=experience,
                pass_95=None, evidence_type="synthetic", raw_arithmetic=100 * current["K"] >= 95 * current["N"])
