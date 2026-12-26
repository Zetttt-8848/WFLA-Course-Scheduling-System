"""Conditional CBTF service ceilings on a shared day ledger with a checkable cut."""
from __future__ import annotations

from collections import Counter, defaultdict, deque
from datetime import date
import json

from . import berkeley_cbtf as facts


def opportunities(*,include_retakes=False,stat20_end="calendar",excluded_dates=()):
    """Group windows by attempt, so four CS 61A retake releases share the same demand."""
    if stat20_end not in ("calendar","syllabus"):
        raise ValueError("Unknown STAT 20 evidence branch")
    exclude = {date.fromisoformat(d).isoformat() for d in excluded_dates}
    groups = defaultdict(set)
    for w in facts.windows():
        if w["retake"] and not include_retakes:
            continue
        end = w["conflicting_syllabus_end"] if stat20_end=="syllabus" and w["conflicting_syllabus_end"] else w["last"]
        groups[w["attempt_group"]].update(d for d in w["weekday_candidates"] if d<=end and d not in exclude)
    return {k:tuple(sorted(v)) for k,v in groups.items()}


def day_ceiling(*,pool="regular",assigned_seats=None,percent=100):
    """Homogeneous demand, one seat occupied through check-in and test. No crossover of pools."""
    b = facts.booking()
    if pool not in ("regular","reduced_distraction") or type(percent) is not int or percent not in (100,150,200):
        raise ValueError("Choose a published seat class and time factor")
    count = b[pool+"_seats"]
    if assigned_seats is None:
        assigned_seats = count
    if type(assigned_seats) is not int or not 0<=assigned_seats<=count:
        raise ValueError("Assigned seat assumption outside nominal pool")
    def minute(value):
        hour,minute = map(int,value.split(":"))
        return 60*hour+minute
    available = minute(b["end"])-minute(b["start"])
    minutes = b["normal_exam_minutes"]*percent//100 + b["check_in_before_minutes"]
    daily = assigned_seats*(available//minutes)
    return dict(pool=pool,assigned_seats=assigned_seats,time_percent=percent,minutes_open=available,
                occupied_minutes_per_attempt=minutes,attempts_per_seat_per_day=available//minutes,
                daily_ceiling=daily,observed_demand=None,authorized_supply=None)


def _integer(x):
    return type(x) is int and x>=0


def allocate(eligible,demand,capacity):
    """Integral relaxed service by eligible group and day. Neither people nor clocks are assigned."""
    if (set(eligible)!=set(demand) or not all(map(_integer,demand.values()))
            or not all(map(_integer,capacity.values()))):
        raise ValueError("Each group needs a nonnegative whole demand and each day a whole capacity")
    total = sum(demand.values())
    src,sink = ("origin",),("sink",)
    residual = defaultdict(dict)

    def edge(u,v,value):
        residual[u][v] = value
        residual[v][u] = 0

    for g,days in eligible.items():
        edge(src,("group",g),demand[g])
        if len(set(days))!=len(days) or not set(days)<=capacity.keys():
            raise ValueError("Unrecognized or duplicate eligible day")
        for d in days:
            edge(("group",g),("day",d),total+1)
    for d,n in capacity.items():
        edge(("day",d),sink,n)
    served = 0
    while True:
        parent = {src:None}
        queue = deque([src])
        while queue and sink not in parent:
            u = queue.popleft()
            for v,size in residual[u].items():
                if size and v not in parent:
                    parent[v] = u
                    queue.append(v)
        if sink not in parent:
            break
        path = []
        v = sink
        while v!=src:
            path.append((parent[v],v))
            v = parent[v]
        delta = min(residual[u][v] for u,v in path)
        for u,v in path:
            residual[u][v] -= delta
            residual[v][u] += delta
        served += delta
    witness = [dict(group=g,day=d,attempts=residual[("day",d)][("group",g)])
               for g,days in eligible.items() for d in days if residual[("day",d)][("group",g)]]
    subset = sorted(g for g in demand if ("group",g) in parent)
    dates = sorted({d for g in subset for d in eligible[g]})
    cut = dict(groups=subset,days=dates,requested=sum(demand[g] for g in subset),
               seats=sum(capacity[d] for d in dates))
    result = dict(requested=total,served=served,shortfall=total-served,allocation=witness,cut=cut)
    verify(eligible,demand,capacity,result)
    return result


def verify(eligible,demand,capacity,result):
    """Direct arithmetic check of a feasible service ledger and a matching upper bound."""
    per_day,per_group = Counter(),Counter()
    used = set()
    for row in result["allocation"]:
        g,d,n = row["group"],row["day"],row["attempts"]
        if (not _integer(n) or not n or g not in eligible or d not in eligible[g] or (g,d) in used):
            raise ValueError("Bad group-day allocation")
        used.add((g,d))
        per_day[d] += n
        per_group[g] += n
    if any(n>capacity[d] for d,n in per_day.items()) or any(n>demand[g] for g,n in per_group.items()):
        raise ValueError("Exceeded day or group capacity")
    cut = result["cut"]
    keys = set(cut["groups"])
    if not keys<=demand.keys() or len(keys)!=len(cut["groups"]):
        raise ValueError("Unknown cut group")
    days = {d for g in keys for d in eligible[g]}
    upper = sum(capacity[d] for d in days)
    required = sum(demand[g] for g in keys)
    total = sum(demand.values())
    if (sorted(days)!=cut["days"] or upper!=cut["seats"] or required!=cut["requested"]
            or required<upper or total!=result["requested"] or total-required+upper!=result["served"]
            or sum(per_day.values())!=result["served"] or required-upper!=result["shortfall"]):
        raise ValueError("Upper bound differs from service ledger")
    return True


def equal_load(*,include_retakes=False,stat20_end="calendar",excluded_dates=(),pool="regular",
               assigned_seats=None,percent=100):
    """Maximum common integer demand in the pooled day relaxation, plus one-more cut."""
    excluded_dates = tuple(sorted(set(excluded_dates)))
    groups = opportunities(include_retakes=include_retakes,stat20_end=stat20_end,excluded_dates=excluded_dates)
    spec = day_ceiling(pool=pool,assigned_seats=assigned_seats,percent=percent)
    capacity = {d:spec["daily_ceiling"] for d in sorted({d for dates in groups.values() for d in dates})}

    def run(level):
        return allocate(groups,dict.fromkeys(groups,level),capacity)

    lo,hi = 0,sum(capacity.values())//len(groups)+1
    while lo+1<hi:
        mid = (lo+hi)//2
        if run(mid)["shortfall"]:
            hi = mid
        else:
            lo = mid
    good,bad = run(lo),run(hi)
    if good["shortfall"] or not bad["shortfall"]:
        raise ValueError("Uniform bounds do not meet")
    return dict(**spec,include_retakes=include_retakes,stat20_end=stat20_end,excluded_dates=excluded_dates,
                group_count=len(groups),candidate_days=len(capacity),nominal_seat_sessions=sum(capacity.values()),
                maximum_equal_attempts_per_group=lo,at_bound=good,one_more=bad,slot_level_assignment=None)


def summary():
    results = []
    for case in ({},{"assigned_seats":36},{"include_retakes":True},
                 {"include_retakes":True,"stat20_end":"syllabus"},
                 {"pool":"reduced_distraction","percent":150}):
        r = equal_load(**case)
        results.append(dict(assumptions=case,groups=r["group_count"],days=r["candidate_days"],
                            daily_ceiling=r["daily_ceiling"],equal_group_bound=r["maximum_equal_attempts_per_group"],
                            shortfall_at_one_more=r["one_more"]["shortfall"],cut_at_one_more=r["one_more"]["cut"]))
    return results


def progress_rows():
    yield dict(school_id="berkeley.edu",term="2026-fall",scenario_id="cbtf_shared_day_ceiling",
               run_id="berkeley-cbtf-bound-v1-20261226",evidence_type="public_simulation",
               artifact_path="university/policies/BERKELEY_CBTF_BOUND.md",status="reference_only",
               blocker="person_level_demand_and_live_booking_supply_unknown",coverage={"scenarios":summary()})


if __name__=="__main__":
    print(json.dumps(summary(),indent=2))
