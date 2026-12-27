"""Construct small deterministic calendar stress cases. No historical student bundle is implied."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict
from itertools import combinations, product

from .matrix import HERE, digest, read, require
from .policy import Exam, alternative_plan, audit

DESIGN = "74ab4096e6e78efd747137f41f8035d045c2f97f7efc19cf9629dd83636c5f9d"


def design():
    d = read(HERE / "design.json")
    require(digest(d) == DESIGN, "Scenario design changed")
    return d


def _to_exam(r):
    return Exam(r["ref"], r["course"], r["conflict_type"], r["final_slot"])


def _run(exams, calendar):
    conflict = calendar["conflict"]
    blocked = [*calendar["reading"], "2026-12-09 00:00-23:59"]
    before = audit(exams)
    outcomes = []
    for size in range(len(conflict) + 1):
        for permitted in combinations(conflict, size):
            released = {k: permitted for k in before["routed"]}
            plan = alternative_plan(exams, released, blackout=blocked)
            outcomes.append(dict(hypothetically_approved=list(permitted), **plan))
    return dict(inputs=[asdict(e) for e in exams], outcomes=outcomes,
                enrollment_established=None, grade_level_established=None, official_authorization=None)


def _choose(groups, slots, flag=False):
    for items in product(*(groups[k] for k in slots)):
        if len({i["course"] for i in items}) != len(items):
            continue
        if flag and any(r["graduate_phrase"] or r["directs_undergraduates_elsewhere"] for r in items):
            continue
        return items
    return None


def build_examples(items, calendar):
    design()
    by_slot, on_day = defaultdict(list), defaultdict(set)
    for item in sorted(items, key=lambda r: r["ref"]):
        if item["final_slot"]:
            by_slot[item["final_slot"]].append(item)
            on_day[item["final_slot"][:10]].add(item["final_slot"])
    triples = []
    for day, windows in sorted(on_day.items()):
        for slots in combinations(sorted(windows), 3):
            rows = _choose(by_slot, slots)
            trials = _run([_to_exam(r) for r in rows], calendar) if rows else None
            triples.append(dict(date=day, slots=list(slots), trials=trials))
    require(triples and all(r["trials"] for r in triples), "No three-course witness for an occupied day")
    flagged = [r["ref"] for r in items if r["graduate_phrase"] or r["directs_undergraduates_elsewhere"]]
    first = triples[0]
    sensitivity = _choose(by_slot, first["slots"], flag=True)
    mixed = None
    for slot, entries in sorted(by_slot.items()):
        for a, b in combinations(entries, 2):
            if a["course"] != b["course"] and a["conflict_type"] != b["conflict_type"]:
                mixed = _run([_to_exam(a), _to_exam(b)], calendar)
                break
        if mixed:
            break
    require(mixed, "No common vs regular example")
    two_common = [Exam(str(n), "MATH " + str(n), "common", calendar["common"]["MATH " + str(n)])
                  for n in (1553, 1554)]
    ambiguous = _run(two_common, calendar)
    counts = dict(
        three_period_combinations=len(triples),
        represented_dates=sorted({r["date"] for r in triples}),
        flagged_examples=sum(any(e["key"] in flagged for e in r["trials"]["inputs"]) for r in triples),
        no_release_cases=sum(r["trials"]["outcomes"][0]["state"] ==
                             "no_resolution_in_supplied_alternatives" for r in triples),
        both_released_single_moves=sum(len(r["trials"]["outcomes"][-1]["moves"]) == 1 for r in triples),
    )
    return dict(summary=counts, triples=triples,
                first_without_two_language_flags=(_run([_to_exam(r) for r in sensitivity], calendar)
                                                  if sensitivity else None),
                first_mixed=mixed, two_common=ambiguous,
                evidence_type="public_schedules_with_hypothetical_portfolios",
                person_assignments=None, reserved_rooms=None, authorized_reschedules=None,
                verified_incident=None, pass_95=None)
