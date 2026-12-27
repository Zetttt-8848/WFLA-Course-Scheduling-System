"""Exact sensitivity to hypothetical teaching permissions on frozen future timetables.

Changes to caps are never fed into the operational dispatch or its stored scores.
Any unverified candidate remains only an optimistic bound on recovery.
"""
from __future__ import annotations

from collections import Counter
from itertools import combinations, product
from math import prod
from time import monotonic

from ..campus.audit import audit
from ..campus.metrics import measure, paired
from ..campus.protocol import cohort, digest
from . import duty
from .oracle import require

ID = "coordination-duty-sensitivity-1"
FIELDS = ("max_sections", "max_minutes", "max_weekly")
GRID = tuple(product((0, 1, 2), (0, 359, 360), (0, 59, 60))) + ("standby",)


def permits(doc, changes):
    """Change only the three recorded limits, checking the inverse map."""
    workers = {t["id"]: t for t in doc["teachers"]}
    require(set(changes) <= workers.keys(), "Unknown instructor")
    if not changes:
        return doc
    updated = []
    for t in doc["teachers"]:
        uid = t["id"]
        if uid not in changes:
            updated.append(t)
            continue
        raises = changes[uid]
        require(len(raises) == 3 and all(type(x) is int and x >= 0 for x in raises) and any(raises),
                "Need three nonnegative hypothetical increases")
        patch = {field: t[field] + x for field, x in zip(FIELDS, raises, strict=True) if x}
        revised = dict(t, **patch)
        require({k: revised[k] - v for k, v in t.items() if revised[k] != v} ==
                {k: a for k, a in zip(FIELDS, raises, strict=True) if a}, "Wrong approval edit")
        updated.append(revised)
    return dict(doc, teachers=updated)


def requirements(doc, selected):
    ledger = duty.teaching(doc, selected)
    section, minutes, weekly, daily = duty.extra(ledger)
    raises = {k: [r["section_extra"], r["term_extra"], r["weekly_extra"]] for k, r in ledger.items()
              if r["section_extra"] or r["term_extra"] or r["weekly_extra"]}
    return raises, [section, minutes, weekly], daily


def fits(case, grid):
    if grid == "standby":
        return set(case["raises"]) <= {"standby"}
    return all(x <= y for x, y in zip(case["cost"], grid, strict=True))


def preference(case):
    return (-case["recovered"], -case["K"], *case["cost"],
            max((x[0] for x in case["raises"].values()), default=0),
            len(case["edits"]), tuple((s, x or "") for s, x in sorted(case["edits"].items())))


def conclude(entries, n, exposed, budget):
    allowed = [row for row in entries if fits(row, budget)]
    winner = min((row for row in allowed if row["valid"]), key=preference, default=None)
    high = max((row["upper"] for row in allowed), default=0)
    maximum = n - exposed + high
    a, b = (95 * exposed + 99) // 100, (95 * n + 99) // 100
    k, rescued = (winner["K"], winner["recovered"]) if winner else (None, None)
    if winner and rescued >= a and k >= b:
        status = "verified_witness"
    elif high < a or maximum < b:
        status = "upper_below_target"
    else:
        status = "unresolved"
    return dict(budget=budget if type(budget) is str else list(budget), candidates=len(allowed),
                verified=sum(row["valid"] for row in allowed), upper=high, overall_upper=maximum,
                recovered=rescued, K=k, recovery_gap=high - rescued if winner else None,
                best=winner["id"] if winner else None, status=status, pass_95=None)


def build(original, before, affected, row):
    changed = permits(original, row["raises"])
    opened = before["open"].copy()
    for sid, oid in row["edits"].items():
        if oid is None:
            del opened[sid]
        else:
            opened[sid] = oid
    kept = before["assignments"].copy()
    for uid in affected:
        roster = {s for entries in kept[uid].values() for unit in entries for s in unit["sections"]}
        if not roster <= opened.keys():
            kept[uid] = {}
    return changed, dict(open=opened, assignments=kept, input_hash=digest(changed))


def review(original, before, affected, row):
    trial, plan = build(original, before, affected, row)
    score = audit(trial, plan, affected=affected)
    check = dict(valid=score["valid"], input=plan["input_hash"], timetable=digest(plan),
                 outcomes=digest(score["outcomes"]), errors=digest(score["errors"]),
                 violations=score["hard_violations"], recovered=None, K=None)
    if score["valid"]:
        intact = before["assignments"].keys() - affected
        served = {u for u, r in score["outcomes"].items() if r["complete"]}
        require(intact <= served and served == {u for u, r in plan["assignments"].items() if r} and
                all(before["assignments"][u] == plan["assignments"][u] for u in served) and
                len(served) == score["K"] and score["N"] == len(before["assignments"]) and
                len(affected & served) <= row["upper"] and check["violations"] == 0,
                "A candidate changed a package, lost intact service or exceeded the upper bound")
        check.update(K=score["K"], recovered=len(affected & served))
    return check, trial, plan, score


def explore(doc, before, affected, damaged, edit_limit, *, budgets=GRID, limit=duty.LIMIT, seconds=duty.SECONDS):
    started = monotonic()
    n = len(cohort(doc)[0])
    require(affected and affected <= before["assignments"].keys() and
            len(before["assignments"]) == n and damaged <= before["open"].keys() and
            all(x.get("status", "scheduled") == "scheduled" and not x.get("history_finished")
                for x in doc["sections"]), "A complete synchronous baseline is required")
    immutable = digest([doc, before])
    needs = Counter(duty.unavoidable(doc, affected, damaged, before).values())
    fixed = duty.fixed_positions(doc, before, damaged)
    menus, dropped = duty.options(doc, damaged, fixed=fixed)
    entries = []
    checked = 0
    audit_seconds = 0.0
    exclusions = Counter()
    for selected in duty.enumerate_options(menus, limit=limit):
        checked += 1
        if monotonic() - started - audit_seconds > seconds:
            raise TimeoutError("No complete permission grid within the registered limit")
        if any(duty.collide(x, y, True) for x, y in combinations(selected, 2)):
            exclusions["shared_resource"] += 1
            continue
        choices = {x.section: x.option for x in selected}
        edits = {sid: choices.get(sid) for sid in sorted(damaged) if choices.get(sid) != before["open"][sid]}
        if len(edits) > edit_limit:
            exclusions["edit_limit"] += 1
            continue
        raises, cost, daily = requirements(doc, [*fixed, *selected])
        if daily:
            exclusions["daily_minutes"] += 1
            continue
        upper = sum(amount for ss, amount in needs.items() if ss <= choices.keys())
        item = dict(id=checked, raises=raises, cost=cost, edits=edits, upper=upper)
        begin = monotonic()
        verification = review(doc, before, affected, item)[0]
        audit_seconds += monotonic() - begin
        entries.append(dict(item, **verification))
    cells = [conclude(entries, n, len(affected), b) for b in budgets]
    require(len(entries) + sum(exclusions.values()) == checked == prod(map(len, menus.values())) and
            digest([doc, before]) == immutable, "Incomplete coverage or changed source")
    elapsed = monotonic() - started - audit_seconds
    if elapsed > seconds:
        raise TimeoutError("No complete permission grid within the registered limit")
    return dict(N=n, affected=len(affected), edit_limit=edit_limit, choices={s: len(v) for s, v in menus.items()},
                rejected_options=dropped, combinations=checked, rejected_combinations=dict(exclusions),
                cases=entries, cells=cells, pass_95=None), dict(enumeration_s=elapsed, verification_s=audit_seconds)


def compare_roles(old, new, served):
    output = {}
    for role in ("student", "instructor"):
        left, right = old[role]["people"], new[role]["people"]
        ids = sorted(left if role == "instructor" else served)
        require(left.keys() == right.keys(), "Changed roster")
        values = {}
        for field in ("peak", "early", "long_gaps", "adjacent_high", "class_minutes",
                      "homework_minutes", "prep_minutes", "grading_minutes"):
            row = paired(left, right, ids, field)
            values[field] = dict(measured=row["difference"]["n"], delta=row["difference"]["total"],
                                 higher=row["higher"], lower=row["lower"])
        output[role] = dict(n=len(ids), measures=values)
    return output


def workloads(doc, plan):
    """Include departed teachers and standby instructors even when no future class is assigned."""
    now = duty.teaching(doc, duty.fixed_positions(doc, plan, set()))
    past = doc["history"]["teacher_usage"]
    values = {}
    for teacher in doc["teachers"]:
        tid = teacher["id"]
        taught = past.get(tid, {})
        record = now.get(tid, {})
        values[tid] = dict(caps=[teacher[f] for f in FIELDS], historical_minutes=taught.get("minutes", 0),
                           duties=record.get("duties", len(set(taught.get("sections", ())))),
                           term=record.get("minutes", taught.get("minutes", 0)),
                           peak_week=max(record.get("weekly", 0), max(taught.get("weeks", {}).values(), default=0)),
                           peak_remaining_day=record.get("daily", 0))
    return values


def certificate(doc, prior, affected, item, baseline):
    check, trial, plan, verified = review(doc, prior, affected, item)
    require(check["valid"] and all(item[k] == v for k, v in check.items()), "Different winner")
    served = {u for u, response in verified["outcomes"].items() if response["complete"]}
    active = affected & served
    changed = {s for s in item["edits"] if item["edits"][s] is not None}
    previous = {x.section: x for x in duty.fixed_positions(doc, prior, set())}
    after = {x.section: x for x in duty.fixed_positions(trial, plan, set())}
    retimed = sorted(s for s in changed if previous[s].events != after[s].events)
    attending = [s for u in sorted(active) for s in verified["outcomes"][u]["sections"] if s in changed]
    instructors = sorted({t for s in item["edits"] for x in (previous[s], after.get(s)) if x for t in x.teachers})
    moves = {}
    for sid in sorted(item["edits"]):
        entry = after.get(sid)
        moves[sid] = dict(before=previous[sid].option, after=entry.option if entry else None,
                          from_staff=list(previous[sid].teachers), to_staff=list(entry.teachers) if entry else [],
                          from_room=previous[sid].room, to_room=entry.room if entry else None,
                          retimed=sid in retimed)
    return dict(withdrawn=sorted(affected - served), active_affected=len(active),
                affected_registrations=len(attending), retimed_registrations=sum(s in retimed for s in attending),
                retimed_students=sum(bool(set(verified["outcomes"][u]["sections"]) & set(retimed)) for u in active),
                staff_edits=instructors, changes=moves, work=workloads(trial, plan),
                burden=compare_roles(baseline, measure(trial, verified), served), pass_95=None)
