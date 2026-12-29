"""Independent rebuild of protected discussion choices and every complete membership."""
from __future__ import annotations

from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations

from ...campus.protocol import digest
from ..linked_followup import audit, calendar_check as cc
from ..linked_followup.source import evidence, require, sources
from . import certificate, review_calendar as timing
from .panel import A, M, MEASURES


def weighted(freq):
    """Nearest-rank p90/p95. Median averages the two center values for even n."""
    total = sum(freq.values())
    require(total > 0 and all(n > 0 for n in freq.values()), "Empty distribution")
    ordered = sorted(freq)

    def at(rank):
        count = 0
        for k in ordered:
            count += freq[k]
            if count >= rank:
                return k
        raise ValueError("Invalid percentile")

    return dict(n=total, mean=round(sum(v*n for v, n in freq.items())/total, 5),
                median=(at((total+1)//2)+at((total+2)//2))/2,
                p90=at((90*total+99)//100), p95=at((95*total+99)//100), maximum=ordered[-1])


def paired(rows):
    summary = {}
    for field in MEASURES:
        before, after, delta = Counter(), Counter(), Counter()
        for a, b, n in rows:
            before[a[field]] += n
            after[b[field]] += n
            delta[b[field]-a[field]] += n
        summary[field] = dict(before=weighted(before), after=weighted(after), delta=weighted(delta),
                              better=sum(v for k, v in delta.items() if k < 0),
                              worse=sum(v for k, v in delta.items() if k > 0))
    return summary


@lru_cache(maxsize=90_000)
def inspect_path(pair, clocks, arm, group, selected):
    required, options = audit.section_menu(group)
    require(all(k in menu for k, menu in zip(selected, options, strict=True)), "Mixed associated sections")
    require(len(required) == 1 or all(cc.lecture_data(pair)[1][k] for k in required),
            "Unobserved paired examination")
    require(all(frozenset(c) not in cc.check_exams(pair) for c in combinations(required, 2)),
            "Changed coupled exam")
    ids = tuple(sorted(set(required).union(selected)))
    timetable = timing.timetable(pair, clocks, arm)
    values = timing.measurements([entry for k in ids for entry in timetable[k]])
    return ids, values


@lru_cache(maxsize=12)
def origin_projection(origin):
    original = timing.reference(origin)
    catalog = evidence()[1]
    rooms = cc.checked_caps(origin.policy)
    owned = set(catalog["ECON 140"]["discussion_ccns"]) | set(catalog["ECON 100A"]["discussion_ccns"])
    affected = defaultdict(list)
    complete = Counter()
    cohort = Counter()
    registrations = Counter()
    usage = Counter()
    initial = {}
    ids = set()
    for i, ((student, group, _), path) in enumerate(zip(origin.roster, origin.assignments, strict=True)):
        require(student not in ids, "Repeated person")
        ids.add(student)
        cohort[group] += 1
        registrations.update(group)
        if not path:
            continue
        complete[group] += 1
        role = group, tuple(path.split("+"))
        if role not in initial:
            initial[role] = inspect_path(origin.pair, origin.clocks, original, *role)
        sections, measures = initial[role]
        require(measures is not None, "Prior service absent")
        usage.update(sections)
        if A in sections or M in sections:
            affected[role].append(i)
    require(registrations == {name: item["enrolled"] for name, item in catalog.items()}
            and all(usage[k] <= rooms[k] for k in usage),
            "Lost demand or invalid prior capacity")
    data = []
    options = {}
    for key, indexes in sorted(affected.items()):
        group, prior = key
        idx = group.index("ECON 140") if "ECON 140" in group else group.index("ECON 100A")
        k = prior[idx]
        require(k in owned, "Unrecognized linked assignment")
        choices = tuple(sorted(catalog["ECON 140"]["discussion_ccns"])) if M in initial[key][0] else (k,)
        options[key] = (idx, choices)
        data.append((key, indexes, k))
    groups = [dict(courses=list(g), N=count, complete=complete[g], shortfall=count-complete[g],
                   simulated_group_line=100*complete[g] >= 95*count) for g, count in sorted(cohort.items())]
    return data, {k: rooms[k] for k in owned}, initial, options, groups, usage


def options(origin, arm):
    data, seats, initial, menus, _, _ = origin_projection(origin)
    rows, penalties = [], []
    fixed_blocked = Counter()
    for key, ids, original in data:
        allowed, costs = {}, {}
        group, prior = key
        idx, options = menus[key]
        previous = initial[key][1]
        for seat in options:
            if not seats[seat]:
                continue
            new = prior[:idx] + (seat,) + prior[idx+1:]
            _, after = inspect_path(origin.pair, origin.clocks, arm, group, new)
            reason = None
            if after is None:
                reason = "attendance"
            elif any(previous[s] < after[s] for s in timing.guards(origin.mode)):
                reason = "protection"
            if reason is not None:
                if seat == original:
                    fixed_blocked[reason] += len(ids)
                continue
            worse = any(previous[name] < after[name] for name in MEASURES)
            costs[seat] = int(seat != original) + (len(origin.assignments)+1 if worse else 0)
            allowed[seat] = new
        penalties.append(costs)
        rows.append(allowed)
    return rows, penalties, dict(fixed_blocked)


def rebuild(origin, flow, routes):
    assignments = list(origin.assignments)
    projection = origin_projection(origin)[0]
    for ((_, ids, _), decisions, menu) in zip(projection, flow, routes, strict=True):
        locations = iter(ids)
        for seat in sorted(decisions):
            for _ in range(decisions[seat]):
                assignments[next(locations)] = "+".join(menu[seat])
        require(next(locations, None) is None, "Cannot treat a partial flow as a repair")
    return assignments


def audit_assignment(origin, arm, assignments, total_cost):
    """Revisit every ID, including outside the network and every originally blank membership."""
    _, _, initial, _, groups, old_use = origin_projection(origin)
    changes, late, adverse, moves = 0, 0, 0, 0
    usage = Counter()
    cases = Counter()
    complete = Counter()
    rows = zip(origin.roster, origin.assignments, assignments, strict=True)
    for (_, group, _), prior, current in rows:
        require(bool(current) == bool(prior), "Lost or replaced an incumbent")
        if not prior:
            continue
        complete[group] += 1
        new, old = tuple(current.split("+")), tuple(prior.split("+"))
        for c, first, last in zip(group, old, new, strict=True):
            require(first == last or c == "ECON 140", "Unregistered move")
        cases[group, old, new] += 1
    before = timing.timetable(origin.pair, origin.clocks, timing.reference(origin))
    after = timing.timetable(origin.pair, origin.clocks, arm)
    comparisons = []
    for (group, previous, current), n in cases.items():
        _, earlier = initial[group, previous]
        needed, now = inspect_path(origin.pair, origin.clocks, arm, group, current)
        require(now is not None and all(now[k] <= earlier[k] for k in timing.guards(origin.mode)),
                "Broken welfare guard or infeasible attendance")
        changes += n * int(previous != current or any(before[k] != after[k] for k in needed))
        moves += n * int(previous != current)
        late += n * int(earlier["latest_finish"] < now["latest_finish"])
        adverse += n * int(any(earlier[k] < now[k] for k in MEASURES))
        comparisons.append((earlier, now, n))
        for k in needed:
            usage[k] += n
    limits = cc.checked_caps(origin.policy)
    require(all(usage[k] <= limits[k] and (usage[k] == old_use[k] or sources()[0][k]["parent"] == M)
                for k in limits), "Nontransferable use changed")
    require(all(complete[tuple(g["courses"])] == g["complete"] for g in groups)
            and sum(complete.values()) == sum(map(bool, origin.assignments)), "Changed group service")
    require(total_cost == moves+(len(assignments)+1)*adverse, "Changed disruption objective")
    metrics = paired(comparisons)
    counts = dict(conditional_K=sum(complete.values()), groups_below=sum(not x["simulated_group_line"] for x in groups),
                  changed_students=changes, changed_discussions=moves, students_later=late, students_adverse=adverse,
                  students_more_long_gaps=metrics["long_gaps"]["worse"], students_peak_p95=metrics["peak"]["after"]["p95"],
                  assignment_hash=digest(assignments), use_hash=digest(sorted(usage.items())))
    return counts, metrics, groups


def verify(origin, arm, attempt):
    veto, calendar, staff = timing.evaluate(origin, arm)
    require(digest(attempt["veto"]) == digest(veto), "Room, travel or teaching mismatch")
    details = dict(calendar=calendar, teachers=paired(staff))
    summary = dict(gap=calendar["gap_min"], crossing=calendar["interbuilding"],
                   staff_later=calendar["late_staff"], staff_long_gap_change=calendar["long_gap_delta"],
                   staff_peak_p95=details["teachers"]["peak"]["after"]["p95"],
                   conditional_K=None, no_measured_loss=None, K=None, pass_95=None)
    state = None
    if veto["rooms"]:
        state = "room_overlap"
    elif veto["staff"]:
        state = "teaching_conflict"
    elif veto["staff_guard"]:
        state = "teaching_guard"
    elif arm.location:
        state = "outside_eligibility_unknown" if arm.location == "to_wheeler_150" else "capacity_unknown"
    if state:
        require(attempt["flow"] is None, "Unregistered assignment")
    else:
        proof = attempt["flow"]
        require(type(proof) is dict, "Missing flow")
        projection, caps = origin_projection(origin)[:2]
        counts = [len(ids) for _, ids, _ in projection]
        prior = [k for _, _, k in projection]
        routes, costs, blocked = options(origin, arm)
        choices, cut = certificate.check(counts, caps, costs, prior, proof)
        details["cut"] = cut
        summary.update(deficit=cut["deficit"], no_option=cut["empty_menus"],
                       fixed_attendance=blocked.get("attendance", 0),
                       fixed_guard=blocked.get("protection", 0))
        require(0 <= cut["empty_menus"] <= cut["deficit"] <= sum(blocked.values()),
                "Shortfall out of bounds")
        if cut["deficit"]:
            state = "membership_shortfall"
        else:
            assignments = rebuild(origin, choices, routes)
            counts, details["students"], details["groups"] = audit_assignment(origin, arm, assignments, proof["cost"])
            summary.update(counts)
            summary["no_measured_loss"] = not (veto["staff_adverse"] or counts["students_adverse"])
            state = "conditional_only"
    summary.update(state=state, replay=digest(details))
    return summary, details
