"""Redacted Fall 2026 observations from public rosters. No admissions or solver claims."""
from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

from . import _clock, _days, _range
from .offerings import TERM, room_key, rooms, section_key

DATA = Path(__file__).resolve().parent / "rosters"
COMMON = ("subject course ref section index days start end clock_status source_key "
          "building room first last date_basis section_credits").split()
COLUMNS = {
    "cornell.edu": COMMON + (
        "career academic_group course_id offer_number type campus location mode consent "
        "graded status_code part_of_term group_id min_units max_units required optional "
        "combinations course_flags section_flags section_first section_last "
        "session_first session_last meeting_number"
    ).split(),
    "columbia.edu": COMMON + (
        "prefix enrollment_denominator alternate_sources section_flags"
    ).split(),
}


def school_ids():
    return tuple(sorted(p.parent.name for p in DATA.glob("*/index.json")))


def metadata(school_id):
    if school_id not in school_ids():
        raise KeyError(school_id)
    info = json.loads((DATA / school_id / "index.json").read_text("utf8"))
    if (info["school_id"] != school_id or info["term"] != TERM
            or info["columns"] != COLUMNS[school_id]):
        raise ValueError("Unexpected campus, term, or schema")
    return info


def _rows(meta, root=DATA):
    school_id = meta["school_id"]
    for part in meta["parts"]:
        raw = (root / school_id / part["name"]).read_bytes().replace(b"\r\n", b"\n")
        if sha256(raw).hexdigest() != part["sha256"]:
            raise ValueError(f"Changed snapshot shard {part['name']}")
        lines = raw.decode("utf8").splitlines()
        if len(lines) != part["records"]:
            raise ValueError("Unexpected row count")
        for line in lines:
            row = dict(zip(COLUMNS[school_id], json.loads(line), strict=True))
            src = meta["sources"][row["source_key"]]
            row.update(school_id=school_id, term=TERM, source=src["url"],
                       snapshot=meta["version"], retrieved=src["retrieved"])
            yield row


def meetings(school_id):
    """One observation per listed meeting. Preserve each official group membership.

    Group numbers are local to one extract. An enrollment denominator is neither
    a room capacity nor proof of unrestricted seat availability. Do not count
    rows as sections or people. Never infer teaching dates from a course code.
    """
    info = metadata(school_id)
    known = {r["room_id"]: r for r in rooms(school_id)}
    for row in _rows(info):
        key = room_key(row["building"], row["room"])
        # The assigned location and the inventory scope use the full name,
        # while the sole verified P5 record spells its building as "Pupin".
        if school_id == "columbia.edu" and key == "pupin laboratories | 428":
            other = known.get("pupin | 428")
            if other and other["capacity_basis"] == "Pupin Laboratories / room 428":
                key = other["room_id"]
        row.update(location_id=key, room_id=key if key in known else None)
        for k in ("type", "career", "campus", "location", "status_code", "group_id",
                  "required", "optional", "combinations", "mode", "consent",
                  "min_units", "max_units", "enrollment_denominator"):
            row.setdefault(k, None)
        if school_id == "cornell.edu":
            row["target_code"] = row["career"]
            row["ug_target"] = {"UG": "undergraduate"}.get(row["career"])
        elif school_id == "columbia.edu":
            row["target_code"] = row["prefix"]
            row["ug_target"] = {"UN": "undergraduate", "GU": "undergraduate_and_graduate"}.get(
                row["prefix"])
        yield row


def page_totals():
    """Columbia page-level N/M for disjoint call-number sets above the disclosure floor."""
    info = metadata("columbia.edu")
    for key, src in info["sources"].items():
        if value := src.get("aggregate"):
            if value["calls"] < 10 or value["numerator"] < 10:
                raise ValueError("Suppressed page total present")
            yield dict(value, source_key=key, source=src["url"], retrieved=src["retrieved"])


def summarize(school_id):
    """QA on observed records only. Does not construct or solve any schedules."""
    meta = metadata(school_id)
    courses, sources, groups = set(), set(), set()
    sections = defaultdict(list)
    refs = {}
    by_group = defaultdict(list)
    counts = Counter()
    for r in meetings(school_id):
        if not all(r[k] for k in ("subject", "course", "ref", "section", "source")):
            raise ValueError("Missing identity")
        key = section_key(r)
        if refs.setdefault(r["ref"], key) != key:
            raise ValueError("Call number spans multiple codes. Review before counting.")
        courses.add(r["course"])
        sources.add(r["source_key"])
        by_group[key, r["group_id"]].append(r["index"])
        if r["group_id"] is not None:
            groups.add((r["course"], r["group_id"]))
        fixed = r["clock_status"] == "fixed"
        if fixed:
            _days(r["days"])
            _clock(r["start"], r["end"])
        elif r["clock_status"] != "unknown":
            raise ValueError("Unexpected clock state")
        if r["first"] or r["last"]:
            _range(r["first"], r["last"])
        if r["enrollment_denominator"] is not None and (
                type(r["enrollment_denominator"]) is not int or r["enrollment_denominator"] < 0):
            raise ValueError("Invalid published enrollment denominator")
        sections[key].append(r)
        counts["rows"] += 1
        counts["timed"] += fixed
        counts["dated"] += fixed and bool(r["first"] and r["last"])
        counts["located"] += fixed and bool(r["location_id"])
        counts["known"] += fixed and bool(r["room_id"])
    if any(sorted(indices) != list(range(1, len(indices) + 1)) for indices in by_group.values()):
        raise ValueError("Meeting index gap or duplication")
    return {
        "school_id": school_id, "term": TERM,
        "index_entries": len(meta["sources"]), "entries_contributing_primary_rows": len(sources),
        "courses": len(courses), "section_keys": len(sections),
        "enrollment_groups": len(groups) or None, "meeting_rows": counts["rows"],
        "timed_rows": counts["timed"], "dated_timed_rows": counts["dated"],
        "located_timed_rows": counts["located"], "inventory_matched_timed_rows": counts["known"],
        "complete_timed_sections": sum(all(r["clock_status"] == "fixed" for r in group)
                                       for group in sections.values()),
        "explicit_ug_audience_sections": sum(bool(g[0]["ug_target"]) for g in sections.values()),
        "sections_with_denominator": sum(g[0]["enrollment_denominator"] is not None
                                         for g in sections.values()),
        "official_total_ug_sections": None, "availability_verified": None,
    }


if __name__ == "__main__":
    print(json.dumps([summarize(k) for k in school_ids()], indent=2))
