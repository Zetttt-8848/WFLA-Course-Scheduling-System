"""Independently read enrollment, original choices, changes and load from exported plans.

An individual can be in several reporting groups but enters each denominator once.
All certificates here concern additions to an already valid timetable. No result
from this tool constitutes a held-out acceptance trial.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import NamedTuple

from ..campus import metrics
from ..campus.audit import audit
from ..campus.protocol import cohort, digest, freeze, group_counts
from ..campus.schema import Invalid


# Measures that can worsen even with unchanged teacher times and an increased K.
GUARDS = ("adjacent_high", "high_same_day", "missed_meals", "long_gaps")
LOAD = (*GUARDS, "peak", "longest_run", "gap_minutes", "travel_minutes", "campus_changes",
        "building_changes", "early", "late", "days", "class_minutes", "unpopular",
        "async_minutes", "homework_minutes")
INDIVIDUAL = ("complete", "recovered", "graduating", "required", "at_least_one",
              "at_least_two", "one_primary", "assigned", "primary",
              "avoid_added_adjacency", "avoid_added_concentration",
              "avoid_added_missed_meals", "avoid_added_long_gaps", "avoid_peak_increase")
GROUP_PRIORITIES = ("worst_group_bp", "groups_with_completions", "groups_reaching_95")
PRIORITIES = (*INDIVIDUAL[:7], *GROUP_PRIORITIES, *INDIVIDUAL[7:])


def demand(condition, message):
    if not condition:
        raise Invalid(message)


class Ledger(NamedTuple):
    report: dict
    loads: dict
    assignments: dict


@dataclass
class Inputs:
    people: dict
    affected: frozenset
    manifest: dict
    base: Ledger
    baseline_hash: str


def read(doc, plan, manifest, affected):
    result = audit(doc, plan, manifest, affected)
    if not result["valid"]:
        codes = sorted({r["code"] for r in result["errors"]})
        raise Invalid("Timetable audit failed: " + ", ".join(codes[:4]))
    demand(result["N"] == manifest["N"] and result["hard_violations"] == 0, "Changed roster")
    return Ledger(result, metrics.measure(doc, result), plan["assignments"])


def prepare(doc, before, *, affected=(), variant="development"):
    manifest = freeze(doc, variant=variant)
    people = cohort(doc)[0]
    affected = tuple(affected)
    demand(len(affected) == len(set(affected)) and set(affected) <= people.keys(),
           "Check the affected roster against the frozen demand")
    demand(manifest["N"] > 0, "No demand population to extend")
    frozen = frozenset(affected)
    base = read(doc, before, manifest, frozen)
    return Inputs(people, frozen, manifest, base, digest(before))


def entries(assigned):
    """Keep request, course label and all section IDs. Sequence order has no meaning."""
    return Counter((request, item["course"], tuple(sorted(item["sections"])))
                   for request, selections in assigned.items() for item in selections)


def overview(source, context):
    rows = source.report["outcomes"]
    counts = Counter(v["assigned"] for v in rows.values())
    original = Counter(v["first_choices"] for v in rows.values())
    demand(sum(counts.values()) == sum(original.values()) == context.manifest["N"], "Missing person")
    # Without declared ranking in a larger choice set the protocol uses the
    # first count entries. Keep this convention visible in any primary metric.
    inferred = set()
    unknown = 0
    complete, partial, recipients, units, primary = 0, 0, 0, 0, 0
    for uid, person in context.people.items():
        row = rows[uid]
        requirements = person.get("requests", [])
        if any("primary" not in r and len(r["courses"]) > r.get("count", 1) for r in requirements):
            inferred.add(uid)
        unknown += bool(person.get("incomplete") or not requirements)
        awards = source.assignments[uid]
        actual = sum(len(selection) for selection in awards.values())
        by_id = {r["id"]: set(r.get("primary", r["courses"][:r.get("count", 1)])) for r in requirements}
        got = sum(item["course"] in by_id[r] for r, group in awards.items() for item in group)
        demand(actual == row["assigned"] and got == row["first_choices"] and
               actual-got == row["approved_alternatives"], "Enrollment breakdown mismatch")
        complete += bool(row["complete"])
        partial += bool(actual and not row["complete"])
        units += actual
        recipients += bool(actual)
        primary += got
    n = len(rows)
    demand(complete == source.report["K"] and n == counts[0] + partial + complete
           and n == recipients + counts[0] and units == primary + source.report["approved_alternatives"],
           "Inconsistent coverage totals")
    return dict(N=n, K=complete, zero=counts[0], one=counts[1], partial=partial,
                zero_primary=original[0], one_primary=original[1], assigned_units=units,
                first_choices=primary, approved_alternatives=units-primary,
                required_met=source.report["required_met"], required=source.report["required"],
                incomplete_information=unknown, inferred_primary_people=len(inferred),
                assigned_bins={str(k): v for k, v in sorted(counts.items())},
                primary_bins={str(k): v for k, v in sorted(original.items())})


def access_groups(context, left, right):
    """Use the same overlapping membership rules as the campus-wide audit.

    'one' is exact. It can include a complete student with one requested
    course. No group is dropped because it is small or has zero service.
    """
    def counts(tally):
        marks = {u: {"complete": bool(v)} for u, v in tally.items()}
        return {(r["axis"], tuple(r["labels"])): (r["K"], r["N"])
                for r in group_counts(context.people, marks, context.affected)}

    fields = {}
    for when, values in (("before", left), ("after", right)):
        for key, field, eq in (("K", "complete", True), ("zero", "assigned", 0),
                               ("one", "assigned", 1), ("zero_primary", "first_choices", 0)):
            fields[when+"_"+key] = counts({u: row[field] == eq for u, row in values.items()})
    rows = []
    for (axis, labels), (_, total) in fields["before_K"].items():
        group = (axis, labels)
        demand(all(t[group][1] == total for t in fields.values()), "A group denominator changed")
        row = {k: field[group][0] for k, field in fields.items()}
        demand(row["after_K"] >= row["before_K"] and row["before_zero"] >= row["after_zero"]
               and row["before_zero_primary"] >= row["after_zero_primary"], "A group lost coverage")
        rows.append(dict(axis=axis, labels=list(labels), N=total, **row,
                         first_service=row["before_zero"]-row["after_zero"],
                         new_complete=row["after_K"]-row["before_K"]))
    return sorted(rows, key=lambda r: (r["after_K"]/r["N"], -r["N"], r["axis"], r["labels"]))


def _risks(earlier, later):
    return tuple(max(0, later[k]-earlier[k]) for k in (*GUARDS, "peak"))


def score(context, after):
    """Reconstruct the objective vector from audited person-level records."""
    s = after.report
    values = list(s["outcomes"].items())
    loads = after.loads["student"]["people"]
    previous = context.base.loads["student"]["people"]
    increases = [_risks(previous[u], loads[u]) for u, _ in values]
    groups = s["groups"]
    return (s["K"], sum(r["complete"] for u, r in values if u in context.affected),
            sum(r["complete"] for u, r in values if context.people[u].get("graduating")),
            s["required_met"], sum(r["assigned"] > 0 for u, r in values),
            sum(r["assigned"] >= 2 for u, r in values), sum(r["first_choices"] > 0 for u, r in values),
            min(10000*g["K"]//g["N"] for g in groups), sum(g["K"] > 0 for g in groups),
            sum(100*g["K"] >= 95*g["N"] for g in groups),
            sum(r["assigned"] for u, r in values), s["first_choices"],
            *(-sum(v) for v in zip(*increases, strict=True)))


def protect(context, proposed, *, guard):
    """Recheck actual receipts, teachers and every old course, independently of route variables."""
    base = context.base
    demand(base.assignments.keys() == proposed.assignments.keys() == context.people.keys(),
           "Changed assignment roster")
    demand(proposed.loads["instructor"] == base.loads["instructor"] and
           base.report["taught"] == proposed.report["taught"] and
           base.report["events"] == proposed.report["events"], "Teaching schedule changed")
    for uid in context.people:
        earlier = base.report["outcomes"][uid]
        later = proposed.report["outcomes"][uid]
        demand(entries(base.assignments[uid]) <= entries(proposed.assignments[uid]),
               "Existing enrollment was removed or exchanged")
        demand(all(earlier[k] <= later[k] for k in ("complete", "required_met", "assigned", "credits",
                                                   "first_choices", "approved_alternatives")),
               "An individual academic position deteriorated")
        if guard:
            a, b = [v.loads["student"]["people"][uid] for v in (base, proposed)]
            demand(all(a[k] >= b[k] for k in GUARDS), "A personal workload protection was broken")
    demand(score(context, proposed) >= score(context, base), "Aggregate priority declined")


def evaluate(doc, before, after, *, guard=True, affected=(), variant="development", detail=True):
    """Reconstruct the allocation independently. The detailed result belongs only on the local machine."""
    context = prepare(doc, before, affected=affected, variant=variant)
    return _compare(doc, before, after, context, guard=guard, detail=detail)


def _compare(doc, before, after, context, *, guard, detail):
    demand(type(guard) is bool, "guard must be a boolean")
    demand(digest(before) == context.baseline_hash, "Changed reference plan")
    demand(before["open"] == after["open"] and before["input_hash"] == after["input_hash"] == digest(doc),
           "A meeting, section, or input changed")
    proposed = read(doc, after, context.manifest, context.affected)
    protect(context, proposed, guard=guard)
    old = context.base
    left, right = old.report["outcomes"], proposed.report["outcomes"]
    changed = sorted(uid for uid in left if left[uid]["assigned"] < right[uid]["assigned"])
    first = [u for u in changed if not left[u]["assigned"]]
    newly = [u for u in changed if right[u]["complete"] and not left[u]["complete"]]
    restored = [u for u in newly if u in context.affected]
    demand(len(newly) == proposed.report["K"]-old.report["K"], "New completions disagree")
    head = dict(school_id=doc["school_id"], term=doc["term"], scenario_id=doc["scenario_id"],
                evidence_type=doc["evidence_type"], pass_95=None, guard=guard,
                input_hash=digest(doc), before_hash=digest(before), after_hash=digest(after),
                before=overview(old, context), after=overview(proposed, context), changed=len(changed),
                first_service=len(first), new_complete=len(newly), newly_unserved=0,
                added_recoveries=len(restored), affected=len(context.affected),
                recovered=sum(right[u]["complete"] for u in context.affected),
                same_teaching_assignments=True, hard_violations=0,
                priorities=dict(zip(PRIORITIES, score(context, proposed), strict=True)))
    demand(len(first) == head["before"]["zero"]-head["after"]["zero"], "First service count disagrees")
    if not detail:
        return head

    students = [s.loads["student"]["people"] for s in (old, proposed)]
    teachers = [s.loads["instructor"]["people"] for s in (old, proposed)]
    joint = sorted(u for u in left if left[u]["complete"] and right[u]["complete"])
    head.update(groups=proposed.report["groups"], earlier_groups=old.report["groups"],
                access_groups=access_groups(context, left, right),
                modified_ids=changed, first_service_ids=first, completed_now_ids=newly, restored_ids=restored)
    groups = (("everyone", students, sorted(left), LOAD), ("changed", students, changed, LOAD),
              ("first_service", students, first, LOAD), ("joint_complete", students, joint, LOAD),
              ("instructors", teachers, sorted(teachers[0]), metrics.METRICS))
    head["paired"] = {
        label: {key: metrics.paired(*data, ids, key) for key in keys} for label, data, ids, keys in groups
    }
    head["summary"] = {role: {which: ledger.loads[role]["all"] for ledger, which in
                              ((old, "before"), (proposed, "after"))} for role in ("student", "instructor")}
    return head
