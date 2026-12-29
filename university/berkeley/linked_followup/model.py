"""Select one clock per section and one complete route per protected demand."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from itertools import product
from time import monotonic

from ortools.sat.python import cp_model

from ..econ_grid import cohort, evidence
from ..econ_solver import calendar
from ..retime_grid import overlap
from .source import CFG, DISC, POLICIES, require, sources
from . import screen


@dataclass(frozen=True)
class Route:
    path: str
    resources: tuple
    profile: tuple


def resource(k, minute):
    return k + "@" + str(minute)


def service(lessons, gap):
    daily = defaultdict(list)
    for session in lessons:
        for d in session.days:
            daily[d].append(session)
    peak = adjacent = continuous = outside = 0
    for day in daily.values():
        day.sort(key=lambda c: c.start)
        peak = max(peak, sum(c.end - c.start for c in day))
        head = day[0].start
        for i, now in enumerate(day):
            outside += (max(0, min(now.end, 540) - now.start)
                        + max(0, now.end - max(now.start, 1020)))
            if i:
                last = day[i - 1]
                pause = now.start - last.end
                if pause < 0 or (now.place != last.place and pause < gap):
                    return None
                if pause > 10:
                    head = now.start
                if pause < 20 and now.end - now.start >= 75 and last.end - last.start >= 75:
                    adjacent += 1
            continuous = max(continuous, now.end - head)
    return peak, adjacent, continuous, outside


def protects(before, after, mode):
    require(mode in POLICIES, "Unknown protection")
    n = 4 if mode == "edge_guard" else 2
    return all(a <= b for a, b in zip(after[:n], before[:n], strict=True))


def credits(case, pair, mode):
    old = calendar(case["policy"])
    full = screen.before_discussions(pair, case["policy"])
    staff = defaultdict(list)
    for k, value in old.items():
        for key in value.credits:
            staff[key].append(k)
    for entries in staff.values():
        original = service([old[k] for k in entries], case["gap"])
        candidate = service([full[k] for k in entries], case["gap"])
        if candidate is None or not protects(original, candidate, mode):
            return False
    return True


def objective(n, added, later, changes):
    return (added * (n + 1) - later) * (2 * n + len(DISC) + 1) - changes


@lru_cache(maxsize=1200)
def options(group, policy, gap, pair):
    events = screen.before_discussions(pair, policy)
    current = screen.lectures(pair)[1]
    subjects = evidence()[1]
    required = [subjects[c]["lecture_ccn"] for c in group]
    if len(required) == 2 and overlap(*(current[k] for k in required)):
        return ()
    menus = [subjects[c]["discussion_ccns"] or [subjects[c]["lecture_ccn"]] for c in group]
    choices = screen.admitted()
    paths = []
    for code in product(*menus):
        needed = tuple(dict.fromkeys(required + list(code)))
        if any(not events[k].capacity for k in needed):
            continue
        dynamic = [k for k in needed if k in choices]
        for starts in product(*(choices[k] for k in dynamic)):
            moved = {
                k: screen.moved(policy, k, sources()[0][k]["meetings"][0]["days"], t)
                for k, t in zip(dynamic, starts, strict=True)
            }
            profile = service([moved.get(k, events[k]) for k in needed], gap)
            if profile is None:
                continue
            used = tuple(resource(k, moved[k].begin) if k in moved else k for k in needed)
            paths.append(Route("+".join(code), used, profile))
    return tuple(paths)


def population(case, pair, mode, plan):
    policy, gap = case["policy"], case["gap"]
    people = defaultdict(int)
    for (_, group, _), path in zip(cohort(case["pair_share"]), plan, strict=True):
        people[group, path] += 1
    old = calendar(policy)
    seats = {k: item.capacity for k, item in old.items() if k not in DISC}
    domains = {}
    for k, clocks in screen.admitted().items():
        domains[k] = {}
        for t in clocks:
            tag = resource(k, t)
            seats[tag] = old[k].capacity
            domains[k][tag] = int(t != old[k].begin)
    records = []
    for (group, former), amount in people.items():
        if former:
            required = {evidence()[1][c]["lecture_ccn"] for c in group}
            keys = sorted(required | set(former.split("+")))
            before = service([old[k] for k in keys], gap)
            require(before is not None, "Invalid incumbent route")
        routes = []
        for path in options(group, policy, gap, pair):
            if former and not protects(before, path.profile, mode):
                continue
            late = int(bool(former) and path.profile[3] > before[3])
            changes = sum(x != y for x, y in zip(former.split("+"), path.path.split("+"),
                                                   strict=True)) if former else 0
            reward = objective(case["N"], int(not former), late, changes)
            routes.append((path.path, path.resources, reward))
        records.append((group, former, amount, routes))
    return seats, domains, records


def pack(seats, domains, records):
    """All students in a bucket have identical demands, prior paths and limits."""
    model = cp_model.CpModel()
    switches = {}
    terms = []
    for k, costs in domains.items():
        bits = []
        for option, fee in costs.items():
            require(option not in switches and option in seats, "Invalid clock resource")
            bit = model.new_bool_var(option)
            bits.append(bit)
            switches[option] = bit
            terms.append(-fee * bit)
            model.add_hint(bit, int(not fee))
        model.add_exactly_one(bits)
    load = defaultdict(list)
    choices = []
    for _, prior, quota, paths in records:
        row = []
        for label, resources, reward in paths:
            ub = min(quota, *(seats[k] for k in resources))
            q = model.new_int_var(0, ub, "")
            for k in resources:
                load[k].append(q)
            initial = prior == label and all(not domains[k][t] for k, pool in domains.items()
                                             for t in resources if t in pool)
            model.add_hint(q, ub if initial else 0)
            terms.append(q * reward)
            row.append((label, q))
        used = sum(q for _, q in row)
        if prior:
            model.add(used == quota)
        else:
            model.add(used <= quota)
        choices.append(row)
    for k, entries in load.items():
        model.add(sum(entries) <= seats[k] * switches.get(k, 1))
    model.maximize(sum(terms))
    engine = cp_model.CpSolver()
    params = engine.parameters
    params.num_search_workers = CFG["workers"]
    params.max_time_in_seconds = CFG["solver_seconds"]
    params.max_memory_in_mb = CFG["memory_mib"]
    params.random_seed = CFG["seed"]
    answer = engine.solve(model)
    require(answer != cp_model.MODEL_INVALID, "Invalid model " + model.validate())
    found = answer in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    log = dict(status=engine.status_name(answer), variables=len(model.proto.variables),
               constraints=len(model.proto.constraints), groups=len(records),
               conflicts=engine.num_conflicts, branches=engine.num_branches,
               engine_s=engine.wall_time, objective=round(engine.objective_value) if found else None,
               bound=engine.best_objective_bound if found else None)
    if not found:
        return None, log
    selected = {k: next(t for t in costs if engine.value(switches[t]))
                for k, costs in domains.items()}
    edits = []
    for (group, prior, _, _), row in zip(records, choices, strict=True):
        for label, q in row:
            if prior != label and engine.value(q):
                edits.append([list(group), prior, label, engine.value(q)])
    return (selected, sorted(edits)), log


def solve(case, pair, mode, original):
    begin = monotonic()
    require(not screen.lecture_veto(pair) and credits(case, pair, mode), "Invalid lecture")
    data = population(case, pair, mode, original)
    answer, log = pack(*data)
    outcome = None
    if answer is not None:
        selected, edits = answer
        outcome = dict(discussions={k: int(slot.split("@")[1]) for k, slot in selected.items()},
                       changes=edits)
    log["total_s"] = monotonic() - begin
    return outcome, log
