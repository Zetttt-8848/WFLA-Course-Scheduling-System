"""Recreate every person's paths from the historical v1 roles and aggregate edits."""
from __future__ import annotations

from collections import Counter, defaultdict
from fractions import Fraction
from functools import lru_cache
from itertools import combinations, product

from ...campus.protocol import digest
from ..econ_check import compare, distribution, eligible, stats
from ..econ_grid import cohort
from .source import DESIGN, DISC, POLICIES, evidence, require, sources
from . import calendar_check as cc


def restore(roster, original, edits):
    """Each edit names the equivalence class, a replacement and a count. No IDs."""
    require(type(edits) is list, "Missing assignment changes")
    ids = defaultdict(list)
    for i, ((_, group, _), old) in enumerate(zip(roster, original, strict=True)):
        ids[group, old].append(i)
    result = list(original)
    cursor = Counter()
    previous = None
    for edit in edits:
        require(type(edit) is list and len(edit) == 4, "Invalid assignment edit")
        subjects, old, new, n = edit
        require(type(subjects) is list and all(type(k) is str for k in subjects)
                and type(old) is type(new) is str and old != new and new
                and type(n) is int and n > 0, "Malformed or empty change")
        order = (tuple(subjects), old, new)
        require(previous is None or previous < order, "Duplicate or unordered change")
        previous = order
        key = (tuple(subjects), old)
        begin = cursor[key]
        cursor[key] += n
        require(cursor[key] <= len(ids[key]), "Edit exceeds original bucket")
        for idx in ids[key][begin:cursor[key]]:
            result[idx] = new
    return result


def check_origin(case, people, old):
    require(len(people) == case["N"] == len(old) and digest(people) == case["roster_hash"]
            and len({u for u, _, _ in people}) == len(people), "Roster changed")
    demand = Counter(c for _, g, _ in people for c in g)
    slots = Counter(k for _, _, keys in people for k in keys)
    require(sum(demand.values()) == DESIGN["expected_registrations"]
            and demand == {k: v["enrolled"] for k, v in evidence()[1].items()}, "Lost registration")
    for k, row in sources()[0].items():
        if row["component"] == "DIS" or not evidence()[1][row["course"]]["discussion_ccns"]:
            require(slots[k] == row["displayed"]["enrolled"], "Lost registration token")


@lru_cache(maxsize=64)
def section_menu(group):
    data = sources()[0]
    lectures = []
    menus = []
    for c in group:
        lecture, = [k for k, r in data.items() if r["course"] == c and r["component"] == "LEC"]
        children = sorted(k for k, r in data.items() if r["parent"] == lecture and r["component"] == "DIS")
        lectures.append(lecture)
        menus.append(children or [lecture])
    return tuple(lectures), tuple(tuple(m) for m in menus)


def plans(group, gap, pair, policy, selected=None):
    """Generate every course-complete route using the associated discussion IDs."""
    lectures, menus = section_menu(group)
    if any(frozenset(p) in cc.check_exams(pair) for p in combinations(lectures, 2)):
        return
    if len(lectures) > 1:
        require(all(cc.lecture_data(pair)[1][k] for k in lectures), "Unposted paired exam")
    caps = cc.checked_caps(policy)
    classes = cc.lecture_events(pair)
    available = cc.available() if selected is None else {k: (v,) for k, v in selected.items()}
    for labels in product(*menus):
        ids = tuple(sorted(set(lectures) | set(labels)))
        if not all(caps[k] > 0 for k in ids):
            continue
        dynamic = tuple(k for k in ids if k in DISC)
        for starts in product(*(available[k] for k in dynamic)):
            track = tuple(zip(dynamic, starts, strict=True))
            entries = [v for k in ids if k not in dynamic for v in classes[k]]
            for k, t in track:
                entries.extend(cc.times(k, t))
            metric = stats(entries, gap)
            if metric is not None:
                yield "+".join(labels), ids, track, metric


@lru_cache(maxsize=1200)
def variants(group, gap, pair, policy):
    return tuple(plans(group, gap, pair, policy))


def fixed_menu(group, gap, pair, policy, decisions):
    menu = {}
    for label, ids, chosen, metric in variants(group, gap, pair, policy):
        if all(decisions[k] == t for k, t in chosen):
            require(label not in menu, "Repeated route")
            menu[label] = (ids, metric)
    return menu


@lru_cache(maxsize=1200)
def former_metrics(group, gap, policy, old):
    return eligible(group, gap, policy)[0][old][1]


def shifted(previous, current):
    return sum(a != b for a, b in zip(previous.split("+"), current.split("+"), strict=True))


def objective(n, gain, worsened, registrations, sections):
    step = 2 * n + 7
    return (n + 1) * step * gain - step * worsened - registrations - sections


def check(case, pair, mode, old, result):
    require(mode in POLICIES and type(result) is dict and set(result) == {"changes", "discussions"},
            "Unknown policy or incomplete export")
    roster = cohort(case["pair_share"])
    check_origin(case, roster, old)
    plan = restore(roster, old, result["changes"])
    gap, policy = case["gap"], case["policy"]
    proposed = cc.rebuild(pair, result["discussions"])
    teachers = cc.check_faculty(pair, gap, mode)
    caps = cc.checked_caps(policy)
    groups = Counter(g for _, g, _ in roster)
    menus = {g: fixed_menu(g, gap, pair, policy, result["discussions"]) for g in groups}
    changes = {k for k in proposed if proposed[k] != cc.original()[k]}
    before, after, active = {}, {}, {}
    used, original, complete = Counter(), Counter(), Counter()
    moved_paths = changed_people = gained_paths = credits = 0
    for (u, group, _), a, b in zip(roster, old, plan, strict=True):
        require(not a or b, "Dropped protected student")
        if not b:
            continue
        require(b in menus[group], "Illegal course, component, calendar, travel or exam")
        needed, metric = menus[group][b]
        for k in needed:
            used[k] += 1
            require(used[k] <= caps[k], "Seat overrun in " + k)
        active[u] = metric
        complete[group] += 1
        credits += sum(evidence()[1][c]["units"] for c in group)
        if a:
            before[u] = former_metrics(group, gap, policy, a)
            after[u] = metric
            original[group] += 1
            moved_paths += shifted(a, b)
            changed_people += int(a != b or not changes.isdisjoint(needed))
        else:
            gained_paths += len(group)
    require(len(before) == sum(bool(a) for a in old), "Missing old student")
    metrics = compare(before, after, guarded=True)["metrics"]
    require(not any(metrics[name]["worse"] for name in cc.protected(mode)), "Individual guard failed")
    detail = []
    for g in sorted(groups):
        missing = groups[g] - complete[g]
        if not missing:
            reason = None
        elif not menus[g]:
            reason = "no_complete_path"
        elif all(any(used[k] == caps[k] for k in ids) for ids, _ in menus[g].values()):
            reason = "saturated_on_every_path"
        else:
            reason = "unassigned_with_available_route"
        detail.append(dict(courses=list(g), N=groups[g], prior=original[g], K=complete[g],
                           missing=missing, paths=len(menus[g]), cause=reason,
                           reaches_line=100 * complete[g] >= 95 * groups[g]))
    worst = min(detail, key=lambda r: Fraction(r["K"], r["N"]))
    sections = len(set(DISC) & changes)
    gain = len(active) - len(before)
    adverse = metrics["outside_9_17"]["worse"]
    known = teachers["blocked"]
    return dict(N=len(roster), base=len(before), conditional_K=len(active),
                conditional_gain=gain, new_registrations=gained_paths,
                changed_discussions=moved_paths, retimed_discussions=sections, later=adverse,
                changed_people=changed_people, lost=0, served_units=credits,
                served_requests=sum(len(g)*n for g, n in complete.items()),
                groups=detail, worst=worst, groups_below=sum(not g["reaches_line"] for g in detail),
                unknown_exams=sorted(k for k, v in cc.lecture_data(pair)[1].items() if v is None),
                objective=objective(len(roster), gain, adverse, moved_paths, sections),
                conditional_metrics=metrics,
                active={k: distribution(r[k] for r in active.values()) for k in next(iter(active.values()))},
                teachers=teachers, allocation_hash=digest(plan), seat_hash=digest(sorted(used.items())),
                events=digest(proposed), unused_sections=sum(used[k] == 0 for k in proposed),
                occupied=sum(used.values()), conflicts=sum(known.values()),
                checked_K=None if known else len(active), pass_95=None)
