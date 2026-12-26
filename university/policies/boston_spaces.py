"""BU CAS CS Fall 2026. Resolve exact room codes and audit published use.

Room facts are undated reference data. A matching code never proves that a
space, section seat or equipment set is available for reassignment.
"""
from collections import Counter
from datetime import datetime
from itertools import combinations
import json
from pathlib import Path
import re

from . import boston

MASTER = Path(__file__).with_name("bu-spaces.json")
HOST = "https://www.bu.edu"
LABELS = (
    "Projector", "Projection Screen", "AirMedia", "HDMI", "Audio Capture",
    "Presentation Capture", "Computer-Windows", "Computer-Mac", "Zoom Capable",
    "Document Camera", "Wireless Microphone", "Network - WIFI", "Network - Wired",
    "A/C", "Carpet", "Podium",
)
TAGS = ("Proprietary (Charles River Campus)", "General Purpose (Charles River Campus)",
        "General Purpose", "Proprietary", "OUR (Charles River Campus)")


def url(name):
    if not re.fullmatch(r"[A-Z]+ [A-Z0-9]+", name):
        raise ValueError("Review building/room code")
    return HOST+"/classrooms/classroom/"+name.lower().replace(" ", "-")+"/"


def _check(row):
    base = {"requested","source","checked","method","status","index_age"}
    if row["source"] != url(row["requested"]) or not row["checked"]:
        raise ValueError("Check source")
    when = datetime.fromisoformat(row["checked"])
    if row["method"] == "directory":
        if row["status"] not in (200,404) or row["index_age"] is not None or when.tzinfo is None:
            raise ValueError("Review directory status")
    elif row["method"] == "indexed_directory":
        if row["status"] is not None or not row["index_age"] or not re.fullmatch(
                r"(?:\d+ (?:day|week|month)s? ago|yesterday|today)", row["index_age"]):
            raise ValueError("Review public index age")
    else:
        raise ValueError("Review method")
    if row["status"] != 404:
        base.add("verified_id")
        if type(row["verified_id"]) is not bool:
            raise ValueError("Review identity")
    if row.get("verified_id"):
        base |= {"capacity","equipment","tag"}
        if (row["tag"] not in (*TAGS, None) or type(row["capacity"]) is not int or row["capacity"] <= 0
                or not row["equipment"].keys() <= set(LABELS)
                or any(v is not True for v in row["equipment"].values())):
            raise ValueError("Unexpected room facts")
    if set(row) != base:
        raise ValueError("Unexpected fields")


def _validate(records):
    used = set()
    for r in records:
        _check(r)
        if r["requested"] in used:
            raise ValueError("Duplicate")
        used.add(r["requested"])
    if used != {r["room"] for r in boston.meetings()}:
        raise ValueError("Review course room inventory")
    return records


def build(folder):
    names = sorted({r["room"] for r in boston.meetings()})
    records = []
    for name in names:
        f = Path(folder)/(name.replace(" ","-")+".json")
        row = json.loads(f.read_text("utf8"))
        if row["requested"] != name:
            raise ValueError("Check key")
        row.setdefault("method", "directory")
        row.setdefault("index_age", None)
        records.append(row)
    return _validate(records)


def rooms():
    """Include negative observations for audit. Unsupported rooms have null capacities."""
    for r in _validate(json.loads(MASTER.read_text("utf8"))):
        building, room = r["requested"].split()
        yield dict(r, school_id="bu.edu", building=building, room=room, room_key=r["requested"],
                   capacity=r.get("capacity"), feature_labels=sorted(r.get("equipment",{})),
                   effective_term=None, permission_verified=None, verified_availability=None)


def meetings():
    """Return one row per regular timetable entry. Keep both old and new evidence."""
    lookup = {r["room_key"]: r for r in rooms()}
    for row in boston.meetings():
        ref = lookup[row["room"]]
        if not ref["capacity"]:
            state = "unverified_code"
        elif row.get("room_alert", {}).get("conflict"):
            state = "conflicting_note"
        elif row["room_capacity"] and row["room_capacity"] != ref["capacity"]:
            state = "conflicting_capacity"
        else:
            state = "directory_match"
        yield dict(row, directory=ref, capacity_status=state,
                   nominal_room_limit=ref["capacity"] if state == "directory_match" else None)


def _intersects(a, b):
    return (not set(a["days"]).isdisjoint(b["days"])
            and max(a["start"], b["start"]) < min(a["end"], b["end"]))


def overlaps():
    for a, b in combinations(meetings(), 2):
        if a["room"] == b["room"] and _intersects(a, b):
            yield dict(room=a["room"], left=[a["course"],a["section"]], right=[b["course"],b["section"]])


def screen(course, section, *, places, features=()):
    """Screen exact, positive labels and nominal size under a room outage.

    Only eliminates observed overlaps against this small published timetable.
    No assignment, inferred availability or room permission is returned.
    """
    features = frozenset(features)
    if type(places) is not int or places <= 0 or not features.issubset(LABELS):
        raise ValueError("Supply a positive scenario size and documented equipment labels")
    schedule = list(meetings())
    origin, = [r for r in schedule if (r["course"],r["section"]) == (course,section)]
    if origin["capacity_status"] != "directory_match":
        raise ValueError("Source room unclear")
    for r in rooms():
        if r["room_key"] == origin["room"]:
            continue
        busy = [[m["course"],m["section"]] for m in schedule if m["room"] == r["room_key"]
                and _intersects(origin,m)]
        missing = sorted(features - set(r["feature_labels"]))
        ok = bool(r["capacity"] and r["capacity"] >= places and not missing and not busy)
        yield dict(from_room=origin["room"], room=r["room_key"], places=places,
                   nominal_capacity=r["capacity"], features_unknown=missing, overlaps=busy,
                   passes_screen=ok, tag=r.get("tag"), source=r["source"], assignment_authorized=None)


def summarize():
    rows = list(meetings())
    refs = list(rooms())
    return dict(regular=len(rows), unique_room_codes=len(refs), capacities=sum(bool(r["capacity"]) for r in refs),
                matched_method=dict(Counter(r["method"] for r in refs if r["capacity"])),
                status=dict(Counter(r["capacity_status"] for r in rows)),
                unmatched=[r["room_key"] for r in refs if not r["capacity"]],
                unrecorded_features_unknown=True, published_overlaps=len(list(overlaps())),
                available_rooms=None, seat_limits=None)


def progress_rows():
    yield dict(school_id="bu.edu", term="2026-fall", scenario_id="bu_cs_directory",
               run_id="bu-cs-spaces-v1-20261226", evidence_type="real_partial", status="reference_only",
               blocker="undated_room_facts_no_global_occupancy_or_permissions",
               artifact_path="university/policies/BOSTON_SPACES.md", coverage=summarize())


if __name__ == "__main__":
    print(json.dumps(list(progress_rows()), indent=2))
