"""Reconstruct a synthetic Econ allocation from its registration keys. No optimization imports."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, timedelta
from fractions import Fraction
from functools import lru_cache
from itertools import product, combinations
from statistics import mean, median

from ..campus.protocol import digest
from ..policies import load_profiles, berkeley_staff
from .econ_grid import DESIGN, evidence, cohort


def distribution(data):
    vals = sorted(data)
    n = len(vals)
    if not n:
        return None
    return dict(n=n, mean=round(mean(vals), 5), median=median(vals),
                p90=vals[(9*n-1)//10], p95=vals[(95*n-1)//100], maximum=vals[-1])


def stats(periods, gap):
    """Date, actual teaching start, end, building, course. Weekends and gaps are not imputed."""
    by_date = defaultdict(list)
    for d, start, end, building, code in periods:
        by_date[d].append((start,end,building,code))
    peak = adjacent = continuous = long_gaps = missed_lunch = changes = edge = 0
    daily_courses = 0
    for row in by_date.values():
        row.sort()
        peak = max(peak, sum(end-start for start,end,_,_ in row))
        daily_courses = max(daily_courses,len({v[-1] for v in row}))
        start_run = row[0][0]
        free = 690
        lunch = False
        for i,(a,b,room,_) in enumerate(row):
            edge += max(0,min(b,540)-a)+max(0,b-max(a,1020))
            if min(840,a)-free >= 30:
                lunch = True
            free = max(free,b)
            if i:
                x,y,other,_ = row[i-1]
                if a < y or (other != room and a-y < gap):
                    return None
                changes += int(room != other)
                adjacent += int(y-x>=75 and b-a>=75 and a-y<20)
                long_gaps += int(a-y>=90)
                if a-y>10:
                    start_run = a
            continuous = max(continuous,b-start_run)
        missed_lunch += int(not lunch and 840-free < 30)
    return dict(peak=peak, adjacent=adjacent, continuous=continuous, long_gaps=long_gaps,
                missed_lunch=missed_lunch, building_changes=changes, days=len(by_date),
                outside_9_17=edge, distinct_daily_courses=daily_courses)


@lru_cache(maxsize=2)
def resources(policy):
    sections, _ = evidence()
    profile = load_profiles()[DESIGN["school_id"]]["calendar"]
    if profile["overrides"] or profile["windows"] or policy not in DESIGN["room_policy"]:
        raise ValueError("Revisit the calendar source")
    first, last = (date.fromisoformat(profile[key]) for key in ("first", "last"))
    dates = [first+timedelta(days=i) for i in range((last-first).days+1)]
    dates = [d for d in dates if not any(p["first"]<=d.isoformat()<=p["last"] for p in profile["breaks"])]
    roles = {x["ccn"]:x["staff_keys"] for x in berkeley_staff.credits() if x["pool"]=="econ"}
    rooms, teachers = defaultdict(list),defaultdict(list)
    section_events, caps, gaps = {}, {}, Counter()
    for k,r in sections.items():
        m, = r["meetings"]
        place = m["room"]
        remote = place == "Internet/Online"
        if not place:
            raise ValueError("Missing location")
        limit = r["displayed"]["limit"]
        if not remote:
            if place in DESIGN["unresolved_rooms"]:
                t = DESIGN["unresolved_rooms"][place]
                limit = min(limit,t["maximum"],t["standard"],t["rtl"]) if policy=="lower_reported" else 0
            else:
                limit = min(limit,r["room_ceiling_p61"])
        caps[k] = limit
        gaps["assumed_dates"] += int(not (m["first"] and m["last"]))
        gaps["missing_credit_label"] += int(not roles[k])
        gaps["isolated"] += int(limit==0 and r["displayed"]["limit"]>0)
        start = m["start"]+(0 if remote else 10)
        end = m["end"]+int(m["end"]%60 in (29,59))
        if end<=start:
            raise ValueError("Non-positive clock")
        events = []
        for d in dates:
            day = d.isoformat()
            if "MTWRFSU"[d.weekday()] not in m["days"]:
                continue
            if m["first"] and day < m["first"] or m["last"] and day > m["last"]:
                continue
            if not remote:
                rooms[day,place].append((m["start"],end,k))
            event = day,start,end,place.rpartition(" ")[0] or place,r["course"]
            for key in roles[k]:
                teachers[key].append(event)
            events.append(event)
        if not events:
            raise ValueError(f"No dated activity for {k}")
        section_events[k] = events
    for (day,loc), entries in rooms.items():
        for (a,b,k),(x,y,j) in combinations(entries,2):
            if a<y and x<b:
                raise ValueError(f"Double booking {k}/{j} at {loc} on {day}")
    return section_events, caps, teachers, dict(gaps)


def teacher_stats(case):
    _, _, teachers, unknown = resources(case["policy"])
    values = {k:stats(items,case["gap"]) for k,items in teachers.items()}
    if any(x is None for x in values.values()):
        raise ValueError("Check instructor travel in posted schedule")
    return dict(tags=len(teachers), gaps=unknown, workload={name:distribution(x[name] for x in values.values())
                        for name in next(iter(values.values()))}, fixed_events=digest(teachers))


@lru_cache(maxsize=600)
def eligible(group,gap,policy):
    sections, courses = evidence()
    events, caps, _, _ = resources(policy)
    alternatives = []
    primary = []
    for c in group:
        lecture = courses[c]["lecture_ccn"]
        primary.append(lecture)
        kids = sorted(k for k,v in sections.items() if v["parent"]==lecture and v["component"]=="DIS")
        alternatives.append(kids or [lecture])
    options = {}
    lecture_collision = stats([e for k in primary for e in events[k]], gap) is None
    for keys in product(*alternatives):
        involved = sorted(set(keys).union(primary))
        if not all(caps[k] for k in involved):
            continue
        view = stats([e for k in involved for e in events[k]],gap)
        if view is not None:
            options["+".join(keys)] = (involved,view)
    return options, lecture_collision


def inspect(case, plan):
    people = cohort(case["pair_share"])
    if len(people) != case["N"] or len(plan) != len(people) or digest(people) != case["roster_hash"]:
        raise ValueError("Changed roster or truncated allocation")
    _, courses = evidence()
    _, caps, _, _ = resources(case["policy"])
    faculty = teacher_stats(case)
    current = {}
    use = Counter()
    population, complete, reasons = Counter(), Counter(), Counter()
    missing = Counter()
    placed = credits = observed_same = 0
    for (person,group,observed), assigned in zip(people,plan,strict=True):
        population[group] += 1
        if type(assigned) is not str:
            raise ValueError(f"Invalid registration for {person}")
        if not assigned:
            missing[group] += 1
            continue
        allowed,_ = eligible(group,case["gap"],case["policy"])
        if assigned not in allowed:
            raise ValueError(f"Missing component, ineligible combination, time or travel conflict for {person}: {assigned}")
        keys, loads = allowed[assigned]
        for key in keys:
            use[key] += 1
            if use[key] > caps[key]:
                raise ValueError(f"Capacity exceeded in {key} by {person}")
        credits += sum(courses[c]["units"] for c in group)
        observed_same += int(assigned == "+".join(observed))
        current[person] = loads
        complete[group] += 1
        placed += len(group)
    groups = []
    for group,n in sorted(population.items()):
        count = complete[group]
        cause = None
        if count != n:
            choices, main_clash = eligible(group,case["gap"],case["policy"])
            if main_clash:
                cause = "lecture_clock_or_travel"
            elif not choices:
                cause = "no_complete_route"
            elif all(any(use[key] == caps[key] for key in keys) for keys,_ in choices.values()):
                cause = "all_compatible_routes_have_a_full_class"
            else:
                cause = "unused_capacity_in_candidate"
            reasons[cause] += missing[group]
        groups.append(dict(courses=list(group), N=n, K=count, threshold_met=100*count>=95*n, cause=cause))
    worst = min(groups,key=lambda g:Fraction(g["K"],g["N"]))
    requested = sum(len(k)*n for k,n in population.items())
    if requested != DESIGN["expected_registrations"] or sum(reasons.values())+len(current)!=len(people):
        raise ValueError("Demand changed")
    result = dict(N=len(people), K=len(current), requested=requested, served_registrations=placed,
            served_units=credits, hard_violations=0, threshold_met=100*len(current)>=95*len(people),
            pairs=sum(n for g,n in population.items() if len(g)==2),
            pairs_complete=sum(n for g,n in complete.items() if len(g)==2),
            original_label_same=observed_same, groups=groups, reasons=dict(reasons),
            groups_below=sum(not g["threshold_met"] for g in groups), worst=worst,
            student={k:distribution(v[k] for v in current.values()) for k in next(iter(current.values()),{})},
            teaching=faculty, assignment_hash=digest(plan), use_hash=digest(sorted(use.items())))
    return result, current, use


def compare(previous, present, guarded=False):
    common = sorted(set(previous) & set(present))
    if guarded and set(previous) != set(present):
        raise ValueError("Lost or swapped a protected student")
    metrics = {}
    for key in next(iter(present.values()), {}):
        a = [previous[i][key] for i in common]
        b = [present[i][key] for i in common]
        delta = [y-x for x,y in zip(a,b,strict=True)]
        metrics[key] = dict(before=distribution(a), after=distribution(b), delta=distribution(delta),
                            better=sum(q<0 for q in delta), worse=sum(q>0 for q in delta))
        if guarded and key in ("peak","adjacent") and any(q>0 for q in delta):
            raise ValueError("Personal load protection violated")
    return dict(common=len(common), lost=len(previous)-len(common),
                newly_complete=len(present)-len(common), metrics=metrics)
