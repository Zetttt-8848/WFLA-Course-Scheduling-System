"""Georgia Tech Math meeting patterns and independently versioned Atlanta room facts."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re

from . import _clock, _days
from .atlanta_sources import AV, BUILDINGS, CATALOG, HISTORY, LINKS, SCHEDULE

SCHOOL = "gatech.edu"
DATA = Path(__file__).with_name("atlanta-fall")
FILES = ("academics", "inventory", "references")
# Manual crosswalk to the Atlanta AV building index. Room numbers remain literal.
BUILDING_CODES = {
    "Boggs": "103", "CULC": "166", "Clough": "166", "College of Computing": "050",
    "D.M. Smith": "024", "Engineering Sci": "041", "George Tower": "220",
    "Howey Physics": "081", "Instructional Center": "055", "J. Erskine Love": "144",
    "Klaus": "153", "Manufacture R": "135", "Scheller Coll": "172", "Skiles": "002",
    "Van Leer": "085", "Weber SST III": "098", "West Architecture": "075",
}


def _read(path):
    return json.loads(path.read_text("utf8"))


def export(cache, dest, version):
    if dest.exists():
        raise ValueError("Choose a new target to preserve older releases")
    info = {"school_id": SCHOOL, "term": "2026-fall", "version": version,
            "sources": {}, "building_codes": BUILDING_CODES, "files": {}}

    def take(name, expected):
        rec = _read(cache / (name + ".json"))
        if rec["source"]["url"] != expected:
            raise ValueError("Unexpected URL")
        info["sources"][name] = rec["source"]
        return rec["facts"]

    academics = {k: take(k, url) for k, url in (("math", SCHEDULE), ("ug", CATALOG), ("policy", LINKS))}
    inventory = {}
    for code, name in take("buildings", BUILDINGS).items():
        if not re.fullmatch(r"\d{3}[a-z]?", code):
            raise ValueError("Unexpected building")
        rooms = take(code, AV + "/building/" + code + "/")
        if any(not re.fullmatch(r"[A-Z0-9-]+", room) for room, _ in rooms):
            raise ValueError("Unexpected classroom identifier")
        inventory[code] = {"name": name, "rooms": rooms}
    if set(BUILDING_CODES.values()) - set(inventory):
        raise ValueError("Review changed building identifiers")
    references = {k: take("history-" + k, url) for k, url in HISTORY.items()}
    dest.mkdir(parents=True)
    for name, item in zip(FILES, (academics, inventory, references), strict=True):
        raw = (json.dumps(item, ensure_ascii=False, indent=2) + "\n").encode()
        if b"@" in raw or len(raw) > 750 * 1024:
            raise ValueError("Check output size or unexpected contact information")
        (dest / (name + ".json")).write_bytes(raw)
        info["files"][name] = sha256(raw).hexdigest()
    (dest / "index.json").write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n",
                                     "utf8", newline="\n")


def metadata():
    info = _read(DATA / "index.json")
    if info["school_id"] != SCHOOL or info["term"] != "2026-fall" or info["building_codes"] != BUILDING_CODES:
        raise ValueError("Unrecognized Atlanta case metadata")
    return info


def _part(meta, name):
    blob = (DATA / (name + ".json")).read_bytes().replace(b"\r\n", b"\n")
    if sha256(blob).hexdigest() != meta["files"][name]:
        raise ValueError("Atlanta case snapshot changed")
    return json.loads(blob)


def _slot(clock):
    if not clock:
        return None
    if not re.fullmatch(r"\d{3,4}", clock):
        raise ValueError("Unexpected clock")
    return clock[:-2].zfill(2) + ":" + clock[-2:]


def _key(code, room):
    return f"Atlanta|{code}|{room}"


def inventory():
    """Yield AV listed spaces, including entries with no published seating."""
    meta = metadata()
    seen = set()
    for code, b in _part(meta, "inventory").items():
        for room, capacity in b["rooms"]:
            room_id = _key(code, room)
            if room_id in seen or capacity is not None and (type(capacity) is not int or capacity <= 0):
                raise ValueError("Duplicate space or invalid seating")
            seen.add(room_id)
            yield dict(school_id=SCHOOL, campus="Atlanta", building_code=code,
                       building=b["name"], room=room, room_id=room_id,
                       nominal_capacity=capacity, source=meta["sources"][code]["url"],
                       retrieved=meta["sources"][code]["retrieved"], term=None,
                       service=None, snapshot=meta["version"])


def references():
    """Earlier and later Registrar lists, neither treated as Fall 2026 service evidence."""
    meta = metadata()
    for edition, rows in _part(meta, "references").items():
        seen = set()
        for code, room, capacity, tech, flags, page in rows:
            room_id = _key(code, room)
            if room_id in seen or type(capacity) is not int or capacity <= 0:
                raise ValueError("Duplicate or invalid reference record")
            seen.add(room_id)
            source = meta["sources"]["history-" + edition]
            yield dict(school_id=SCHOOL, campus="Atlanta", edition=edition,
                       room_id=room_id, building_code=code, room=room, nominal_capacity=capacity,
                       technology=tech, flags=flags, source=source["url"] + f"#page={page}",
                       retrieved=source["retrieved"], fall_service=None)


def _course(number):
    # The departmental spreadsheet drops a leading zero for 0999.
    return "MATH " + number.zfill(4)


def _component(course_num, section, linked):
    if course_num not in linked:
        return None, None
    if re.fullmatch("[A-Z]", section):
        return "lecture", section
    if re.fullmatch(r"[A-Z]\d+", section):
        return "studio", section[0]
    return "unresolved", None


def meetings():
    meta = metadata()
    data = _part(meta, "academics")
    published = meta["sources"]["math"]
    rooms = {r["room_id"]: r for r in inventory()}
    refs = {}
    for r in references():
        refs.setdefault(r["room_id"], {})[r["edition"]] = r["nominal_capacity"]
    ug = dict(data["ug"])
    if len(ug) != len(data["ug"]):
        raise ValueError("Duplicate catalog code")
    seen = set()
    for ref, number, section, days, a, b, building, room in data["math"]:
        if ref in seen or not re.fullmatch(r"\d{5}", ref):
            raise ValueError("Duplicate or missing CRN")
        seen.add(ref)
        start, end = _slot(a), _slot(b)
        fixed = bool(days and start and end)
        if fixed:
            _days(days)
            _clock(start, end)
        elif days or start or end:
            raise ValueError("Review partial period")
        if building == "TBA":
            building = room = None
        code = BUILDING_CODES[building] if building else None
        location = _key(code, room) if code and room else None
        place = rooms.get(location)
        archive = refs.get(location, {}) if place else {}
        agreed = (archive["2025"] if archive.get("2025") is not None and
                  archive.get("2025") == archive.get("spring27") else None)
        component, letter = _component(number, section, data["policy"])
        course = _course(number)
        yield dict(school_id=SCHOOL, term=meta["term"], snapshot=meta["version"],
                   subject="MATH", course=course, source_course_number=number, ref=ref,
                   section=section, index=1, type=component, group_id=f"{course}/{letter}" if letter else None,
                   studio_required=number in data["policy"],
                   ug_catalog_listed=True if number.zfill(4) in ug else None,
                   catalog_credits=ug.get(number.zfill(4)), source=published["url"],
                   retrieved=published["retrieved"], clock_status="fixed" if fixed else "unknown",
                   days=days or None, start=start, end=end, first=None, last=None, date_basis=None,
                   building=building, building_code=code, room=room, location_id=location,
                   room_id=location if place else None, campus="Atlanta" if place else None,
                   nominal_capacity=place["nominal_capacity"] if place else None,
                   reference_capacity=agreed, fall_service=None,
                   room_source=place["source"] if place else None, section_max=None,
                   status_code=None, eligibility_verified=None)


def alternatives():
    """Publish eligible-by-label *candidates*, not permission to register."""
    data = list(meetings())
    lectures = {}
    for r in data:
        if r["type"] == "lecture":
            if r["group_id"] in lectures:
                raise ValueError("Ambiguous lecture")
            lectures[r["group_id"]] = r
    for r in data:
        if r["type"] != "studio":
            continue
        anchor = lectures.get(r["group_id"])
        if not anchor:
            raise ValueError("Unknown lecture group")
        yield dict(course=r["course"], group_id=r["group_id"], lecture=anchor["ref"],
                   studio=r["ref"], times_known=all(s["clock_status"] == "fixed" for s in (anchor, r)),
                   both_av_counts=all(s["nominal_capacity"] is not None for s in (anchor, r)),
                   both_have_reference=all(s["nominal_capacity"] or s["reference_capacity"]
                                           for s in (anchor, r)),
                   policy=LINKS, eligibility_verified=None)


def summarize():
    rooms = list(inventory())
    history = list(references())
    rows = list(meetings())
    pairs = list(alternatives())
    labels = _part(metadata(), "academics")
    return dict(school_id=SCHOOL, term="2026-fall", buildings=len(_part(metadata(), "inventory")),
                av_spaces=len(rooms), av_seating=sum(r["nominal_capacity"] is not None for r in rooms),
                registrar_references=dict(Counter(r["edition"] for r in history)),
                catalog_math_codes=len(labels["ug"]), observed_math_codes=len({r["course"] for r in rows}),
                section_keys=len(rows), timed=sum(r["clock_status"] == "fixed" for r in rows),
                ug_catalog_keys=sum(bool(r["ug_catalog_listed"]) for r in rows),
                exact_room_matches=sum(bool(r["room_id"]) for r in rows),
                with_av_seating=sum(r["nominal_capacity"] is not None for r in rows),
                reference_only=sum(not r["nominal_capacity"] and bool(r["reference_capacity"])
                                   for r in rows),
                linked_course_policy_count=len(labels["policy"]),
                unresolved_labels=sum(r["type"] == "unresolved" for r in rows),
                lecture_groups=len({p["group_id"] for p in pairs}), candidate_pairs=len(pairs),
                both_av_seating=sum(p["both_av_counts"] for p in pairs),
                both_have_reference=sum(p["both_have_reference"] for p in pairs),
                enrollment_capacity=None, availability_verified=None)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--dest", type=Path)
    parser.add_argument("--version", type=date.fromisoformat)
    args = parser.parse_args()
    if any(vars(args).values()):
        if not all(vars(args).values()):
            parser.error("Supply --cache --dest --version together")
        export(args.cache, args.dest, args.version.isoformat())
    else:
        print(json.dumps(summarize(), indent=2))
