"""Independent dated incident accounting and a fixed-roster upper bound."""
from __future__ import annotations

from collections import defaultdict
from hashlib import sha256
from itertools import combinations, product
import json
from time import monotonic

from ..campus.audit import _available, _calendar, _expand, audit
from ..campus.disrupt import impact
from ..campus.protocol import SPEC, at_least, digest
from .oracle import require


def section_book(changed):
    return {s["id"]: {o["id"]: o for o in s["options"]} for s in changed["sections"]}


def _signature(o, calendar, positions, rooms):
    location = rooms[o["room"]]
    return tuple(sorted(_expand(positions[o["pattern"]], calendar))), location["building"], location["campus"]


def effects(changed, prior, affected, displaced, plan, review):
    """The delivered report identifies every affected student and teaching edit."""
    if plan is None:
        return None
    require(review and review["valid"] and review["hard_violations"] == 0, "Unsafe delivery")
    checked = review["outcomes"]
    require(checked.keys() == prior["assignments"].keys() == plan["assignments"].keys() and
            review["N"] == len(checked), "Delivery misses a person")
    intact = checked.keys() - affected
    complete = {u for u, item in checked.items() if item["complete"] is True}
    require(len(complete) == review["K"] and not intact - complete, "Intact award lost")
    for uid, assigned in plan["assignments"].items():
        require((assigned == prior["assignments"][uid]) if uid in complete else not assigned,
                "Changed a signed package or granted partial credit")
    changes = {s for s in plan["open"].keys() | prior["open"].keys()
               if plan["open"].get(s) != prior["open"].get(s)}
    require(changes == displaced, "Unrelated teaching appointment changed")
    locations = {room["id"]: room for room in changed["rooms"]}
    calendar = _calendar(changed["calendar"])
    catalog = section_book(changed)
    staff = defaultdict(lambda: {"previous": [], "revised": []})
    sections = []
    for sid in sorted(changes):
        was, now = prior["open"][sid], plan["open"].get(sid)
        old = catalog[sid][was]
        new = catalog[sid][now] if now else None
        if new:
            args = calendar, changed["patterns"], locations
            require(_signature(old, *args) == _signature(new, *args),
                    "Clock or building changed in emergency")
        for k, offer in (("previous", old), ("revised", new)):
            if offer:
                for t in offer["teachers"]:
                    staff[t][k].append(sid)
        sections.append(dict(section=sid, was=was, now=now, old_room=old["room"],
                             room=new["room"] if new else None))
    return dict(N=review["N"], K=review["K"], affected=sorted(affected),
                recovered=sorted(affected & complete), unserved=sorted(checked.keys() - complete),
                changed_enrollments=sorted(affected - complete), intact_lost=sorted(intact - complete),
                changed_sections=sections, changed_instructors=dict(staff), hard_violations=0)


def serialize(plan, report):
    payload = json.dumps(dict(plan=plan, report=report), sort_keys=True, ensure_ascii=False,
                         separators=(",", ":"), allow_nan=False).encode("utf8")
    return dict(bytes=len(payload), sha256=sha256(payload).hexdigest())


def _overlap(left, right):
    return any(a == b and y < v and u < z for a, y, z in left for b, u, v in right)


def _conflict(a, b):
    x, xa = a
    y, ya = b
    return bool((x["room"] == y["room"] or set(x["teachers"]) & set(y["teachers"])) and
                _overlap(xa, ya))


def upper(changed, prior, affected, displaced):
    """Enumerate a relaxation over surviving physical choices only.

    Ordinary appointments stay fixed. Enforce dated collisions and availability,
    relaxing capacity, teacher travel and teaching-load limits. Each surviving
    student must still have every section of the original package. A matching
    full witness certifies sharpness of this optimistic count.
    """
    catalog = section_book(changed)
    rooms = {room["id"]: room for room in changed["rooms"]}
    teachers = {t["id"]: t for t in changed["teachers"]}
    cancelled = {s["id"] for s in changed["sections"] if s.get("cancelled")}
    calendar = _calendar(changed["calendar"])
    dates = {name: tuple(sorted(_expand(slots, calendar))) for name, slots in changed["patterns"].items()}
    occupied = defaultdict(list)
    for sid, key in prior["open"].items():
        if sid in displaced:
            continue
        o = catalog[sid][key]
        for resource in [("room", o["room"]), *(("teacher", x) for x in o["teachers"])]:
            occupied[resource].append((o, dates[o["pattern"]]))
    choices = []
    damaged = sorted(displaced)
    for sid in damaged:
        options = [None]
        was = catalog[sid][prior["open"][sid]]
        for x in catalog[sid].values():
            days = dates[x["pattern"]]
            if sid in cancelled or days != dates[was["pattern"]]:
                continue
            if (not _available(rooms[x["room"]], days, calendar) or
                    not all(_available(teachers[t], days, calendar) for t in x["teachers"])):
                continue
            resources = [("room", x["room"]), *(("teacher", t) for t in x["teachers"])]
            if any(_conflict((x, days), fixed) for key in resources for fixed in occupied[key]):
                continue
            options.append((x, days))
        choices.append(options)
    needs = []
    for uid in affected:
        parts = {sid for requests in prior["assignments"][uid].values() for r in requests
                 for sid in r["sections"]}
        needs.append(parts & displaced)
    maximum, considered, feasible = 0, 0, 0
    for row in product(*choices):
        considered += 1
        if any(_conflict(a, b) for a, b in combinations(filter(None, row), 2)):
            continue
        feasible += 1
        covered = {sid for sid, active in zip(damaged, row, strict=True) if active}
        maximum = max(maximum, sum(required <= covered for required in needs))
    return dict(recovery_upper=maximum, placements_considered=considered,
                conflict_free=feasible, overall_upper=len(prior["assignments"]) - len(affected) + maximum)


def verification(original, prior, event, plan, report, receipt):
    """Recreate all history, victims and availability independently after delivery."""
    start = monotonic()
    context = impact(original, prior, event)
    changed = context["changed"]
    affected, displaced = context["affected"], context["displaced"]
    projected = monotonic()
    reviewed = audit(changed, plan, affected=affected) if plan is not None else None
    checked = monotonic()
    independent = effects(changed, prior, affected, displaced, plan, reviewed)
    require(independent == report and serialize(plan, independent) == receipt, "Cold replay differs")
    bounds = upper(changed, prior, affected, displaced)
    if plan is not None:
        require(reviewed["K"] <= bounds["overall_upper"] and
                len(report["recovered"]) <= bounds["recovery_upper"], "Exceeded independent upper bound")
    evidence = dict(input=digest(changed), impacts=digest(sorted(affected)),
                    outcomes=digest(reviewed["outcomes"] if reviewed else None),
                    affected=len(affected), displaced=sorted(displaced), upper=bounds)
    return evidence, dict(impact_s=projected - start, full_audit_s=checked - projected,
                          total_s=monotonic() - start)


def score(prior, event, report, evidence, timing, peak):
    limits = SPEC["levels"][event["level"]]
    count = len(prior["assignments"])
    total = report["K"] if report else None
    served = len(report["recovered"]) if report else None
    intact_lost = len(report["intact_lost"]) if report else None
    edits = len(report["changed_sections"]) if report else None
    ceiling = round(100 * limits["max_changed_share"]) * len(prior["open"]) // 100
    budget = SPEC["budgets"]["stress"]
    on_time = bool(report and timing["total_s"] <= limits["recovery_seconds"] and
                   peak is not None and 0 < peak <= budget["memory_mib"])
    restored = served if on_time else 0
    ok = bool(on_time and at_least(total, count) and at_least(restored, evidence["affected"])
              and edits <= ceiling and intact_lost == 0 and report["hard_violations"] == 0)
    return dict(N=count, K=total, affected=evidence["affected"], recovered_offline=served,
                recovered_by_deadline=restored, intact_lost=intact_lost, changed_sections=edits,
                instructors_changed=len(report["changed_instructors"]) if report else None,
                students_reassigned=len(report["changed_enrollments"]) if report else None,
                recovery_ceiling=evidence["upper"]["recovery_upper"], overall_ceiling=evidence["upper"]["overall_upper"],
                edit_ceiling=ceiling, limit_s=limits["recovery_seconds"],
                hard_violations=report["hard_violations"] if report else None,
                within_deadline=on_time, local_service=ok, pass_95=None, evidence_type="synthetic")
