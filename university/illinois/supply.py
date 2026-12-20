"""Public meetings and rooms, separately labeled scenario seats and staffing."""
from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
from itertools import combinations
import re

from ..campus.protocol import digest
from ..policies import load_profiles
from ..policies.offerings import course_facts, meetings, metadata, rooms
from .cohort import SCHOOL, TERM


def slot(row):
    return {k: row[k] for k in ("days", "start", "end", "first", "last")}


def overlaps(x, y):
    # Conservative for a proposed new slot. Even disjoint subterms are blocked.
    return (not all(y.get(k) for k in ("days", "start", "end")) or
            bool(set(x["days"]) & set(y["days"])) and
            x["start"] < y["end"] and y["start"] < x["end"])


def candidate(row, occupied, templates):
    """One alternative at most. Screen against all indexed meetings for the room."""
    if not (row["course"] in {"MATH 241", "STAT 400"} and row["type"] == "LEC" and
            (row["days"], row["start"], row["end"]) == ("MWF", "11:00", "11:50")):
        return None
    for t in sorted(templates, key=lambda x: x["start"], reverse=True):
        if (t["status"] == "template" and t["days"] == "MWF" and
                (t["start"], t["end"]) in {("08:00", "08:50"), ("09:00", "09:50"),
                                            ("10:00", "10:50")} and
                not any(overlaps(t, other) for other in occupied[row["room_id"]])):
            return {**slot(row), "start": t["start"], "end": t["end"]}
    return None


def rejection(group, rule, calendar, places):
    if len(group) != 1:
        return "multi_meeting_not_compiled"
    x, = group
    if not re.fullmatch(rule["sections"].get(x["type"], r"(?!)"), x["section"] or ""):
        return "outside_reviewed_registration_path"
    if (x["status_code"] != "A" or x["clock_status"] != "fixed" or x["part_of_term"] != "1"
            or x["first"] != calendar["first"] or x["last"] != calendar["last"]):
        return "not_fixed_full_term"
    if x["co_requests"] or "specialApproval" in x["section_flags"]:
        return "additional_rule"
    if not places.get(x["room_id"], {}).get("capacity"):
        return "unmatched_room"
    expected = str(rule["credits"]) + " hours"
    if x["section_credits"] not in (None, expected):
        return "section_credit_mismatch"
    if x["course"] == "CHEM 232" and x["type"] == "LEC" and x["section_credits"] != expected:
        return "ambiguous_credits"
    return None


def panel(rules):
    profile, meta = load_profiles()[SCHOOL], metadata(SCHOOL)
    if profile["term"] != TERM or meta["term"] != TERM or meta["missing_subjects"]:
        raise ValueError("Unexpected term or missing subjects")
    places = {r["room_id"]: r for r in rooms(SCHOOL)}
    facts = {x["course"]: x for x in course_facts(SCHOOL)}
    groups, occupied = defaultdict(list), defaultdict(list)
    keys = set()
    total = 0
    for r in meetings(SCHOOL):
        total += 1
        keys.add((r["course"], r["ref"]))
        if r["room_id"]:
            occupied[r["room_id"]].append(r)
        if r["course"] in rules:
            groups[r["course"], r["ref"]].append(r)

    accepted, excluded = [], []
    for (c, ref), rows in sorted(groups.items()):
        reason = rejection(rows, rules[c], profile["calendar"], places)
        if reason:
            excluded.append(dict(course=c, ref=ref, section=rows[0]["section"],
                                 meetings=len(rows), reason=reason))
        else:
            accepted.append(rows[0])
    for c, rule in rules.items():
        f = facts[c]
        nominal = "3 OR 4 hours." if c == "CHEM 232" else f"{rule['credits']} hours."
        if (f["nominal_credits"] != nominal or f["cross_list"] != rule.get("aliases", []) or
                f["undergraduate_hours"] and str(rule["credits"]) not in f["undergraduate_hours"]):
            raise ValueError(f"Review course credit or alias changes for {c}")
        lectures = [r for r in accepted if r["course"] == c]
        for prefix in set(x["section"][0] for x in lectures) or {None}:
            if {r["type"] for r in lectures if r["section"][0] == prefix} != set(rule["sections"]):
                raise ValueError(f"Incomplete set of components for {c} {prefix}")

    for x, y in combinations(accepted, 2):
        if x["ref"] == y["ref"] or x["room_id"] == y["room_id"] and overlaps(x, y):
            raise ValueError(f"Duplicate CRN or conflicting room in the panel: {x['ref']}, {y['ref']}")
    scope = {
        "mixed_index_courses": len(facts), "mixed_index_section_keys": len(keys),
        "mixed_index_meetings": total, "undergraduate_section_total": None,
        "reviewed_courses": len(rules), "reviewed_section_keys": len(groups),
        "reviewed_meetings": sum(map(len, groups.values())),
        "retained_section_keys": len(accepted), "removed": excluded,
        "retained_by_course": dict(Counter(x["course"] for x in accepted)),
        "source_version": meta["version"], "index_hash": digest(meta),
        "sources": {k: meta["sources"][k] for k in sorted(
            {"rooms"} | {x["source_key"] for x in accepted})},
        "calendar_source": profile["sources"][profile["calendar"]["source"]],
        "template_source": profile["sources"]["s4"],
    }
    return profile, places, occupied, accepted, scope


def compile_supply(rules, scenario):
    profile, places, occupied, accepted, scope = panel(rules)
    used = sorted({x["room_id"] for x in accepted})
    classrooms = [{"id": rid, "building": places[rid]["building"], "campus": "UIUC",
                   "capacity": places[rid]["capacity"], "features": [],
                   "capacity_basis": "registrar_room_inventory", "availability_verified": None}
                  for rid in used]
    buildings = sorted({r["building"] for r in classrooms})
    travel = {a: {b: scenario["travel"] for b in buildings if a != b} for a in buildings}
    courses = []
    for c, rule in sorted(rules.items()):
        courses.append({
            "id": c, "components": list(rule["sections"]),
            "requires_tags": ["sim-cs-undergraduate", "sim-continuing"],
            **{k: rule[k] for k in ("credits", "prerequisites", "corequisites", "excludes",
                                    "aliases") if k in rule},
            "rule_source": rule["url"],
        })

    patterns, sections, faculty, published = {}, [], [], {}
    num, den = scenario["seat_fraction"]
    for x in accepted:
        ref, cid, kind = x["ref"], x["course"], x["type"]
        room = x["room_id"]
        capacity = places[room]["capacity"] * num // den
        if capacity <= 0:
            raise ValueError("Assumed seats round to zero")
        teacher = "sim-post-" + ref
        times = {"listed": slot(x)}
        alternate = candidate(x, occupied, profile["templates"])
        if alternate:
            times["hypothetical"] = alternate
        options = []
        for label, time in times.items():
            pattern = f"p-{ref}-{label}"
            patterns[pattern] = [time]
            options.append({
                "id": label, "room": room, "pattern": pattern,
                "teachers": [teacher], "capacity": capacity,
                "capacity_basis": "assumed_fraction_of_inventory",
                "time_basis": "course_explorer" if label == "listed" else "assumed_retime",
            })
        # Anonymous single-section teaching posts. No inference about instructor identity,
        # appointments, permissions, teaching preferences or real weekly workload.
        faculty.append({
            "id": teacher, "qualified": [f"{cid}:{kind}"],
            "available": deepcopy(list(times.values())), "max_minutes": 4000,
            "max_sections": 1, "basis": "assumed_single_section_post",
        })
        sections.append({
            "id": ref, "course": cid, "component": kind, "label": x["section"],
            "link": f"{cid}/{x['section'][0]}", "options": options,
            "intensity": 1, "intensity_source": "assumed_uniform",
            "required": True, "status": "scheduled", "source_key": x["source_key"],
            "meeting_index": x["index"], "reported_status_code": x["status_code"],
            "registration_verified": None, "actual_section_limit": None,
            "actual_vacancies": None, "opening_basis": "assumed_in_panel",
        })
        published[ref] = "listed"
    scope.update(rooms=len(used), buildings=len(buildings), alternatives=[
        s["id"] for s in sections if len(s["options"]) > 1])
    return dict(calendar=profile["calendar"], patterns=patterns, rooms=classrooms,
                courses=courses, sections=sections, teachers=faculty, travel=travel,
                published=published), scope
