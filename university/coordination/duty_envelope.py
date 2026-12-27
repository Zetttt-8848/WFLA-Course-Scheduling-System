"""Lower bounds on faculty permissions with the remaining timetable free.

A minimum over each teacher-day and each teacher-week is deliberately optimistic.
The minimizing appointments need not even agree with one another. A negative
budget result uses only necessary conditions. Every proposed success is audited
on the full original roster with explicit hypothetical workload caps.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date
from itertools import combinations
from math import prod
from time import monotonic

from ..campus.protocol import cohort, digest
from . import duty, duty_expansion
from .oracle import require

ID = "coordination-duty-envelope-1"
LEVELS = (0, 1, 2, "standby")


def _week(day):
    return "%d-W%02d" % date.fromisoformat(day).isocalendar()[:2]


def _capacity(doc):
    elapsed = doc.get("history", {}).get("teacher_usage", {})
    known = {}
    for t in doc["teachers"]:
        history = elapsed.get(t["id"], {})
        known[t["id"]] = dict(sections=frozenset(history.get("sections", ())),
                              term=int(history.get("minutes", 0)), weeks=history.get("weeks", {}),
                              count=t.get("max_sections", len(doc["sections"])), minutes=t["max_minutes"],
                              week=t.get("max_weekly", 10080), day=t.get("max_daily", 1440))
    return known


def _times(row):
    daily, weekly = Counter(), Counter()
    for day, a, b in row.events:
        daily[day] += b - a
        weekly[_week(day)] += b - a
    return sum(daily.values()), daily, weekly


def _minimum(counters):
    """Absent dates contribute zero to the minimum."""
    common = set.intersection(*(set(v) for v in counters))
    return {k: min(c[k] for c in counters) for k in sorted(common)}


def _fixed_part(choices):
    """Only teachers appearing in every locally affordable appointment are compulsory."""
    always = set.intersection(*(set(row.teachers) for row in choices))
    if not always:
        return ()
    periods = [_times(row) for row in choices]
    term = min(v[0] for v in periods)
    daily = _minimum([v[1] for v in periods])
    weekly = _minimum([v[2] for v in periods])
    return tuple((teacher, term, daily, weekly) for teacher in sorted(always))


def _allowed(raises, level):
    if level == "standby":
        return set(raises) <= {"standby"}
    return sum(r[0] for r in raises.values()) <= level


def lower(known, selected, other, level):
    """One joint selection of damaged classes, one aggregate duty cap."""
    counted = {t: set(s["sections"]) for t, s in known.items()}
    for row in selected:
        for teacher in row.teachers:
            counted[teacher].add(row.section)
    additional = {t: [len(ids) - known[t]["count"], 0, 0] for t, ids in counted.items()
                  if len(ids) > known[t]["count"]}
    if not _allowed(additional, level):
        return None, "damaged_section_count"
    spare_duties = None if level == "standby" else level - sum(x[0] for x in additional.values())
    floors = []
    eliminated = 0
    for sid, options in other.items():
        eligible = []
        for option in options:
            new = [tid for tid in option.teachers if
                   sid not in counted[tid] and len(counted[tid]) >= known[tid]["count"]]
            affordable = (set(new) <= {"standby"}) if level == "standby" else (len(new) <= spare_duties)
            if affordable:
                eligible.append(option)
            else:
                eliminated += 1
        if not eligible:
            return None, "missing_forced_option"
        # Do not charge one possible class to all teachers who could take it.
        floors.append((sid, _fixed_part(eligible)))
    for row in selected:
        floors.append((row.section, _fixed_part([row])))
    totals, days, weeks = Counter(), defaultdict(Counter), defaultdict(Counter)
    for sid, staff in floors:
        for tid, term, daily, weekly in staff:
            counted[tid].add(sid)
            totals[tid] += term
            days[tid].update(daily)
            weeks[tid].update(weekly)
    raises = {}
    for tid, limits in known.items():
        if max(days[tid].values(), default=0) > limits["day"]:
            return None, "daily_limit"
        # A historical week contributes here only when teaching in that week
        # is compulsory under every retained alternative.
        peak = max((minutes + limits["weeks"].get(w, 0) for w, minutes in weeks[tid].items()), default=0)
        delta = [max(0, len(counted[tid]) - limits["count"]),
                 max(0, limits["term"] + totals[tid] - limits["minutes"]),
                 max(0, peak - limits["week"])]
        if any(delta):
            raises[tid] = delta
    if not _allowed(raises, level):
        return None, "compulsory_limit"
    cost = [sum(x[j] for x in raises.values()) for j in range(3)]
    return dict(raises=raises, cost=cost, compulsory_digest=digest(floors),
                discarded_appointments=eliminated), None


def envelope(doc, before, affected, damaged, *, seconds=duty.SECONDS, limit=duty.LIMIT):
    start = monotonic()
    people = cohort(doc)[0]
    n = len(people)
    require(affected and affected <= people.keys() and before["assignments"].keys() == people.keys() and
            damaged <= before["open"].keys(), "Incorrect original cohort")
    all_ids = {x["id"] for x in doc["sections"]}
    needed = duty.unavoidable(doc, people.keys(), all_ids, before)
    affected_needed = Counter(frozenset(needed[u] & damaged) for u in affected)
    intact = {s for u, values in needed.items() if u not in affected for s in values}
    frequency = Counter(s for u in affected for s in needed[u])
    target = (95 * len(affected) + 99) // 100
    total_target = (95 * n + 99) // 100
    forced = intact | {s for s, f in frequency.items() if f > len(affected) - target}
    damaged_menus, skipped = duty.options(doc, damaged)
    if forced - damaged:
        remaining, omitted = duty.options(doc, forced - damaged)
        other = {k: [r for r in rows if r] for k, rows in remaining.items()}
    else:
        other, omitted = {}, {}
    known = _capacity(doc)
    processed = 0
    dropped = Counter()
    rejected = {str(q): Counter() for q in LEVELS}
    rows = {str(q): [] for q in LEVELS}
    for selection in duty.enumerate_options(damaged_menus, limit):
        processed += 1
        if monotonic() - start > seconds:
            raise TimeoutError("Incomplete teaching projection")
        opened = {r.section for r in selection}
        possible = sum(f for ss, f in affected_needed.items() if ss <= opened)
        if possible < target or possible + n - len(affected) < total_target or not (forced & damaged) <= opened:
            dropped["demand"] += 1
            continue
        if any(duty.collide(a, b) for a, b in combinations(selection, 2)):
            dropped["teacher_collision"] += 1
            continue
        for q in LEVELS:
            summary, reason = lower(known, selection, other, q)
            if summary is None:
                rejected[str(q)][reason] += 1
                continue
            rows[str(q)].append(dict(id=processed, exposed_upper=possible,
                                     selected={r.section: r.option for r in selection}, **summary))
    require(processed == prod(map(len, damaged_menus.values())) and
            all(len(rows[q]) + sum(rejected[q].values()) + sum(dropped.values()) == processed for q in rows),
            "Incomplete placement counts")
    if monotonic() - start > seconds:
        raise TimeoutError("No certified workload bound within the limit")
    return dict(N=n, affected=len(affected), target=target, total_target=total_target,
                forced=len(forced), forced_ids=digest(sorted(forced)), forced_damaged=sorted(forced & damaged),
                combinations=processed, omitted_damaged=skipped, omitted_other=omitted, exclusions=dict(dropped),
                rejected={k: dict(v) for k, v in rejected.items()}, retained=rows, pass_95=None)


def surviving(proof, budget):
    q = "standby" if budget == "standby" else str(budget[0])
    return [r for r in proof["retained"][q] if duty_expansion.fits(r, budget)]
