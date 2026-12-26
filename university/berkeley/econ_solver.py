"""Integer packing of complete course packages. The unit of service is one synthetic person."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from itertools import product
from time import monotonic

from ortools.sat.python import cp_model

from ..policies import load_profiles, teaching_dates, berkeley_booking, berkeley_staff
from .econ_grid import DESIGN, evidence, cohort


def clock(t):
    return f"{t//60:02d}:{t%60:02d}"


def minute(label):
    h,m = map(int, label.split(":"))
    return h*60+m


@dataclass(frozen=True)
class Meeting:
    capacity: int
    days: frozenset
    room: str
    begin: int
    start: int
    end: int
    place: str
    credits: tuple


@dataclass(frozen=True)
class Route:
    keys: tuple
    resources: tuple
    peak: int
    adjacent: int


@lru_cache(maxsize=2)
def calendar(policy):
    if policy not in DESIGN["room_policy"]:
        raise ValueError("Unregistered room treatment")
    facts, _ = evidence()
    profile = load_profiles()[DESIGN["school_id"]]
    term = profile["calendar"]
    printed = {x["ccn"]: tuple(x["staff_keys"]) for x in berkeley_staff.credits() if x["pool"] == "econ"}
    records = {}
    ledger = defaultdict(list)
    for k, r in facts.items():
        a, = r["meetings"]
        slot = berkeley_booking.slot(a["days"], clock(a["start"]), clock(a["end"]))
        days = frozenset(teaching_dates(profile, a["days"],
              max(term["first"], a["first"] or term["first"]), min(term["last"], a["last"] or term["last"]),
              start=slot["start"], end=slot["room_end"]))
        virtual = a["room"] == "Internet/Online"
        location = a["room"]
        limit = r["displayed"]["limit"]
        if not virtual:
            sizes = DESIGN["unresolved_rooms"].get(location)
            if sizes:
                seats = 0 if policy == "isolate" else min(sizes["maximum"], sizes["rtl"], sizes["standard"])
            else:
                seats = r["room_ceiling_p61"]
            if seats is None:
                raise ValueError("Unknown classroom pressure")
            limit = min(seats, limit)
        record = Meeting(limit, days, location, a["start"], a["start"] if virtual else
                         minute(slot["usual_instruction_start"]), minute(slot["room_end"]),
                         location.rsplit(" ", 1)[0], printed[k])
        if not days or record.end <= record.start or not location:
            raise ValueError("Invalid room or dated event")
        records[k] = record
        # Fixed teaching commitments are not released by an unfilled seat.
        for d in days:
            if not virtual:
                ledger["room", location, d].append((record.begin, record.end))
            for role in record.credits:
                ledger["teaching", role, d].append((record.start, record.end))
    for role, spans in ledger.items():
        spans.sort()
        if any(b > c for (_, b), (c, _) in zip(spans, spans[1:])):
            raise ValueError(f"Conflicting posted resource {role}")
    return records


@lru_cache(maxsize=500)
def options(group, gap, policy):
    _, courses = evidence()
    events = calendar(policy)
    alternatives = [courses[c]["discussion_ccns"] or [courses[c]["lecture_ccn"]] for c in group]
    lectures = [courses[c]["lecture_ccn"] for c in group]
    out = []
    for keys in product(*alternatives):
        ids = tuple(dict.fromkeys(lectures + list(keys)))
        if any(events[k].capacity <= 0 for k in ids):
            continue
        by_day = defaultdict(list)
        for k in ids:
            for d in events[k].days:
                by_day[d].append(events[k])
        peak = adjacent = 0
        allowed = True
        for values in by_day.values():
            values.sort(key=lambda m: m.start)
            peak = max(peak, sum(m.end-m.start for m in values))
            for a,b in zip(values, values[1:]):
                pause = b.start - a.end
                if pause < (gap if a.place != b.place else 0):
                    allowed = False
                    break
                adjacent += int(a.end-a.start >= 75 and b.end-b.start >= 75 and pause < 20)
            if not allowed:
                break
        if allowed:
            out.append(Route(keys, ids, peak, adjacent))
    return tuple(out)


def signatures(case, prior=None):
    roster = cohort(case["pair_share"])
    groups = defaultdict(list)
    signatures = defaultdict(list)
    choice = {}
    for index, (_, group, _) in enumerate(roster):
        groups[group].append(index)
        if group not in choice:
            choice[group] = {r.keys: r for r in options(group, case["gap"], case["policy"])}
        if prior is None:
            signatures[group, None].append(index)
        elif prior[index]:
            r = choice[group][tuple(prior[index].split("+"))]
            signatures[group, (r.peak, r.adjacent)].append(index)
    return groups, signatures, choice


def pack(case, method, prior=None):
    begin = monotonic()
    if method not in DESIGN["normal_policies"] or (method == "coverage") != (prior is None):
        raise ValueError("Unexpected predecessor")
    guarded = method == "protected"
    model = cp_model.CpModel()
    cap = calendar(case["policy"])
    groups, types, choice = signatures(case, prior if guarded else None)
    occupied = defaultdict(list)
    served = defaultdict(list)
    packages = defaultdict(list)
    pair_terms, peaks, adjacencies = [], [], []
    for key, members in types.items():
        group, guard = key
        for route in choice[group].values():
            if guard and (route.peak > guard[0] or route.adjacent > guard[1]):
                continue
            maximum = min(len(members), *(cap[k].capacity for k in route.resources))
            count = model.new_int_var(0, maximum, "")
            for k in route.resources:
                occupied[k].append(count)
            served[group].append(count)
            packages[key].append((route, count))
            if len(group) > 1:
                pair_terms.append(count)
            peaks.append(count*route.peak)
            adjacencies.append(count*route.adjacent)
        assigned = sum(v for _,v in packages[key])
        if guard:
            model.add(assigned == len(members))
        else:
            model.add(assigned <= len(members))
    for ccn, values in occupied.items():
        model.add(sum(values) <= cap[ccn].capacity)

    total = sum(v for counts in served.values() for v in counts)
    if method == "coverage":
        model.maximize(total)
    elif method == "balance":
        model.add(total == sum(bool(x) for x in prior))
        # Distinct fractions with denominators <= m differ by at least 1/m².
        scale = max(map(len,groups.values()))**2 + 1
        floor = model.new_int_var(0, scale, "worst")
        for group, members in groups.items():
            model.add(floor*len(members) <= scale*sum(served[group]))
        model.maximize(floor*(case["N"]+1)+sum(pair_terms))
    else:
        bound = sum(len(ids)*key[1][1] for key, ids in types.items()) + 1
        model.minimize(sum(peaks)*bound + sum(adjacencies))

    if prior is not None:
        for key, members in types.items():
            counts = defaultdict(int)
            for i in members:
                counts[prior[i]] += 1
            for route, count in packages[key]:
                model.add_hint(count, counts["+".join(route.keys)])
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = DESIGN["solver_seconds_per_call"]
    solver.parameters.max_memory_in_mb = DESIGN["memory_mib"]
    solver.parameters.num_search_workers = DESIGN["workers"]
    solver.parameters.random_seed = DESIGN["seed"]
    started = monotonic()
    status = solver.solve(model)
    if status == cp_model.MODEL_INVALID:
        raise ValueError(model.validate())
    good = status in (cp_model.FEASIBLE, cp_model.OPTIMAL)
    log = dict(status=solver.status_name(status), variables=len(model.proto.variables),
               constraints=len(model.proto.constraints), signatures=len(types), groups=len(groups),
               engine_s=solver.wall_time, build_s=started-begin, branches=solver.num_branches,
               conflicts=solver.num_conflicts, objective=round(solver.objective_value) if good else None,
               bound=solver.best_objective_bound if good else None, fallback=False)
    if not good:
        if status == cp_model.INFEASIBLE:
            raise ValueError("Model fails even its known feasible fallback")
        log["fallback"] = True
        log["total_s"] = monotonic() - begin
        return (prior.copy() if prior is not None else [""]*case["N"]), log
    plan = [""]*case["N"]
    for key, members in types.items():
        counts = {"+".join(r.keys):solver.value(q) for r,q in packages[key]}
        order = []
        for i in members:
            if prior and prior[i] and counts.get(prior[i],0):
                plan[i] = prior[i]
                counts[prior[i]] -= 1
            else:
                order.append(i)
        j = 0
        for name, count in counts.items():
            for i in order[j:j+count]:
                plan[i] = name
            j += count
        if j > len(order) or guarded and j != len(order):
            raise ValueError("Package decoding failed")
    log["total_s"] = monotonic() - begin
    return plan, log
