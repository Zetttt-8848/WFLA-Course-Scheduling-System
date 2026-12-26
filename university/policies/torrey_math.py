"""UC San Diego undergraduate Math reference, Fall 2026, rev. 2026-10-21.

Public release contains checksums and aggregates, not a mirror of the schedule.
The local projection deliberately excludes titles, instructor and other free text.
"""
from __future__ import annotations

import argparse
from collections import Counter,defaultdict
import csv
import hashlib
from itertools import combinations,product
import json
from pathlib import Path
import re

from . import load_profiles, offerings, teaching_dates, _clock

URL = ("https://math.ucsd.edu/sites/math.ucsd.edu/files/uploads/students/undergraduate/"
       "schedule-of-classes/FA26-MATH-Undergrad-Courses-10-21-26.pdf")
TSS = "https://students.ucsd.edu/my-tritonlink/tools/tool-help/booking.html"
LOCATOR = "https://mathweb.ucsd.edu/~gptesler/assigningseats.html"
MANDE = "https://philosophy.ucsd.edu/_files/courses/17spring/phil108sp17.pdf#page=1"
SEMINARS = "https://math.ucsd.edu/rooms"
CALENDAR = "https://blink.ucsd.edu/instructors/resources/academic/calendars/2026.htm"
CHECKED = "2026-12-26"
VERSION = "2026-10-21"
AUDIT = Path(__file__).with_name("torrey-math.json")
HEADER = ("page","course","id","display_code","days","start","end","building","room","missing")
# Exact shortened spelling only. Hold LEDDN AUD without a verified matching room.
_BUILDINGS = {
    "APM":"Applied Physics and Mathematics","CENTR":"Center Hall","COA":"Coalition",
    "CTL":"Catalyst","FAH":"Franklin Antonio Hall","GH":"Galbraith Hall",
    "HSS":"Humanities and Social Sciences","MANDE":"Mandeville Center","MOS":"Mosaic",
    "PCYNH":"Pepper Canyon Hall","PETER":"Peterson Hall","PODEM":"Podemos",
    "SOLIS":"Solis Hall","WLH":"Warren Lecture Hall","YORK":"York Hall",
}
_ROOM_MATCHES = {
    ("CTL","0125"):"CT0125",("MOS","0113"):"MO0113",("MOS","0114"):"MO0114",
    ("PODEM","133"):"0133",("MANDE","B-104"):"B104",("MANDE","B-202"):"B202",
}
_REVIEWED_AV = {
    ("APM","6414"):"no_basic_av_yet",
    ("HSS","4025"):"inventory_only",
    **{("APM",room):"camera_microphone" for room in ("2402","7321","6402","B402A","B412")},
}
# Explicit changes on the dated sheet, keyed independently of the ordering of text extraction.
_CANCELED = {1598,1599,1782,1817,1854,1869,1870,1883}
_ADDED = {9828,9795,9928,9929,9876,9850,9793,9981,9932,9933,9829,9830,9796,9797,10395,9812,9792,9820}
# One-off MI times only. Date tuples are not a weekly pattern.
_MI = {
    "010A":("18:00","18:50",("10-23","11-20")),
    "010C":("20:00","20:50",("10-22","11-19")),
    "011":("19:00","19:50",("10-23","11-20")),
    "018":("18:00","18:50",("10-23","11-13")),
    "020A":("20:00","20:50",("10-19","11-16")),
    "020C":("20:00","20:50",("10-21","11-18")),
    "142A":("20:00","21:20",("10-22","11-19")),
    "170A":("19:00","20:50",("10-28",)),
    "180A":("19:00","19:50",("10-21","11-18")),
}


def summary():
    return json.loads(AUDIT.read_text("utf8"))


def _key(row):
    return row["course"],row["display_code"]


def _digest(records):
    payload = sorted(tuple(r[k] for k in HEADER) for r in records)
    return hashlib.sha256(json.dumps(payload,separators=(",",":")).encode()).hexdigest()


def read_projection(path):
    """Validate an exact, minimal local CSV projection before linking published changes."""
    with Path(path).open("r",encoding="utf-8-sig",newline="") as stream:
        reader = csv.DictReader(stream,strict=True)
        if tuple(reader.fieldnames or ())!=HEADER:
            raise ValueError("Supply the exact non-personal fields")
        rows = list(reader)
    validate(rows)
    return rows


def validate(rows):
    keys,ids=set(),set()
    for r in rows:
        if set(r)!=set(HEADER) or any(not isinstance(v,str) for v in r.values()):
            raise ValueError("Unexpected fields")
        if not re.fullmatch(r"(?:[1-9]|1[0-3])",r["page"]) or not re.fullmatch(r"\d{3}[A-Z]{0,2}",r["course"]):
            raise ValueError("Page or subject code")
        if not re.fullmatch(r"\d{3}-\d{3}-(?:LE|DI|LA|SE|IT)",r["display_code"]) or _key(r) in keys:
            raise ValueError("Display code or duplicate")
        keys.add(_key(r))
        if r["id"]:
            if r["id"] in ids or not re.fullmatch(r"[0-9]{8}",r["id"]):
                raise ValueError("Numeric section ID")
            ids.add(r["id"])
        elif r["course"]!="010B" or r["display_code"] not in {"003-007-DI","003-008-DI"}:
            raise ValueError("Section without reviewed ID")
        if r["missing"]:
            if r["missing"] not in {"TBA","TBD"} or any(r[k] for k in ("days","start","end","building","room")):
                raise ValueError("Ambiguous missing meeting")
        else:
            _clock(r["start"],r["end"])
            if r["days"] not in {"M","T","W","R","F","MWF","TR"}:
                raise ValueError("Check weekday spelling")
            if r["id"]=="00004971" and not r["building"] and not r["room"]:
                continue
            if (r["building"] not in {*_BUILDINGS,"LEDDN","REMOTE"}
                    or not re.fullmatch(r"[0-9A-Z-]{2,6}",r["room"])):
                raise ValueError("Room code")
    if len(keys)!=422 or len(ids)!=420:
        raise ValueError("Check projection completeness")


def verify(rows):
    validate(rows)
    if _digest(rows)!=summary()["projection_sha256"]:
        raise ValueError("Different source or transcription. Do not apply this version's status notes")


def _status(r):
    group = r["course"],r["display_code"][:3]
    if group==("010A","004") or (r["id"] and int(r["id"]) in _CANCELED):
        return "canceled"
    if group==("010A","005") or not r["id"] or int(r["id"]) in _ADDED:
        return "added"
    return "listed"


def _normalized(rows):
    rooms = {(r["building"],r["room"]):r for r in offerings.rooms("ucsd.edu")}
    profile = load_profiles()["ucsd.edu"]
    for r in sorted(rows,key=_key):
        component = r["display_code"].split("-")[-1]
        group = r["display_code"][:3]
        tag = r["building"],r["room"]
        building = _BUILDINGS.get(r["building"])
        room = rooms.get((building,_ROOM_MATCHES.get(tag,r["room"])))
        dates = (teaching_dates(profile,r["days"],start=r["start"],end=r["end"])
                 if r["days"] else ())
        status = _status(r)
        why = []
        if status=="canceled":
            why.append("canceled")
        if not r["id"]:
            why.append("missing_id")
        if not dates:
            why.append("unresolved_clock")
        if not r["building"]:
            why.append("location_pending")
        yield dict(r,school_id="ucsd.edu",term="2026-fall",course="MATH "+r["course"],
                   page=int(r["page"]),id=r["id"] or None,section=r["display_code"],
                   missing=r["missing"] or None,days=r["days"] or None,
                   start=r["start"] or None,end=r["end"] or None,
                   building=r["building"] or None,room=r["room"] or None,
                   source=URL+"#page="+r["page"],checked=CHECKED,source_revision=VERSION,
                   status=status,component=component,group=group,calendar_source=CALENDAR,
                   projected_dates=dates if status!="canceled" else (),
                   room_kind="remote" if tag==("REMOTE","RCLAS") else "physical" if building or tag[0] else "pending",
                   room_reference=room["room_id"] if room else None,
                   room_capacity=room["capacity"] if room else None,
                   room_source=room["source"] if room else None,
                   alias_source=(MANDE if tag[0]=="MANDE" else LOCATOR) if building else None,
                   seminar_reference=SEMINARS if tag in _REVIEWED_AV else None,
                   equipment_evidence=_REVIEWED_AV.get(tag),space_available=None,
                   spelling_adjusted=tag in _ROOM_MATCHES,review_fields=why,section_max=None,
                   verified_link=None,registration=None,seat_available=None)


def sections(path,*,screened=False):
    rows = read_projection(path)
    verify(rows)
    for r in _normalized(rows):
        if not screened or not r["review_fields"]:
            yield r


def _special(lecture):
    code = lecture["course"].split()[1]
    if (lecture["component"]!="LE" or code not in _MI or
            (code=="180A" and lecture["group"]=="003")):
        return
    start,end,dates = _MI[code]
    for d in dates:
        yield dict(component="MI",course=lecture["course"],group=lecture["group"],
                   parent_id=lecture["id"],source=lecture["source"],source_revision=VERSION,
                   date="2026-"+d,start=start,end=end,room=None,attendance_required=None,
                   parent_status=lecture["status"])


def dated_meetings(path,*,include_canceled=False):
    for r in sections(path):
        if include_canceled or r["status"]!="canceled":
            yield from _special(r)


def _overlap(group):
    for a,b in combinations(group,2):
        if max(a["start"],b["start"])<min(a["end"],b["end"]) and (
                not set(a["projected_dates"]).isdisjoint(b["projected_dates"])):
            return True
    return False


def _choices(items):
    groups = defaultdict(list)
    for r in items:
        if r["status"]!="canceled":
            groups[r["course"],r["group"]].append(r)
    for (course,group),records in sorted(groups.items()):
        core = [r for r in records if r["component"] in {"LE","SE","IT"}]
        if len(core)!=1:
            raise ValueError("Check group anchors")
        buckets = [core] + [parts for typ in ("DI","LA")
                            if (parts:=[r for r in records if r["component"]==typ])]
        for chosen in product(*buckets):
            state = ("review" if any(r["review_fields"] for r in chosen) else
                     "overlap" if _overlap(chosen) else "regular_times_only")
            yield dict(course=course,group=group,components=tuple(r["section"] for r in chosen),
                       ids=tuple(r["id"] for r in chosen),status=state,
                       dated_events=list(_special(core[0])),policy=TSS,verified_link=None,
                       section_max=None,seat_available=None)


def options(path):
    """Diagnostic prefix candidates only. TSS event-package links were not observed."""
    yield from _choices(sections(path))


def _coincident(items):
    rooms = defaultdict(list)
    for item in items:
        if item["room_kind"]=="physical" and not item["review_fields"]:
            rooms[item["building"],item["room"]].append(item)
    for room,rows in sorted(rooms.items()):
        for a,b in combinations(rows,2):
            if _overlap((a,b)):
                yield dict(building=room[0],room=room[1],ids=(a["id"],b["id"]),
                           projected_common_dates=sorted(set(a["projected_dates"]) & set(b["projected_dates"])),
                           confirmed_conflict=None,shared_meeting=None)


def coincident(path):
    """Potential occupancy overlaps. Distinct IDs do not rule out common delivery."""
    yield from _coincident(sections(path))


def _audit(rows):
    validate(rows)
    items = list(_normalized(rows))
    dates = [t for r in items for t in _special(r)]
    eligible = [r for r in items if not r["review_fields"]]
    return dict(school_id="ucsd.edu",term="2026-fall",source=URL,checked=CHECKED,revision=VERSION,
                unit="printed_display_code",projection_sha256=_digest(rows),components=len(items),
                per_page={str(i):sum(r["page"]==i for r in items) for i in range(1,14)},
                courses=len({r["course"] for r in items}),groups=len({(r["course"],r["group"]) for r in items}),
                by_component=dict(Counter(r["component"] for r in items)),
                statuses=dict(Counter(r["status"] for r in items)),ids=sum(bool(r["id"]) for r in items),
                clocks=sum(bool(r["start"]) for r in items),missing=dict(Counter(k for r in items for k in r["review_fields"])),
                dated_mi=len(dates),active_mi_observations=sum(d["parent_status"]!="canceled" for d in dates),
                screened=len(eligible),screened_rooms=dict(Counter(r["room_kind"] for r in eligible)),
                screened_capacity_matches=sum(r["room_capacity"] is not None for r in eligible),
                distinct_room_matches=len({r["room_reference"] for r in eligible if r["room_reference"]}),
                screened_label_adjustments=sum(r["spelling_adjusted"] for r in eligible),
                screened_equipment_references=dict(Counter(r["equipment_evidence"] for r in eligible
                                                           if r["equipment_evidence"])),
                overlapping_physical_pairs=len(list(_coincident(items))),
                prefix_candidates=dict(Counter(o["status"] for o in _choices(items))),
                actual_package_links=None,available_rooms=None,reported_course_limits=None)


def audit(path):
    rows = read_projection(path)
    verify(rows)
    return _audit(rows)


def progress_rows():
    yield dict(school_id="ucsd.edu",term="2026-fall",scenario_id="undergraduate_math_term_table",
               run_id="ucsd-math-v1-20261226",evidence_type="real_partial",status="reference_only",
               blocker="display_code_groups_not_verified_tss_packages_no_course_caps",
               artifact_path="university/policies/TORREY_MATH.md",coverage=summary())


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv",type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.csv) if args.csv else summary(),indent=2))
