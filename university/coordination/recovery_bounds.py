"""Finite resource bounds for the ten-cohort continuation fixture only.

This calculation imports no solver to construct the independent schedule.
It verifies dated commitments before applying joint reserve-resource states.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import product
from pathlib import Path

from ..campus.audit import _available, _calendar, _expand, audit
from ..campus.protocol import SPEC, at_least, digest
from ..campus.recovery import _limits
from .ledger import ARCHIVE as FIRST
from .oracle import require
from .study import materialize, read, register, store

HERE = Path(__file__).parent
ARCHIVE = HERE / "recovery-results.json"
EMPTY = ((), (), ())


@dataclass(frozen=True)
class Offer:
    sid: str
    oid: str
    room: str
    teacher: str
    event: tuple


def collision(a, b, travel):
    if a[0] != b[0]:
        return False
    x, y = sorted((a, b))
    minutes = 0 if x[3] == y[3] else travel.get(x[3], {}).get(y[3])
    return minutes is None or x[2] + minutes > y[1]


def _offers(doc, s, rooms, teachers, calendar):
    yield None
    if s.get("cancelled"):
        return
    for option in s["options"]:
        require(len(option["teachers"]) == 1 and option["capacity"] == 10,
                "Requires the homogeneous ten-seat fixture")
        t = teachers[option["teachers"][0]]
        r = rooms[option["room"]]
        times = list(_expand(doc["patterns"][option["pattern"]], calendar))
        require(len(times) == 1, "Requires exactly one remaining meeting")
        if not _available(t, times, calendar) or not _available(r, times, calendar):
            continue
        if r["capacity"] < 10 or s["course"] not in t["qualified"]:
            continue
        day, a, b = times[0]
        if b - a < doc["history"]["delivered"][s["id"]]["outstanding"]:
            continue
        yield Offer(s["id"], option["id"], r["id"], t["id"], (day, a, b, r["building"]))


def _shared(placed):
    # The two reserve rooms have different equipment. Their free times
    # cannot be pooled. Faculty travel is tracked independently.
    return (tuple(row.event for row in placed if row.teacher == "reserve"),
            tuple(row.event for row in placed if row.room == "hall-spare"),
            tuple(row.event for row in placed if row.room == "lab-spare"))


def merge(left, right, teacher, travel):
    staff = sorted(left[0] + right[0])
    if len(staff) > teacher["max_sections"]:
        return None
    daily = Counter()
    for event in staff:
        daily[event[0]] += event[2] - event[1]
    if (sum(daily.values()) > teacher["max_minutes"] or
            max(daily.values(), default=0) > teacher["max_daily"] or
            any(collision(a, b, travel) for i, a in enumerate(staff) for b in staff[i + 1:])):
        return None
    shared = [tuple(staff)]
    for i in (1, 2):
        rooms = sorted(left[i] + right[i])
        if any(collision(a, b, {}) for a, b in zip(rooms, rooms[1:])):
            return None
        shared.append(tuple(rooms))
    return tuple(shared)


def alternatives(doc, sections, ids, context, teachers, rooms, calendar):
    # Retain one best witness per shared state, edit count and complete count.
    states = {}
    count = 0
    choices = [_offers(doc, s, rooms, teachers, calendar) for s in sections]
    for pair in product(*choices):
        count += 1
        active = tuple(row for row in pair if row)
        both = len(active) == 2
        can_serve = False
        if both:
            left, right = active
            conflict = collision(left.event, right.event, doc["travel"])
            if left.teacher == right.teacher and conflict:
                continue
            if left.room == right.room and collision(left.event, right.event, {}):
                continue
            can_serve = not conflict
        if not can_serve and set(ids) & context["intact"]:
            continue
        opened = tuple((o.sid, o.oid) for o in active)
        previous = context["baseline"]["open"]
        edits = sum(o is None or o.oid != previous[o.sid] for o in pair)
        awards = len(ids) if can_serve else 0
        key = _shared(active), edits, awards
        states.setdefault(key, (opened, tuple(ids) if can_serve else ()))
    return count, states


def dynamic(doc, context):
    # This proof is intentionally tied to the two-week ten-course fixture.
    history = doc["history"]
    rooms = {r["id"]: r for r in doc["rooms"]}
    teachers = {t["id"]: t for t in doc["teachers"]}
    require(set(history["delivered"]) == {s["id"] for s in doc["sections"]} and
            "reserve" not in history["teacher_usage"], "Unrecognized teaching history")
    courses, by_course = defaultdict(list), defaultdict(list)
    for s in doc["sections"]:
        courses[s["course"]].append(s)
    require(len(courses) == 10 and len(doc["sections"]) == 20, "Unsupported fixture")
    for p in doc["students"]:
        if p["id"] in context["entrants"]:
            require(not p.get("continued_sections"), "A newcomer received late-entry permission")
            continue
        request, = p["requests"]
        course, = request["courses"]
        require(set(p["continued_sections"]) == {s["id"] for s in courses[course]},
                "A prior student has different continuation permissions")
        by_course[course].append(p["id"])
    calendar = _calendar(doc["calendar"])
    states = {(EMPTY, 0): (0, ())}
    layers = []
    for c, parts in sorted(courses.items()):
        ids = by_course[c]
        require(len(ids) == 10 and len(parts) == 2 and {s["component"] for s in parts} ==
                {"LEC", "LAB"} and parts[0]["link"] == parts[1]["link"], "Unexpected course structure")
        count, menu = alternatives(doc, parts, ids, context, teachers, rooms, calendar)
        after = {}
        for (resources, edits), (served, history_rows) in states.items():
            for (claim, changes, awards), selection in menu.items():
                combined = merge(resources, claim, teachers["reserve"], doc["travel"])
                if combined is None:
                    continue
                key = combined, edits + changes
                if key not in after or served + awards > after[key][0]:
                    after[key] = served + awards, (*history_rows, selection)
        require(after, "No timetable preserving intact people")
        states = after
        layers.append([c, count, len(menu), len(after)])
    best = {}
    for (_, edits), (served, rows) in states.items():
        if edits not in best or served > best[edits][0]:
            best[edits] = served, rows
    return best, layers


def witness(doc, context, best, ceiling):
    candidates = [(k, -e) for e, (k, rows) in best.items() if e <= ceiling]
    if not candidates:
        return None
    k, negative = max(candidates)
    edits = -negative
    timetable = dict(input_hash=digest(doc), open={}, assignments={p["id"]: {} for p in doc["students"]})
    for options, served in best[edits][1]:
        timetable["open"].update(options)
        for uid in served:
            timetable["assignments"][uid] = context["baseline"]["assignments"][uid]
    reviewed = audit(doc, timetable, affected=context["affected"])
    require(reviewed["valid"] and reviewed["K"] == k, "DP upper bound lacks an audited matching witness")
    complete = {u for u, row in reviewed["outcomes"].items() if row["complete"]}
    require(context["intact"] <= complete and not (context["entrants"] & complete),
            "Recovered people do not match history")
    require(sum(timetable["open"].get(s) != o for s, o in context["baseline"]["open"].items()) ==
            edits, "Wrong edit count")
    return dict(K=k, recovered=len(context["affected"] & complete), edits=edits,
                plan=digest(timetable), review=digest(reviewed["outcomes"]))


def diagnostic(unit):
    name = unit["name"]
    doc, info = materialize(name)
    require(digest(register(name, doc, info)) == unit["manifest"], "Different frozen incident")
    context = info["context"]
    limits = _limits(info["event"])
    before = len(context["baseline"]["open"])
    ceiling = round(100 * limits["max_changed_share"]) * before // 100
    best, layers = dynamic(doc, context)
    unrestricted = witness(doc, context, best, before)
    capped = witness(doc, context, best, ceiling)
    victims = len(context["affected"])
    newcomers = len(context["entrants"])
    n = context["before"]["N"] + newcomers
    target_possible = bool(capped and at_least(capped["K"], n) and
                           at_least(capped["recovered"], victims, SPEC["recovery_min_percent"]) is not False
                           and at_least(0, newcomers) is not False)
    comparison = {}
    for r in unit["results"]:
        if r["method"] == "withdraw":
            continue
        s = r["score"]
        x = s["incident"]
        k = s["K"]
        gap = unrestricted["K"] - k if k is not None else None
        excess = x["changed_sections"] - unrestricted["edits"] if gap == 0 else None
        require((gap is None or gap >= 0) and (excess is None or excess >= 0),
                "Archived witness contradicts the independent bound")
        comparison[r["method"]] = dict(K=k, award_gap=gap, excess_edits_at_maximum=excess,
                                      actual_edited=x["changed_sections"],
                                      all_service_tests=x["all_service_tests"])
    return dict(name=name, N=n, intact=len(context["intact"]), victims=victims,
                newcomers=newcomers, newcomer_upper=0, edit_ceiling=ceiling,
                unconstrained_edits=unrestricted, with_edit_ceiling=capped,
                service_possible_before_timing=target_possible, layers=layers,
                frontier=[[e, best[e][0]] for e in sorted(best)], comparison=comparison,
                synthetic=True, pass_95=None)


def evaluate():
    prior = read(FIRST)
    results = [diagnostic(u) for u in prior["units"] if u["name"].startswith("incident.")]
    require(len(results) == 22, "Incomplete event list")
    return dict(source=digest(prior), method=digest(Path(__file__).read_text("utf8")),
                specification=digest((HERE / "recovery-bounds.json").read_text("utf8")),
                results=results, synthetic=True, pass_95=None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("export", "verify"))
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    result = evaluate()
    if args.operation == "export":
        store(args.archive, result)
    require(result == read(args.archive), "Different recovery ceiling or assignment")
    for row in result["results"]:
        c = row["comparison"]["coordination"]
        print(row["name"], row["unconstrained_edits"]["K"], row["edit_ceiling"],
              row["service_possible_before_timing"], c["award_gap"], c["excess_edits_at_maximum"])
