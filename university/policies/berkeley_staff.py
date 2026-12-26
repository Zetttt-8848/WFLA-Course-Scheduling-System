"""Fall 2026 Berkeley weekly resource observations with anonymous credit keys.

No login, no individual enrollment records, no new-time permission inferred.
A matching printed credit is a review candidate, not proof of staff identity.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from itertools import combinations
import json
import re

from . import berkeley_econ as e, berkeley_math as m, berkeley_windows as w
from . import berkeley_space as sp, berkeley_joint as joint, berkeley_staff_source as src

TERM = "2026-fall"
CHECKED = "2026-12-26"


def _sources():
    data = json.loads(src.FILE.read_text("utf8"))
    if data["term"]!=TERM or data["school_id"]!="berkeley.edu" or data["checked"]!=CHECKED:
        raise ValueError("Wrong Berkeley term")
    if {k:v["url"] for k,v in data["pages"].items()}!=src.urls():
        raise ValueError("Review source or page count")
    return data


def credits():
    """All *timed* CCNs in the three departments. No label assigned for a missing credit."""
    pools = _sources()["pools"]
    seen = set()
    for pool,scope in pools.items():
        active = defaultdict(list)
        if sorted(scope["groups"])!=scope["groups"]:
            raise ValueError("Unstable assignment order")
        for n,ccns in enumerate(scope["groups"],1):
            if not ccns or ccns!=sorted(set(ccns)):
                raise ValueError("Review repeated assignment within a CCN")
            for ccn in ccns:
                active[ccn].append(f"B26-{pool}-{n:03d}")
        for status,keys in (("matched",active),("blank",scope["blank"]),("unresolved",scope["unresolved"])):
            for ccn in sorted(keys):
                if not re.fullmatch(r"[0-9]{5}",ccn) or ccn in seen:
                    raise ValueError("Unknown or repeated credit group")
                seen.add(ccn)
                yield dict(ccn=ccn,pool=pool,status=status,staff_keys=active.get(ccn,[]))


def _timed():
    for row in sp.meetings():
        if row["state"]=="timed":
            yield "eecs",row
    for row in e.sections():
        if row["start"]:
            yield "econ",row
    for row in m.sections():
        yield "math",row
    for row in w.teaching():
        # MATH weekly clocks are already in the Math table. The optional open lab
        # is a separate activity, not a second registration or lecture.
        if row["course"].startswith("STAT "):
            yield "stat",row


def meetings():
    """Join by CCN and occurrence, never by time. Retain unnumbered STAT evidence."""
    by_ccn = {row["ccn"]:row for row in credits()}
    first_index = {row["ccn"]:row["case"] for row in sp.berkeley.meetings() if row["case"]}
    seen = set()
    found = set()
    for pool,row in _timed():
        ccn = row["ccn"]
        key = ccn or "syllabus/"+"/".join(row[k] or "-" for k in ("course","component","section"))
        number = row.get("occurrence",1)
        if (key,number) in seen:
            raise ValueError("Duplicate meeting key")
        seen.add((key,number))
        if pool=="stat":
            credit = dict(staff_keys=[],status="not_compared")
        else:
            credit = by_ccn[ccn]
            if credit["pool"]!=pool:
                raise ValueError("Unexpected CCN scope")
            found.add(ccn)
        note = row.get("search") or row.get("indexed") or {}
        dates = note.get("dates",[])
        if note.get("first") and note.get("last"):
            dates = [[note["first"],note["last"]]]
        units = row.get("units") or note.get("units") or note.get("units_on_page")
        units_source = row["source"] if row.get("units") else note.get("source") if units else None
        if ccn in first_index:
            earlier = first_index[ccn]
            if earlier["course"]!=row["course"] or earlier["section"]!=row["section"]:
                raise ValueError("First registration index does not match the department")
            units,units_source = earlier["units"],earlier["source"]
        limit = note.get("limit",note.get("section_max",note.get("indexed_capacity")))
        attrs = ("ccn","course","section","component","days","start","end","nominal_ceiling","source")
        yield dict({k:row[k] for k in attrs}, school_id="berkeley.edu", term=TERM,
                   key=key,occurrence=number,pool=pool,
                   staff_keys=credit["staff_keys"],credit_status=credit["status"],
                   physical_room=row.get("physical_room",row["room"]),
                   raw_room=row["room"],registration_end=note.get("end"),
                   units_display=units,units_source=units_source,registration_source=note.get("source"),
                   historical_limit=limit,historical_dates=dates,
                   historical_parent_ccn=note.get("parent"),official_availability=None,
                   approved_room_capacity=None,verified_staff_availability=None)
    if found!=set(by_ccn):
        raise ValueError("Outdated staff reference")


def teams(rows=None):
    """Reverse index of staff-credit display candidates reused within each reporting pool."""
    labels = defaultdict(set)
    for row in meetings() if rows is None else rows:
        for key in row["staff_keys"]:
            labels[key].add(row["ccn"])
    for key,ccns in sorted(labels.items()):
        yield dict(staff_key=key,ccns=sorted(ccns),reused=len(ccns)>1,identity_confirmed=None)


def rooms(rows=None):
    """Index by exact printed physical room. Conflicting bounds stay in review."""
    spaces = defaultdict(list)
    for row in meetings() if rows is None else rows:
        if row["physical_room"]:
            spaces[row["physical_room"]].append(row)
    for room,items in sorted(spaces.items()):
        n = sorted({i["nominal_ceiling"] for i in items if i["nominal_ceiling"] is not None})
        pools = sorted({i["pool"] for i in items})
        yield dict(room=room,pools=pools,keys=sorted({i["key"] for i in items}),
                   across_pools=len(pools)>1,ceilings=n,
                   nominal_ceiling=n[0] if len(n)==1 else None,allocation_authorized=None)


def _key(row):
    return row["key"],row["occurrence"]


def overlaps(rows=None):
    """Screen common weekdays, positive cut and exact labels. No claim of actual overlap dates."""
    index = defaultdict(set)
    lookup = {}
    for row in meetings() if rows is None else rows:
        key = _key(row)
        if key in lookup:
            raise ValueError("Duplicate meeting")
        lookup[key] = row
        for staff in row["staff_keys"]:
            index[("staff",staff)].add(key)
        if row["physical_room"]:
            index[("room",row["physical_room"])].add(key)
    references = {}
    if any(r["pool"]=="eecs" for r in lookup.values()):
        for row in joint.pair_audit():
            key = tuple(sorted((row[s]["ccn"],row[s]["occurrence"]) for s in ("left","right")))
            references[key] = row["evidence"]
    pairs = {pair for group in index.values() for pair in combinations(sorted(group),2)}
    for left,right in sorted(pairs):
        a,b = lookup[left],lookup[right]
        days = "".join(day for day in a["days"] if day in b["days"])
        start,end = max(a["start"],b["start"]),min(a["end"],b["end"])
        if not days or start>=end:
            continue
        room = a["physical_room"] if a["physical_room"]==b["physical_room"] else None
        credits = sorted(set(a["staff_keys"]).intersection(b["staff_keys"]))
        yield dict(left=list(left),right=list(right),room=room,staff_keys=credits,days=days,start=start,end=end,
                   same_course=a["course"]==b["course"],cross_pool=a["pool"]!=b["pool"],
                   same_pattern=all(a[k]==b[k] for k in ("days","start","end")),
                   listing_evidence=references.get((left,right)),confirmed_collision=None)


SCHEDULING = ("https://registrar.berkeley.edu/faculty-staff-resources/"
              "aacademic-classroom-scheduling/academic-scheduling-policies/")


def _minutes(clock):
    hour,minute = clock.split(":")
    return int(hour)*60+int(minute)


def turnovers(rows=None, *, max_gap_minutes=1):
    """Nearby printed endpoints. The default includes adjacent :59 and :00 labels.

    Setup belongs to the incoming class. Never shift the room booking or assert
    an instructor can travel and set up within the conventional ten minutes.
    """
    if type(max_gap_minutes) is not int or not 0<=max_gap_minutes<1440:
        raise ValueError("Choose a nonnegative same-day minute interval")
    lookup = {}
    groups = defaultdict(set)
    for r in meetings() if rows is None else rows:
        key = _key(r)
        if key in lookup:
            raise ValueError("Duplicate meeting")
        lookup[key] = r
        if r["physical_room"]:
            groups[("room",r["physical_room"])].add(key)
        for label in r["staff_keys"]:
            groups[("staff",label)].add(key)
    pairs = {pair for group in groups.values() for pair in combinations(sorted(group),2)}
    for pair in sorted(pairs):
        a,b = sorted((lookup[key] for key in pair),key=lambda r:r["start"])
        days = "".join(day for day in a["days"] if day in b["days"])
        gap = _minutes(b["start"])-_minutes(a["end"])
        if not days or not 0<=gap<=max_gap_minutes:
            continue
        room = a["physical_room"] if a["physical_room"]==b["physical_room"] else None
        labels = sorted(set(a["staff_keys"]) & set(b["staff_keys"]))
        yield dict(before=list(_key(a)),after=list(_key(b)),days=days,room=room,
                   from_room=a["physical_room"],to_room=b["physical_room"],staff_keys=labels,
                   cross_pool=a["pool"]!=b["pool"],printed_gap_minutes=gap,
                   typical_incoming_setup_and_travel_minutes=10,policy=SCHEDULING,
                   travel_minutes=None,handover_feasible=None)


def summary():
    items = list(meetings())
    spaces = list(rooms(items))
    keys = list(teams(items))
    pairs = list(overlaps(items))
    turns = list(turnovers(items))
    return dict(timed_ccns=len({r["ccn"] for r in items if r["ccn"]}),
                unnumbered=sum(r["ccn"] is None for r in items),
                meetings_by_pool=dict(Counter(r["pool"] for r in items)),
                credits_by_meeting=dict(Counter(r["credit_status"] for r in items)),
                staff_labels=len(keys),reused_labels=sum(k["reused"] for k in keys),
                reused_ccns=len({x for k in keys if k["reused"] for x in k["ccns"]}),
                multiple_credits=sum(len(t["staff_keys"])>1 for t in items),
                historical_limit_ccns=len({r["ccn"] for r in items if r["historical_limit"] is not None}),
                rooms=len(spaces),cross_pool_rooms=sum(s["across_pools"] for s in spaces),
                rooms_with_ceiling=sum(s["nominal_ceiling"] is not None for s in spaces),
                unresolved_ceiling_disagreement=sum(len(s["ceilings"])>1 for s in spaces),
                overlap_pairs=len(pairs),room_pairs=sum(bool(p["room"]) for p in pairs),
                cross_pool_pairs=sum(p["cross_pool"] for p in pairs),
                credit_pairs=sum(bool(p["staff_keys"]) for p in pairs),
                credit_only_pairs=sum(bool(p["staff_keys"]) and not p["room"] for p in pairs),
                adjacent_pairs=len(turns),cross_pool_adjacent=sum(t["cross_pool"] for t in turns),
                credit_adjacent=sum(bool(t["staff_keys"]) for t in turns),
                directly_listed=sum(p["listing_evidence"]=="listed_together" for p in pairs))


def progress_rows():
    yield dict(school_id="berkeley.edu",term=TERM,scenario_id="berkeley_weekly_resources",
               run_id="berkeley-resources-v1-20261226",evidence_type="real_partial",status="reference_only",
               artifact_path="university/policies/BERKELEY_STAFF.md",
               blocker="printed_credits_are_not_confirmed_identity_or_availability",coverage=summary())


if __name__=="__main__":
    print(json.dumps(summary(),indent=2))
