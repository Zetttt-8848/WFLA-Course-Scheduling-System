"""Gateway and Wheeler nominal room evidence with a separate CS 170 attendance layer.

Keep P62/P63/P66 historical fields untouched. The data below do not establish
permission to use a space, attendance demand, or room sharing agreement.
"""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

from . import berkeley_extension as ext

CHECKED = "2026-12-26"
GATEWAY = "https://cdss.berkeley.edu/reserve-space"
PUBLIC_SHA256 = "95543393ab6302fb2d147062469ef76765c490d4c6c9d0bc879d4640a2697b00"
WHEELER = "https://classrooms.berkeley.edu/wheeler-300"
CORY = "https://esg.eecs.berkeley.edu/lab-assignment-fall-2026/"
ATTENDANCE = "https://cs170.org/policies/"
DISCUSSIONS = "https://cs170.org/discussions/"
_COUNTS = {"1210":252,"1220":150,"B1012":43,"B1015":30,"B1016":73,"B1019":68,
           "B1022":72,"B1023":40,"B1026":34}
_PUBLIC = re.compile(
    r'"label":"(Classroom|Lecture Hall) (B?\d+)","type_label":"(Classrooms|Lecture Halls)",'
    r'"room_code":"(B?\d+)","floor":"(Level 1|Lower Level)","capacity":(\d+)(?=[,}])'
)


def public_projection(raw):
    """Only public room entries of the displayed booking form; no logins or calendars."""
    text = raw.decode("utf8")
    result = {}
    for category,code,kind,label,floor,size in _PUBLIC.findall(text):
        if (category+"s"!=kind or code!=label or label in result or
                (category=="Classroom")!=(floor=="Lower Level") or int(size)<=0):
            raise ValueError("Review room, type or duplicate")
        result[code] = int(size)
    if set(result)!=set(_COUNTS):
        raise ValueError("Review the public room list")
    return result


def compare_local(path):
    """Use only a lawfully held public Book a Space page. No material is saved."""
    raw = Path(path).read_bytes()
    return dict(exact_response=sha256(raw).hexdigest()==PUBLIC_SHA256,
                capacity_projection_equal=public_projection(raw)==_COUNTS)


def spaces():
    for code,n in _COUNTS.items():
        yield dict(room="The Gateway Building "+code,source=GATEWAY,checked=CHECKED,
                   basis="public_reservation_capacity",floor="lower" if code.startswith("B") else "1",
                   nominal_seats=n,refresh=None,authorized_capacity=None,at_time_available=None)
    yield dict(room="Wheeler 300",source=WHEELER,checked=CHECKED,basis="classroom_database_seats",
               floor=None,nominal_seats=49,refresh="2024-08",movable_tables=True,
               zoom_room=True,usb_c_projection=True,authorized_capacity=None,at_time_available=None)
    yield dict(room="Cory 117",source=CORY,checked=CHECKED,basis="combined_lab_assignment_only",
               floor=None,nominal_seats=None,refresh=None,combined_label="111/117 Cory",
               supported_course="ELENG 66",authorized_capacity=None,at_time_available=None)


def linked(rows=None):
    """Return additive observations only. A registration limit may exceed a room value."""
    table = {r["room"]:r for r in spaces()}
    for r in ext.meetings() if rows is None else rows:
        ref = table.get(r["physical_room"])
        if ref:
            seats,limit = ref["nominal_seats"],r["historical_limit"]
            keys = ("key","ccn","occurrence","course","component","section","days","start","end",
                    "historical_limit","registration_source","nominal_ceiling")
            different = r["nominal_ceiling"] is not None and seats is not None and seats!=r["nominal_ceiling"]
            yield dict({k:r[k] for k in keys},room=ref["room"],public_space=ref,
                       different_nominal_sources=different,
                       historical_limit_over_space=None if seats is None or limit is None else limit>seats,
                       room_permission=None,live_seat_limit=None)


def enhanced(rows=None):
    """Join scope for downstream use without overwriting any prior nominal ceiling."""
    table = {s["room"]:s for s in spaces()}
    for row in ext.meetings() if rows is None else rows:
        evidence = table.get(row["physical_room"])
        values = sorted({x for x in (row["nominal_ceiling"],(evidence or {}).get("nominal_seats"))
                         if x is not None})
        yield dict(row,space_supplement=evidence,combined_nominal_seats=values[0] if len(values)==1 else None,
                   inconsistent_nominal_seats=len(values)>1)


# Printed activities. No instructor, attendee, private calendar or assigned seats.
_ACTIVITIES = [
    ("LOST","TR","16:00","17:00","Cory 293",None),
    ("Regular","W","10:00","11:00","Gateway B1026","The Gateway Building B1026"),
    ("Regular","W","15:00","16:00","Wheeler 224",None),
    ("Regular","W","19:00","20:00","Gateway B1015","The Gateway Building B1015"),
    ("Leetcode","R","11:00","12:00","Physics 385","Physics Building 385"),
    ("Regular","R","15:00","16:00","Wheeler 126",None),
]


def discussion_activities(rows=None):
    """Join only unique CS 170 DIS start/day/room candidates, retaining end discrepancies."""
    entries = [r for r in (ext.meetings() if rows is None else rows)
               if r["course"]=="COMPSCI 170" and r["component"]=="DIS"]
    for kind,days,start,end,display,alias in _ACTIVITIES:
        candidates = [r for r in entries if r["days"]==days and r["start"]==start and
                      r["physical_room"]==(alias or display)]
        row = candidates[0] if len(candidates)==1 else None
        yield dict(course="COMPSCI 170",kind=kind,days=days,start=start,end=end,printed_room=display,
                   normalized_for_comparison=alias or display,alias_used=bool(alias),
                   candidate_ccn=row["ccn"] if row else None,
                   registration_end=row["end"] if row else None,
                   registration_limit=row["historical_limit"] if row else None,
                   source=DISCUSSIONS,checked=CHECKED,verified_registration_mapping=None,attendance_limit=None)


def course_policy():
    return dict(course="COMPSCI 170",term="2026-fall",source=ATTENDANCE,checked=CHECKED,
                lecture_attendance_required=True,lecture_drops=4,first_week_discussion=False,
                discussion_attendance_required=False,discussion_attendance_recorded=True,
                may_attend_other_discussions=True,discussion_registration_waived=None,
                actual_delivery_by_ccn=None)


def summary():
    rows = list(ext.meetings())
    items = list(linked(rows))
    activities = list(discussion_activities(rows))
    return dict(space_count=len(list(spaces())),new_nominal_rooms=len({r["room"] for r in items
                if r["public_space"]["nominal_seats"] is not None and r["nominal_ceiling"] is None}),
                named_meetings=len(items),
                meetings_by_room=dict(Counter(r["room"] for r in items)),
                meetings_with_additional_bounds=sum(r["public_space"]["nominal_seats"] is not None for r in items),
                limits_over_nominal=sum(r["historical_limit_over_space"] is True for r in items),
                combined_nominal_rooms=len({r["physical_room"] for r in enhanced(rows)
                                            if r["combined_nominal_seats"] is not None}),
                cs170_registered_timed_discussions=sum(r["course"]=="COMPSCI 170" and r["component"]=="DIS"
                                                      for r in rows),
                cs170_activity_lines=len(activities),cs170_time_room_candidates=sum(
                    r["candidate_ccn"] is not None for r in activities))


def progress_rows():
    yield dict(school_id="berkeley.edu",term="2026-fall",scenario_id="berkeley_gateway_rooms",
               run_id="berkeley-gateway-v1-20261226",evidence_type="real_partial",status="reference_only",
               artifact_path="university/policies/BERKELEY_GATEWAY.md",
               blocker="cory117_and_actual_attendance_limits_unknown",coverage=summary())


if __name__=="__main__":
    print(json.dumps(summary(),indent=2))
