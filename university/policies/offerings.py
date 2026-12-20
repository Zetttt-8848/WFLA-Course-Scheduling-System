"""Local public time / classroom extracts. No registration or availability claims."""
from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

from . import _clock, _range, _days

HERE = Path(__file__).resolve().parent
DATA = HERE / "public"
TERM = "2026-fall"
SCHEMA = {
    "meetings": ("subject course ref section index type type_label days start end first last "
                 "building room clock_status source_key status_code part_of_term "
                 "date_basis meeting_status section_credits co_requests section_flags").split(),
    "courses": ("subject course nominal_credits undergraduate_hours graduate_hours cross_list "
                "course_flags components source_key").split(),
    "rooms": "building room capacity kind features service source_key".split(),
}


def room_key(building, room):
    """Exact within-school match after case-folding and whitespace normalization."""
    if not building or not room:
        return None
    return " | ".join(" ".join(s.split()).casefold() for s in (building, room))


def metadata(school_id):
    folder = DATA / school_id
    if school_id not in school_ids():
        raise KeyError(school_id)
    meta = json.loads((folder / "index.json").read_text("utf8"))
    if meta["school_id"] != school_id or meta["term"] != TERM:
        raise ValueError("Unexpected campus or term")
    if meta["schema"] != {k: SCHEMA[k] for k in meta["parts"]}:
        raise ValueError("Unrecognized snapshot layout")
    return meta


def school_ids():
    return tuple(sorted(p.parent.name for p in DATA.glob("*/index.json")))


def _rows(meta, kind):
    school = meta["school_id"]
    for part in meta["parts"].get(kind, []):
        # Git checkouts on Windows can normalize committed text to CRLF.
        blob = (DATA / school / part["name"]).read_bytes().replace(b"\r\n", b"\n")
        if sha256(blob).hexdigest() != part["sha256"]:
            raise ValueError(f"Changed snapshot shard {part['name']}")
        lines = blob.decode("utf8").splitlines()
        if len(lines) != part["records"]:
            raise ValueError("Snapshot count mismatch")
        for line in lines:
            record = dict(zip(SCHEMA[kind], json.loads(line), strict=True))
            src = meta["sources"][record["source_key"]]
            record.update(school_id=school, term=meta["term"], source=src["url"],
                          snapshot=meta["version"])
            yield record


def rooms(school_id):
    """Yield public room dimensions, never inferred section seats or availability."""
    meta = metadata(school_id)
    if "rooms" not in meta["parts"]:
        raise ValueError("Room evidence unavailable")
    for r in _rows(meta, "rooms"):
        r["room_id"] = room_key(r["building"], r["room"])
        src = meta["sources"][r["source_key"]]
        r.update(capacity_basis=src["scope"], edition=src["edition"])
        yield r


def course_facts(school_id):
    """Course-level credit evidence. No numeric course-level assumptions."""
    meta = metadata(school_id)
    if "courses" not in meta["parts"]:
        raise ValueError("Course evidence unavailable")
    yield from _rows(meta, "courses")


def meetings(school_id):
    """Each row is one recorded meeting, including untimed or unresolved rows.

    A room_id requires a match in this snapshot's classroom inventory.
    location_id can still identify an unlisted location within one campus.
    section_credits and course-level flags are evidence, not entitlements.
    """
    meta = metadata(school_id)
    if "meetings" not in meta["parts"]:
        raise ValueError("Schedule evidence unavailable")
    known = {r["room_id"] for r in rooms(school_id)} if "rooms" in meta["parts"] else set()
    facts = {(f["subject"], f["course"]): f for f in course_facts(school_id)}
    for r in _rows(meta, "meetings"):
        key = room_key(r["building"], r["room"])
        r.update(location_id=key, room_id=key if key in known else None)
        course = facts[r["subject"], r["course"]]
        for attr in ("nominal_credits", "undergraduate_hours", "graduate_hours",
                     "cross_list", "course_flags", "components"):
            r[attr] = course[attr]
        yield r


def section_key(row):
    return tuple(row[k] for k in ("school_id", "subject", "course", "ref"))


def summarize(school_id):
    meta = metadata(school_id)
    report = {
        "school_id": school_id, "term": meta["term"],
        "room_records": None, "with_capacity": None, "courses": None,
        "section_keys": None, "meeting_rows": None, "timed_rows": None,
        "dated_timed_rows": None, "timed_room_matches": None,
        "complete_timed_sections": None, "complete_dated_room_sections": None,
        "explicit_ug_credit_courses": None, "official_total_ug_sections": None,
        "availability_verified": None,
    }
    if "rooms" in meta["parts"]:
        places = list(rooms(school_id))
        keys = [x["room_id"] for x in places]
        if None in keys or len(keys) != len(set(keys)):
            raise ValueError(f"Missing or ambiguous room key in {school_id}")
        for r in places:
            n = r["capacity"]
            if n is not None and (type(n) is not int or n <= 0):
                raise ValueError("Expected positive seating capacity or null")
        report.update(room_records=len(places), with_capacity=sum(r["capacity"] is not None for r in places))
    if "meetings" not in meta["parts"]:
        return report
    courses = list(course_facts(school_id))
    if len(courses) != len({(f["course"], f["subject"]) for f in courses}):
        raise ValueError("Duplicate course")
    counts = Counter()
    complete = defaultdict(list)
    for r in meetings(school_id):
        counts["rows"] += 1
        if not all(r[k] for k in ("subject", "course", "ref", "source")):
            raise ValueError("Missing section identity or source")
        timed = r["clock_status"] == "fixed"
        if timed:
            _days(r["days"])
            _clock(r["start"], r["end"])
        elif r["clock_status"] not in ("arranged", "organizational", "unknown"):
            raise ValueError("Unrecognized time status")
        dated = bool(r["first"] and r["last"])
        if r["first"] or r["last"]:
            _range(r["first"], r["last"])
        counts["fixed"] += timed
        counts["dated_fixed"] += timed and dated
        counts["fixed_match"] += timed and r["room_id"] is not None
        complete[section_key(r)].append((r["index"], timed, timed and dated and r["room_id"] is not None))
    for group in complete.values():
        if sorted(x[0] for x in group) != list(range(1, len(group) + 1)):
            raise ValueError("Meeting index gap or duplication")
    report.update(courses=len(courses), section_keys=len(complete), meeting_rows=counts["rows"],
                  timed_rows=counts["fixed"], dated_timed_rows=counts["dated_fixed"],
                  timed_room_matches=counts["fixed_match"],
                  complete_timed_sections=sum(all(x[1] for x in g) for g in complete.values()),
                  complete_dated_room_sections=sum(all(x[2] for x in g) for g in complete.values()),
                  explicit_ug_credit_courses=sum(bool(f["undergraduate_hours"]) for f in courses)
                  if meta["credit_split"] else None)
    return report


if __name__ == "__main__":
    print(json.dumps([summarize(k) for k in school_ids()], indent=2))
