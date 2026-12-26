"""Time-varying, one-room-per-occurrence capacity bounds for Homewood.

The school-wide roster and its actual physical room inventory are unknown.
This finite experiment answers a conditional venue question only.
"""
from __future__ import annotations

from bisect import bisect_left
from collections import Counter,defaultdict
from dataclasses import dataclass
from functools import lru_cache

from ..campus.protocol import digest
from .observation import STUDY


def minutes(t):
    h,m=map(int,t.split(":"))
    if not (0<=h<24 and 0<=m<60):
        raise ValueError("Invalid clock")
    return h*60+m


@dataclass(frozen=True)
class Period:
    # Row and interval indices are local pointers into the ordered checked projection.
    members: tuple[tuple[int,int],...]
    seats: int
    start: int
    end: int
    dates: tuple[str,...]


def periods(rows,identity):
    if identity not in STUDY["scenarios"]:
        raise ValueError("Not a registered class identity")
    registry=defaultdict(list)
    for i,r in enumerate(rows):
        for j,t in enumerate(r["intervals"]):
            start=minutes(t["start"])
            end=minutes(t["end"])
            dates=tuple(sorted(t["calendar_dates"]))
            if (start>=end or not dates or len(set(dates))!=len(dates)
                    or type(r["section_max"]) is not int or r["section_max"]<=0):
                raise ValueError("Unexpected capacity, date or meeting length")
            merge=identity=="joint_lectures" and t["component"] in {"Lecture","Seminar"}
            marker=None if merge else (i,j)
            physical=r.get("co_listed",r["course"]) if merge else r["course"]
            key=physical,t["component"],start,end,dates,marker
            registry[key].append((i,j))
    values=[]
    for (_,_,start,end,dates,_),members in registry.items():
        if len({i for i,j in members})!=len(members):
            raise ValueError("A single section repeats an identical class")
        seats=sum(rows[i]["section_max"] for i,_ in members)
        values.append(Period(tuple(members),seats,start,end,dates))
    expected=sum(r["section_max"]*len(t["calendar_dates"])*(minutes(t["end"])-minutes(t["start"]))
                 for r in rows for t in r["intervals"])
    if (sum(len(p.members) for p in values)!=sum(len(r["intervals"]) for r in rows)
            or sum(len(p.dates)*p.seats*(p.end-p.start) for p in values)!=expected):
        raise ValueError("Lost a meeting or changed seat-minutes")
    return values


def timeline(items):
    """Yield all nonempty half-open segments in canonical time order."""
    calendar=defaultdict(lambda:defaultdict(list))
    for i,x in enumerate(items):
        for day in x.dates:
            calendar[day][x.start].append((1,i))
            calendar[day][x.end].append((-1,i))
    for day,changes in sorted(calendar.items()):
        active=set()
        last=None
        for moment,edits in sorted(changes.items()):
            if active:
                yield day,last,moment,tuple(sorted(active))
            for delta,i in sorted(edits):
                if delta<0:
                    active.remove(i)
                elif i in active:
                    raise ValueError("Duplicate daily occurrence")
                else:
                    active.add(i)
            last=moment
        if active:
            raise ValueError("Unclosed event")


def layers(items):
    """Compress identical sets while preserving dates, counts, maxima and elapsed minutes."""
    groups={}
    spans=[]
    volume=0
    for d,a,b,active in timeline(items):
        span=(d,a,b)
        spans.append(span)
        if active not in groups:
            needs=tuple(sorted(items[i].seats for i in active))
            groups[active]=dict(first=span,needs=needs,minutes=0,segments=0)
        row=groups[active]
        row["minutes"]+=b-a
        row["segments"]+=1
        volume+=(b-a)*len(active)
    expected=sum((x.end-x.start)*len(x.dates) for x in items)
    if volume!=expected:
        raise ValueError("Sweep changed occupied minutes")
    detail=dict(physical_intervals=len(items),instances=sum(len(t.dates) for t in items),
        merged_intervals=sum(len(t.members)>1 for t in items),largest_single_request=max(t.seats for t in items),
        source_intervals=sum(len(t.members) for t in items),source_instances=sum(len(t.members)*len(t.dates) for t in items),
        contact_room_minutes=expected,requested_seat_minutes=sum((t.end-t.start)*len(t.dates)*t.seats for t in items),
        actual_room_assignments=None,dates=len({d for d,_,_ in spans}),nonempty_segments=len(spans),
        distinct_active_sets=len(groups),max_concurrent=max(len(u) for u in groups),
        max_requested_seats=max(sum(v["needs"]) for v in groups.values()),occupied_clock_minutes=sum(b-a for _,a,b in spans))
    return groups,detail


@lru_cache(maxsize=50000)
def deficit(needs,sizes):
    """Exact number of unmatched requests at one instant, for capacity-only nested neighborhoods.

    For threshold t, every request with need >=t must use a distinct room
    of capacity >=t. A constructive ascending-capacity scan independently
    attains the strongest of these cuts or raises a disagreement.
    """
    if tuple(sorted(needs))!=needs or tuple(sorted(sizes))!=sizes:
        raise ValueError("Expected sorted integer capacities")
    if not needs:
        return 0,None,0,0
    best=(-1,0,0,0)
    for i,t in enumerate(needs):
        if i and needs[i-1]==t:
            continue
        n=len(needs)-i
        supply=len(sizes)-bisect_left(sizes,t)
        best=max(best,(n-supply,t,n,supply))
    lost,t,n,available=best
    lost=max(0,lost)
    matched=0
    for capacity in sizes:
        if matched==len(needs):
            break
        if capacity>=needs[matched]:
            matched+=1
    if lost!=len(needs)-matched:
        raise ValueError("Capacity cut and constructive matching disagree")
    return lost,t,n,available


def evaluate(items,groups,rooms,reference=None):
    sizes=tuple(sorted(r["capacity"] for r in rooms))
    if len({r["room_id"] for r in rooms})!=len(sizes) or any(type(s) is not int or s<=0 for s in sizes):
        raise ValueError("Invalid room directory")
    severity=Counter()
    profile={}
    windows=short=more=extra=0
    witness=None
    for ids,record in groups.items():
        lost,t,demand,supply=deficit(record["needs"],sizes)
        profile[ids]=lost
        duration=record["minutes"]
        severity[lost]+=duration
        if lost:
            windows+=record["segments"]
            short+=duration
        if reference is not None:
            diff=lost-reference[ids]
            if diff<0:
                raise ValueError("Removing rooms cannot improve a simultaneous matching")
            more+=int(diff>0)*duration
            extra+=diff*duration
        if not witness or lost>witness["shortfall"]:
            date,begin,end=record["first"]
            subset=[i for i in ids if items[i].seats>=t]
            candidates=[r for r in rooms if r["capacity"]>=t]
            witness=dict(date=date,start=begin,end=end,concurrent=len(ids),shortfall=lost,threshold=t,
                         required=demand,eligible=supply,source_fragments=sum(len(items[i].members) for i in subset),
                         subset_sha256=digest(subset),room_subset_sha256=digest(sorted(r["room_id"] for r in candidates)))
    counts=dict(histogram={str(k):severity[k] for k in sorted(severity)},worst=witness,
                shortage_segments=windows,shortage_clock_minutes=short,peak_missing=witness["shortfall"],
                missing_room_minutes=sum(delta*dt for delta,dt in severity.items()),
                newly_worse_clock_minutes=more if reference is not None else None,
                extra_missing_room_minutes=extra if reference is not None else None,
                period_too_large=sum(x.seats>max(sizes,default=0) for x in items))
    return counts,profile
