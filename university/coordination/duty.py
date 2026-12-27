"""Proof-only teaching relaxations over unavoidable damaged sections.

Future appointments unrelated to the disrupted classes can disappear in
the relaxation. Already delivered teaching cannot disappear. Every original
solution projects into this deliberately larger domain. Only an independent
complete timetable can establish that a numerical upper bound is attained.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
from itertools import combinations, product
from math import prod
from time import monotonic

from ..campus.audit import _available, _calendar, _expand
from ..campus.protocol import cohort, digest
from ..campus.schema import Invalid
from .oracle import require

ID = "coordination-duty-1"
LAYER = ("held_sections", "term_minutes", "daily_and_weekly", "dated_staff_collisions")
LIMIT = 250000
SECONDS = 120


@dataclass(frozen=True)
class Duty:
    section: str
    option: str
    teachers: tuple
    room: str
    events: tuple


def unavoidable(doc, affected, damaged, before=None):
    """Build a necessary section set for each complete request bundle.

    If an authorized course list has q required units, at least one
    occurrence of a section is unavoidable when fewer than q alternatives
    can avoid it. Ignoring additional restrictions makes this test weaker
    and keeps it necessary for the original problem.
    """
    people, _, _ = cohort(doc)
    require(set(affected) <= people.keys(), "Unknown affected ID")
    sections = defaultdict(list)
    for s in doc["sections"]:
        sections[s["course"], s["component"]].append(s["id"])
    need = {}
    for c in doc["courses"]:
        if "registration_sets" in c:
            menus = [set(x["sections"]) for x in c["registration_sets"]]
            required = set.intersection(*menus) if menus else set()
        else:
            required = {ids[0] for kind in c["components"]
                        if len(ids := sections[c["id"], kind]) == 1}
        for alias in (c["id"], *c.get("aliases", ())):
            need[alias] = required & damaged
    output = {}
    for uid in sorted(affected):
        p = people[uid]
        required = set(p.get("locked_sections", ())) & damaged
        for r in p.get("requests", ()):
            if not r.get("mandatory", True):
                continue
            choices = r["courses"]
            counts = Counter(k for course in choices for k in need[course])
            required.update(s for s, amount in counts.items() if len(choices) - amount < r.get("count", 1))
        if before is not None:
            prior = {s for entries in before["assignments"][uid].values() for x in entries for s in x["sections"]}
            require(required <= prior, "A supposed mandatory section was absent from an existing full award")
        output[uid] = frozenset(required)
    return output


def _dated(doc):
    calendar = _calendar(doc["calendar"])
    periods = {key: tuple(sorted(_expand(rows, calendar))) for key, rows in doc["patterns"].items()}
    return calendar, periods


def _assignment(section, option, dates):
    return Duty(section, option["id"], tuple(sorted(option["teachers"])),
                option["room"], dates[option["pattern"]])


def fixed_positions(doc, before, damaged):
    _, dates = _dated(doc)
    definitions = {s["id"]: {o["id"]: o for o in s["options"]} for s in doc["sections"]}
    return [_assignment(sid, definitions[sid][oid], dates)
            for sid, oid in before["open"].items() if sid not in damaged]


def overlap(left, right):
    return any(d == e and a < y and x < b for d, a, b in left.events for e, x, y in right.events)


def collide(left, right, physical=False):
    shared = (physical and left.room == right.room) or bool(set(left.teachers) & set(right.teachers))
    return shared and overlap(left, right)


def options(doc, damaged, *, fixed=None):
    """Keep a superset of legal variants. The broad proof ignores rooms entirely."""
    physical = fixed is not None
    teachers = {t["id"]: t for t in doc["teachers"]}
    rooms = {r["id"]: r for r in doc["rooms"]}
    sections = {s["id"]: s for s in doc["sections"]}
    calendar, dates = _dated(doc)
    require(damaged and damaged <= sections.keys(), "Missing damaged sections")
    expired = set(doc.get("history", {}).get("expired", ()))
    menus, rejected = {}, Counter()
    for sid in sorted(damaged):
        s = sections[sid]
        require(not s.get("history_finished") and s.get("status", "scheduled") == "scheduled",
                "Ongoing, synchronous physical sections required")
        choices = [None]
        used = set()
        for o in sorted(s["options"], key=lambda x: x["id"]):
            row = _assignment(sid, o, dates)
            valid = {s["course"], s["course"] + ":" + s["component"]}
            if s.get("cancelled") or o["pattern"] in expired or not row.events:
                rejected["unavailable_section_or_date"] += 1
            elif any(not valid.intersection(teachers[t]["qualified"]) or
                     not _available(teachers[t], row.events, calendar) for t in row.teachers):
                rejected["unavailable_or_unqualified_staff"] += 1
            elif physical and not _available(rooms[row.room], row.events, calendar):
                rejected["room_unavailable"] += 1
            elif physical and any(collide(row, other, True) for other in fixed):
                rejected["prior_duty_collision"] += 1
            else:
                # In the physical exercise, only exact copies (apart from
                # their IDs) may be deduplicated. Preserve all named locks.
                marker = digest({k: v for k, v in o.items() if k != "id"}) if physical else (
                    row.teachers, row.events)
                if physical and s.get("locked"):
                    marker = (marker, o["id"])
                if marker in used:
                    rejected["identical_variant"] += 1
                    continue
                used.add(marker)
                choices.append(row)
        menus[sid] = choices
    return menus, dict(rejected)


def enumerate_options(menus, limit=LIMIT):
    count = prod(map(len, menus.values()))
    if count > limit:
        raise Invalid("Too many combinations for exact enumeration")
    for combo in product(*menus.values()):
        yield tuple(row for row in combo if row is not None)


def teaching(doc, assignments):
    """Reconcile nominal and actual distinct sections, elapsed teaching and remaining minutes."""
    staff = {t["id"]: t for t in doc["teachers"]}
    prior = doc.get("history", {}).get("teacher_usage", {})
    duties = defaultdict(list)
    for item in assignments:
        for t in item.teachers:
            duties[t].append(item)
    output = {}
    for tid in sorted(duties):
        t, history = staff[tid], prior.get(tid, {})
        held = set(history.get("sections", ()))
        responsible = held | {row.section for row in duties[tid]}
        minutes = int(history.get("minutes", 0))
        weekly, daily = Counter(), Counter()
        for item in duties[tid]:
            for day, a, b in item.events:
                minutes += b - a
                daily[day] += b - a
                key = date.fromisoformat(day).isocalendar()[:2]
                weekly["%d-W%02d" % key] += b - a
        for key in weekly:
            weekly[key] += history.get("weeks", {}).get(key, 0)
        hours = max(weekly.values(), default=0)
        peak = max(daily.values(), default=0)
        output[tid] = dict(held=len(held), duties=len(responsible), minutes=minutes, weekly=hours, daily=peak,
                           section_extra=max(0, len(responsible) - t.get("max_sections", len(doc["sections"]))),
                           term_extra=max(0, minutes - t["max_minutes"]),
                           weekly_extra=max(0, hours - t.get("max_weekly", 10080)),
                           daily_extra=max(0, peak - t.get("max_daily", 1440)))
    return output


def extra(ledger):
    return tuple(sum(x[field] for x in ledger.values())
                 for field in ("section_extra", "term_extra", "weekly_extra", "daily_extra"))


def upper(doc, affected, damaged, before=None, *, limit=LIMIT, seconds=SECONDS):
    start = monotonic()
    require(affected, "Empty affected cohort")
    needed = unavoidable(doc, affected, damaged, before)
    frequencies = Counter(needed.values())
    beneficiaries = Counter(s for bundle in needed.values() for s in bundle)
    target = (95 * len(affected) + 99) // 100
    required = sorted(s for s, n in beneficiaries.items() if n > len(affected) - target)
    menus, dropped = options(doc, damaged)
    checked = 0
    best = [dict(affected_upper=-1, admissible=0) for _ in LAYER]
    target_overload = None
    for selected in enumerate_options(menus, limit):
        checked += 1
        if monotonic() - start > seconds:
            raise TimeoutError("No exact bound within the registered time")
        opened = {row.section for row in selected}
        supported = sum(n for key, n in frequencies.items() if key <= opened)
        duties = teaching(doc, selected)
        section, term, week, day = extra(duties)
        if supported >= target:
            target_overload = section if target_overload is None else min(target_overload, section)
        violations = (section, term, week + day, any(collide(a, b) for a, b in combinations(selected, 2)))
        for score, cost in zip(best, violations, strict=True):
            if cost:
                break
            score["admissible"] += 1
            if supported > score["affected_upper"]:
                score.update(affected_upper=supported,
                             choices={x.section: x.option for x in selected})
    require(checked == prod(map(len, menus.values())) and
            all(i["affected_upper"] >= j["affected_upper"] >= 0 and
                i["admissible"] >= j["admissible"] > 0 for i, j in zip(best, best[1:])),
            "Invalid nested upper bounds")
    n = len(cohort(doc)[0])
    for row in best:
        row["overall_upper"] = n - len(affected) + row["affected_upper"]
    if monotonic() - start > seconds:
        raise TimeoutError("No exact bound within the registered time")
    return dict(N=n, affected=len(affected), affected_hash=digest(sorted(affected)), target=target,
                forced_for_target=required, beneficiaries=dict(sorted(beneficiaries.items())),
                required_hash=digest({u: sorted(s) for u, s in needed.items()}),
                min_extra_duties=target_overload, combinations=checked, rejected=dropped,
                layers=dict(zip(LAYER, best, strict=True)), pass_95=None)
