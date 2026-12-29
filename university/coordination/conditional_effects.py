"""Count people with changed rights, coverage and burdens on the unfiltered roster."""
from __future__ import annotations

from collections import Counter

from ..campus import metrics, rest
from ..campus.protocol import cohort, digest
from . import conditional_panel as panel, conditional_rights as rights
from . import conditional_rights_check as independent
from .oracle import require

DAILY = ("intensity_minutes", "class_minutes", "high_same_day", "adjacent_high",
         "longest_run", "missed_meals", "gap_minutes", "travel_minutes", "unpopular")


def _changes(left, right, fields):
    report = {}
    for name in fields:
        a = {u: r[name] for u, r in left.items() if r[name] is not None}
        b = {u: r[name] for u, r in right.items() if r[name] is not None}
        matched = a.keys() & b.keys()
        up = sum(b[u] > a[u] for u in matched)
        down = sum(b[u] < a[u] for u in matched)
        report[name] = dict(compared=len(matched), higher=up, lower=down, same=len(matched)-up-down,
                            before_missing=len(left)-len(a), after_missing=len(right)-len(b),
                            lost_measure=len(a.keys()-b.keys()), new_measure=len(b.keys()-a.keys()))
    return report


def workloads(p, checked):
    """Compare recurring dates and full-term totals for both roles, including partial awards."""
    after = p.before if checked is p.baseline else metrics.measure(p.doc, checked, daily=True)
    roles = {}
    for role in ("student", "instructor"):
        before = p.before[role]
        changed = after[role]
        x, y = before["people"], changed["people"]
        require(x.keys() == y.keys(), "Changed workload denominator")
        a, b = ({(u, day): record for u, row in data.items() for day, record in row["daily"].items()}
                for data in (x, y))
        dates = a.keys() & b.keys()
        paired = _changes({k: a[k] for k in dates}, {k: b[k] for k in dates}, DAILY)
        roles[role] = dict(people=len(x), active_before=len(before["active_ids"]),
                           active_after=len(changed["active_ids"]),
                           term=_changes(x, y, (*metrics.METRICS, "meetings")),
                           shared_dates=len(dates), started=len(b.keys()-a.keys()),
                           stopped=len(a.keys()-b.keys()), paired_dates=paired,
                           peak_before=before["all"]["peak"], peak_after=changed["all"]["peak"],
                           guard_violators=sum(not independent._personal_guard(row, y[u])
                                               for u, row in x.items()))
    return dict(**roles, paired_hash=digest(after), guarded=independent.guards(p.before, after),
                standard_guard_losses=len(list(rest.losses(p.before, after))))


def _comparison(old, new, require_rids):
    removed, added = set(old.signed)-set(new.signed), set(new.signed)-set(old.signed)
    a = Counter(r for r, _, _ in old.signed)
    b = Counter(r for r, _, _ in new.signed)
    # A request can stay served while the chosen course or section changes.
    # Gross request losses count switches from one requirement to another.
    gone, gained = a-b, b-a
    return dict(removed_items=len(removed), added_items=len(added),
                lost_units=sum(gone.values()), gained_units=sum(gained.values()),
                lost_mandatory=sum(gone[k] for k in require_rids),
                gained_mandatory=sum(gained[k] for k in require_rids),
                changed=int(bool(removed or added)), full_changed=int(old.full and bool(removed or added)),
                partial_changed=int(not old.full and bool(removed or added)),
                partial_exchange=int(not old.full and bool(removed and added)),
                partial_revoked=int(not old.full and bool(removed)),
                additions_only=int(bool(added) and not removed),
                full_lost=int(old.full and not new.full), full_gained=int(not old.full and new.full))


def effects(p, plan, checked, *, domain=None, details=False):
    """Replay every enrolled item, request label and course component independent of solver sums."""
    require(checked["valid"] and not checked["hard_violations"] and set(plan["assignments"]) == p.members[0],
            "Incomplete or invalid award")
    if domain is not None:
        require(p.plan["open"] == plan["open"] and p.baseline["taught"] == checked["taught"]
                and set(domain) == p.members[0], "Changed fixed physical roster")
    effects = Counter()
    academic = {k: Counter(dict(up=0, down=0, before=0, after=0)) for k in rights.CRITERIA}
    lost, gained = set(), set()
    people = cohort(p.doc)[0]
    for uid in sorted(p.members[0]):
        person = people[uid]
        required = {r["id"] for r in person.get("requests", []) if r.get("mandatory", True)}
        first = independent._entry(p.plan["assignments"][uid], p.baseline["outcomes"][uid])
        last = independent._entry(plan["assignments"][uid], checked["outcomes"][uid])
        if domain is not None:
            require(first == domain[uid][0] and last in domain[uid],
                    "An immutable student, signed selection, academic floor or room changed")
        delta = _comparison(first, last, required)
        effects.update(delta)
        if delta["full_lost"]:
            lost.add(uid)
        if delta["full_gained"]:
            gained.add(uid)
        for name, a, b in zip(rights.CRITERIA, first.vector, last.vector, strict=True):
            academic[name].update(dict(up=int(b > a), down=int(b < a), before=a, after=b))
    totals = rights.sums(checked)
    require(totals == {k: v["after"] for k, v in academic.items()}
            and effects["gained_units"]-effects["lost_units"] == totals["request_units"]-p.baseline["first_choices"]
            - p.baseline["approved_alternatives"]
            and effects["gained_mandatory"]-effects["lost_mandatory"] == checked["required_met"]
            - p.baseline["required_met"], "Individual units do not reconcile")
    counts = panel.counts(p.members, checked)
    original = panel.counts(p.members, p.baseline)
    losses = [len(ids & lost) for ids in p.members]
    gains = [len(ids & gained) for ids in p.members]
    require(all(a-l+g == b for a, l, g, b in zip(original, losses, gains, counts, strict=True)),
            "Compensating complete counts or changed membership")
    return dict(totals=totals, counts=counts, losses=losses, gains=gains,
                groups_lower=sum(counts[g["index"]] < g["K"] for g in p.cells[1:]),
                groups_higher=sum(counts[g["index"]] > g["K"] for g in p.cells[1:]),
                people=dict(effects), criteria={k: dict(v) for k, v in academic.items()},
                workload=workloads(p, checked) if details else None)
