"""Verify capacity witnesses by reconstructing direct interval-membership sets.

This module deliberately does not use the event sweep, merge function,
threshold optimizer, or their internal structures.
"""
from collections import Counter,defaultdict
from datetime import time

from ..campus.protocol import digest


def _minute(text):
    t=time.fromisoformat(text)
    if t.second or t.microsecond:
        raise ValueError("Expected minutes")
    return t.hour*60+t.minute


def reassemble(rows,identity):
    if identity not in ("joint_lectures","separate"):
        raise ValueError("Unknown timetable mapping")
    panels={}
    for i,r in enumerate(rows):
        for j,t in enumerate(r["intervals"]):
            if identity=="joint_lectures" and t["component"] in ("Seminar","Lecture"):
                label=" / ".join(r["co_listed"]) if r.get("co_listed") else r["course"]
                k=(label,t["component"],t["start"],t["end"],frozenset(t["calendar_dates"]))
            else:
                k=(i,j)
            if k not in panels:
                panels[k]=dict(source=set(),amount=0,begin=_minute(t["start"]),end=_minute(t["end"]),
                               dates=sorted(t["calendar_dates"]))
            o=panels[k]
            if i in o["source"]:
                raise ValueError("Duplicated section in shared event")
            o["source"].add(i)
            o["amount"]+=r["section_max"]
    return list(panels.values())


def expected_segments(items):
    by=defaultdict(list)
    for i,row in enumerate(items):
        for d in row["dates"]:
            by[d].append(i)
    segments={}
    for d,ids in sorted(by.items()):
        cuts=sorted({t for i in ids for t in (items[i]["begin"],items[i]["end"])})
        for a,b in zip(cuts,cuts[1:]):
            active=tuple(i for i in ids if items[i]["begin"]<b and a<items[i]["end"])
            if not active:
                continue
            obj=segments.setdefault(active,dict(minutes=0,segments=0,first=(d,a,b)))
            obj["minutes"]+=b-a
            obj["segments"]+=1
    return segments


def check_mapping(rows,actual,groups,identity):
    patterns=reassemble(rows,identity)
    if len(actual)!=len(patterns):
        raise ValueError("Missing classes")
    for s,t in zip(actual,patterns):
        if (set(i for i,_ in s.members)!=t["source"] or s.seats!=t["amount"] or s.start!=t["begin"]
                or s.end!=t["end"] or list(s.dates)!=t["dates"]):
            raise ValueError("Rebuilt class does not match the source intervals")
    verified=expected_segments(patterns)
    if set(verified)!=set(groups):
        raise ValueError("Time sweep lost or added in-session keys")
    for active,row in groups.items():
        if (any(row[k]!=v for k,v in verified[active].items()) or
                row["needs"]!=tuple(sorted(patterns[i]["amount"] for i in active))):
            raise ValueError("Reconstructed timing or capacity differs")
    return patterns


def verify_meeting(items,rooms,detail):
    """Direct original-clock witness check. Larger-than-threshold rooms cannot serve twice."""
    p=detail["worst"]
    if p["start"]>=p["end"]:
        raise ValueError("Not a positive-length interval")
    ids=[i for i,r in enumerate(items) if p["date"] in r["dates"] and
             r["begin"]<=p["start"] and r["end"]>=p["end"]]
    selected=[i for i in ids if items[i]["amount"]>=p["threshold"]]
    matching=sorted(r["room_id"] for r in rooms if r["capacity"]>=p["threshold"])
    if (not selected or len(ids)!=p["concurrent"] or
            len(selected)!=p["required"] or len(matching)!=p["eligible"] or
            p["shortfall"]!=detail["peak_missing"] or max(0,len(selected)-len(matching))!=p["shortfall"]
            or digest(selected)!=p["subset_sha256"] or digest(matching)!=p["room_subset_sha256"]
            or sum(len(items[i]["source"]) for i in selected)!=p["source_fragments"]):
        raise ValueError("Hall certificate cannot be reproduced")


def verify_histogram(detail,overview,prior=None):
    hist=Counter({int(k):v for k,v in detail["histogram"].items()})
    if (not hist or any(k<0 or v<=0 for k,v in hist.items())
        or max(hist)!=detail["peak_missing"] or sum(hist.values())!=overview["occupied_clock_minutes"]
        or sum(k*v for k,v in hist.items())!=detail["missing_room_minutes"]
        or sum(hist.values())-hist[0]!=detail["shortage_clock_minutes"]):
        raise ValueError("Invalid time-integral statistics")
    if prior:
        if (detail["extra_missing_room_minutes"]!=detail["missing_room_minutes"]-prior["missing_room_minutes"]
                or detail["extra_missing_room_minutes"]<detail["newly_worse_clock_minutes"]
                or detail["peak_missing"]<prior["peak_missing"]):
            raise ValueError("Closure bookkeeping error")
    elif detail["extra_missing_room_minutes"] is not None or detail["newly_worse_clock_minutes"] is not None:
        raise ValueError("Normal schedule has no incident denominator")
