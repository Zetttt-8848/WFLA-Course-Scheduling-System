"""KIT-CATS technology-room facts and building-level JHU math checks, no inferred availability."""
from collections import Counter
import json
from pathlib import Path
import re

from . import term_tables

DATA = Path(__file__).with_name("hopkins-rooms.json")
SOURCE = "https://classrooms.johnshopkins.edu/classroom-search/"
LABS = "https://classrooms.johnshopkins.edu/types-of-rooms/computer-labs/"
SHAFFER = "https://classrooms.johnshopkins.edu/classroom/shaffer-1/"
KINDS = {"instructor_station", "byod", "student_lab"}
FEATURES = {"hdmi","projector","screen","lectern_pc","camera","conferencing","wireless_presentation",
            "ceiling_mic","doc_cam","wireless_mic","zoom_cart","epiphan","student_pcs"}
SPECIAL = {"Gilman 132":"Gilman 132 (Nolan Room)",
           "Krieger 309":"Krieger 309 Collaboration Room", "Shriver Boardroom":"Shriver Hall Boardroom"}
ALIASES = {"Remsen Hall":"Remsen","Shriver Hall":"Shriver"}


def _facts():
    return json.loads(DATA.read_text("utf8"))


def canonical_building(label):
    """Strict textual match or one of two reviewed Hall suffixes. Never join Jenkins to Mergenthaler."""
    name = ALIASES.get(label,label)
    return name if name in _facts()["buildings"] else None


def rooms(*, screened=False):
    """All codes by default. With screened=True, hold the lab with a renovation notice."""
    raw = _facts()
    if raw["source"]!=SOURCE or raw["school_id"]!="jhu.edu" or raw["campus"]!="Homewood":
        raise ValueError("Review source")
    seen = set()
    for building, entries in raw["buildings"].items():
        for room,cap,kind,tags in entries:
            uid = building+" "+room
            if uid in seen or not re.fullmatch(r"[A-Z]?\d+[A-Z]?|Laverty Lounge|Boardroom",room):
                raise ValueError("Review room name")
            if (kind not in KINDS or type(cap) is not int or cap<=0 or not set(tags)<=FEATURES
                    or tags!=sorted(set(tags))):
                raise ValueError("Review feature or capacity")
            seen.add(uid)
            ref = raw["details"].get(uid)
            if ref and ref["capacity"]!=cap:
                raise ValueError("Check independent detail")
            renovation = uid == "Shaffer 001"
            if screened and renovation:
                continue
            yield dict(school_id="jhu.edu",campus=raw["campus"],building=building,room=room,room_id=uid,
                       published_label=SPECIAL.get(uid,uid),kind=kind,capacity=cap,features=tags,
                       source=SOURCE,locator=SPECIAL.get(uid,uid)+" / Capacity / classroom type / equipment",
                       checked=raw["checked"],term=None, method=raw["basis"],
                       detail=ref or (dict(source=SHAFFER,capacity=32,display="flat_panel") if renovation else None),
                       lab_source=LABS if kind=="student_lab" else None,
                       instructor_pc_needs_review=kind=="instructor_station" and "lectern_pc" not in tags,
                       renovation_notice=renovation, permission=None, available=None, workstations=None)
    if not raw["details"].keys()<=seen:
        raise ValueError("Detail has no match")


def screen(places, *, building=None, require=(), screened=True):
    """Positive evidence only. No section conflicts, actual enrollment or occupancy considered."""
    if type(places) is not int or places<=0 or isinstance(require,str):
        raise ValueError("Supply a positive scenario size and a collection of labels")
    features = frozenset(require)
    if not features<=FEATURES:
        raise ValueError("Unknown feature label")
    canonical = canonical_building(building) if building is not None else None
    if building is not None and canonical is None:
        return
    for r in rooms(screened=screened):
        if ((not canonical or canonical==r["building"]) and places<=r["capacity"]
                and features.issubset(r["features"])):
            yield r


def math_references():
    """Compare one math time row to a building by label, assuming its printed section maximum in isolation."""
    lookup = {}
    for r in rooms(screened=True):
        lookup.setdefault(r["building"],[]).append(r)
    for m in term_tables.meetings("jhu.edu"):
        place, count = m["place"],m["section_max"]
        bld = canonical_building(place)
        options = None
        if bld and count:
            options = [r["room_id"] for r in lookup.get(bld,[]) if r["capacity"]>=count]
        yield dict(course=m["course"],section=m["section"],interval_index=m["interval_index"],
                   days=m["days"],start=m["start"],end=m["end"],term=m["term"],school_id=m["school_id"],
                   source=m["source"],retrieved=m["retrieved"],published_place=place,
                   building=bld,section_max=count,room_candidates=options,room_source=SOURCE,room=None,
                   actual_occupancy=None,confirmed_enrollment=None)


def summary():
    raw, filtered, math = list(rooms()), list(rooms(screened=True)), list(math_references())
    return dict(room_codes=len(raw),building_labels=len({r["building"] for r in raw}),
                nominal_places=sum(r["capacity"] for r in raw),screened_codes=len(filtered),
                screened_places=sum(r["capacity"] for r in filtered),
                by_type=dict(Counter(r["kind"] for r in raw)),
                feature_counts=dict(Counter(k for r in raw for k in r["features"])),
                lab_notice=[r["room_id"] for r in raw if r["renovation_notice"]],
                math_intervals=len(math),math_intervals_with_building=sum(bool(r["building"]) for r in math),
                no_nominal_fit=sum(r["room_candidates"]==[] for r in math),
                available_rooms=None,actual_seats=None)


def progress_rows():
    yield dict(school_id="jhu.edu",term="2026-fall",scenario_id="kit_cats_inventory_review",
               run_id="jhu-rooms-v1-20261226",evidence_type="real_partial",status="reference_only",
               blocker="undated_nominal_room_list_with_renovation_notice_no_verified_availability",
               artifact_path="university/policies/HOPKINS_ROOMS.md",coverage=summary())


if __name__ == "__main__":
    print(json.dumps(list(progress_rows()),indent=2))
