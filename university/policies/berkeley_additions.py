"""Validate additional Berkeley public class projections against their association panels."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path

from . import berkeley as campus, berkeley_booking as booking, berkeley_discussions as math
from . import berkeley_physics_links as physics, load_profiles, teaching_dates


def load(filename,digest):
    text = Path(__file__).with_name(filename).read_text(encoding="utf8")
    if sha256(text.encode()).hexdigest()!=digest:
        raise ValueError("Recheck class metadata digest")
    d = json.loads(text)
    if d["term"]!="2026-fall" or d["school_id"]!="berkeley.edu":
        raise ValueError("Wrong school or term")
    return d["checks"]


def index(observations):
    rows = {entry["row"]["class_number"]:entry for entry in observations}
    if len(rows)!=len(observations):
        raise ValueError("Duplicate class number")
    parents = {}
    for key,entry in rows.items():
        main = entry["row"]
        if main["term"]!="Fall 2026" or not main["url"].startswith("https://classes.berkeley.edu/content/2026-fall-"):
            raise ValueError("Review public link or term")
        if not entry.get("linked"):
            continue
        if not main["associated_url"] or not entry.get("panel_sha256"):
            raise ValueError("Missing association provenance")
        for panel in entry["linked"]:
            child = panel["class_number"]
            if child in parents or child not in rows or child==key:
                raise ValueError("Missing child, shared child or circular relation")
            direct = rows[child]["row"]
            if (any(direct[k]!=value for k,value in panel.items() if k!="meetings")
                    or main["course"]!=direct["course"]):
                raise ValueError("Child label or limit does not match")
            for a,b in zip(direct["meetings"],panel["meetings"],strict=True):
                if any(a[k]!=b[k] for k in ("days","start","end","room")):
                    raise ValueError("Lecture panel and direct page disagree")
            parents[child] = key
    return rows,parents


def spaces():
    inventory = {r["room"]:(r["maximum"] if not r["standard_above_maximum"] else None,r["url"])
                 for r in campus.inventory() if r["room"]}
    inventory.update(math._spaces())
    inventory["North Gate 105"] = (146,"https://odac.berkeley.edu/navigating-berkeley/classrooms/105-north-gate")
    return inventory


def periods(observations,rules):
    rows,parents = index(observations)
    venues = spaces()
    cal = load_profiles()["berkeley.edu"]
    for ccn,entry in rows.items():
        r = entry["row"]
        spec = rules[r["course"]]
        p = parents.get(ccn)
        top = rows[p]["row"] if p else r
        if (r["units"]!=spec["units"] or r["kind"] not in spec["components"]
                or r["mode"]!="In-Person Instruction" or r["kind"]=="DIS" and p is None
                or r["kind"]=="LEC" and r["associated_url"] and not entry.get("linked")):
            raise ValueError("Review credits, delivery mode and linkage")
        if any(type(r[k]) is not int or r[k]<0 for k in ("limit","waitlist_limit")):
            raise ValueError("Invalid class limit")
        period = math._period(r)
        if not period["first"] or not period["last"] or period["first"]>period["last"]:
            raise ValueError("Date range not confirmed")
        date_list = tuple(d for d in teaching_dates(cal,period["days"]) if period["first"]<=d<=period["last"])
        slot = booking.slot(period["days"],period["start"],period["end"])
        room = period["room"]
        seats,venue_url = venues.get(room,(None,None))
        yield dict(ccn=ccn,key=ccn,occurrence=1,course=r["course"],component=r["kind"],
                   section=r["section"],term="2026-fall",school_id="berkeley.edu",
                   pool=r["course"].split()[0].lower(),**period,
                   source=r["url"],class_url=r["url"],date_source=r["url"],
                   retrieved=entry["retrieved"],date_checked=entry["retrieved"][:10],
                   regular_dates=date_list,candidate_dates=date_list,room_end=slot["room_end"],
                   usual_instruction_start=slot["usual_instruction_start"],
                   physical_room=room,raw_room=room,nominal_ceiling=seats,combined_nominal_seats=seats,
                   room_source=venue_url,approved_room_capacity=None,room_bookings_verified=None,
                   level="Undergraduate",fixed_units=spec["units"],units_display=r["units"],
                   units_source=r["url"],credit_sources=[spec["catalog"]],units_status="fixed_course_units",
                   catalog_assessment=spec["assessment"],parent_ccn=p,
                   lecture_ccn=top["class_number"] if top["kind"]=="LEC" else None,
                   panel_url=top["associated_url"],section_limit=r["limit"],waitlist_limit=r["waitlist_limit"],
                   historical_dates=[[period["first"],period["last"]]],historical_limit=r["limit"],
                   historical_parent_ccn=p,registration_source=r["url"],registration_mode=r["mode"],
                   registration_checked=entry["retrieved"][:10],registration_end=period["end"],
                   staff_keys=[],credit_status="unobserved",verified_staff_availability=None,
                   actual_eligibility=None,actual_enrollment=None,official_availability=None)


def exams(observations,room_map):
    venues = spaces()
    for entry in observations:
        r = entry["row"]
        ccn = r["class_number"]
        if not entry.get("final"):
            if ccn in room_map:
                raise ValueError("Missing scheduled final")
            continue
        if ccn not in room_map:
            raise ValueError("New scheduled final")
        event = physics._final(dict(entry,rooms=room_map[ccn]))
        rooms = event["rooms"]
        yield dict(**event,course=r["course"],ccn=ccn,keys=[ccn],role="final",
                   source=r["url"],checked=entry["retrieved"][:10],additional_slot=True,
                   clock_basis="published",tentative=False,room=rooms[0] if len(rooms)==1 else None,
                   room_nominal={k:venues.get(k,(None,None))[0] for k in rooms},
                   room_sources={k:venues.get(k,(None,None))[1] for k in rooms},
                   exam_seating_capacity=None,room_split=None)


def combine(old,new):
    extra = list(new)
    keys = {r["ccn"] for r in extra}
    if len(keys)!=len(extra) or None in keys:
        raise ValueError("Missing or duplicated new class number")
    for r in old:
        if r["ccn"] in keys:
            raise ValueError("An earlier snapshot contains the same CCN")
        yield r
    yield from extra
