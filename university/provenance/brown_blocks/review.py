"""Independently re-parse the archived Brown CS week and compare the published blocks."""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from pathlib import Path
import re

from ...campus.protocol import digest
from ..relocations.review import NONE, official, read, require
from .policy import GRID, LOOKUP, fall_u_dates, kind, overlaps, room_notice, screen


HERE = Path(__file__).resolve().parent
POLICIES = HERE.parents[1] / "policies"
FROZEN = "3dc210df945db09d914342ee8fcdb5d4aec9791a4ecb4bab0ef424a36533781f"
SCHEMA = "brown-cs-blocks-v1"
WEEK = dict(zip("Monday Tuesday Wednesday Thursday Friday".split(), "MTWRF"))


def load():
    evidence = read(HERE / "evidence.json")
    require(digest(evidence) == FROZEN, "Evidence changed, review required")
    urls = [x["url"] for x in evidence["sources"].values()]
    require(len(urls) == len(set(urls)) and all(official("brown.edu", u) for u in urls),
            "Duplicate or unofficial evidence")
    files = {}
    for filename, expected in evidence["files"].items():
        data = read(POLICIES / (filename + ".json"))
        obj = data["brown.edu"] if filename == "profiles" else data
        require(digest(obj) == expected, "Prior policy input changed, review required")
        files[filename] = obj
    return evidence, files["brown-fall"], files["brown-rules"], files["profiles"]


def _clock(token):
    return datetime.strptime(token, "%I:%M%p" if ":" in token else "%I%p").strftime("%H:%M")


def parse(data):
    seen = set()
    rows = []
    for key, page in data["sections"].items():
        require(re.fullmatch(r"csci[0-9]{4}(?:-[a-z])?", key)
                and page["source"] == f"https://cs.brown.edu/courses/info/{key}/"
                and page["retrieved"] == data["retrieved"], "Unexpected archive scope")
        raw, = page["rows"]
        crn = raw["CRN"]
        require(re.fullmatch(r"[0-9]{5}", crn) and crn not in seen, "Repeated or malformed CRN")
        seen.add(crn)
        d, clock = raw["Meets"].split()
        days = d.replace("Th", "R")
        start, end = map(_clock, clock.split("-"))
        require(days == "".join(WEEK[g[0]] for g in page["grid"])
                and all(g[1] == clock.replace("pm", "").replace("am", "") for g in page["grid"])
                and "".join(c for c in "MTWRF" if c in days) == days and start < end,
                "Week and detail disagree")
        cap, label = None, raw.get("Max Seats")
        if label is not None:
            m = re.fullmatch(r"([0-9]+)( Full)?", label)
            require(m is not None, "Malformed published limit")
            cap = int(m[1])
        n = int(key[4:8])
        band = "undergraduate" if n < 1000 else "mixed" if n < 2000 else "graduate"
        pattern = (days, start, end)
        rows.append(dict(course=key.upper(), crn=crn, pattern=pattern, level=band,
                         weekly=len(days), source=page["source"], limit_label=label,
                         posted=cap, block=LOOKUP.get(pattern, "off_grid")))
    return rows


def counts(rows):
    return {"crns": len(rows), "weekly_positions": sum(r["weekly"] for r in rows)}


def build():
    data, cs, rules, profile = load()
    require(cs["term"] == data["term"] == profile["term"] == "2026-fall"
            and cs["school_id"] == data["school_id"] == profile["school_id"] == "brown.edu"
            and cs["retrieved"] == rules["retrieved"], "Term or campus mismatch")
    refs = data["sources"]
    require(profile["sources"]["s4"]["url"] == refs["browngrid"]["url"]
            and rules["registration"]["source"] == refs["reg"]["url"], "Source mismatch")
    old = {(s["days"], s["start"], s["end"]) for s in profile["templates"]}
    require(old == {GRID[k] for k in "ABCDEFGHIJK"}, "Original templates changed")
    rows = parse(cs)
    by_level = {band: counts([r for r in rows if r["level"] == band])
                for band in ("undergraduate", "mixed", "graduate")}
    scoped = [r for r in rows if r["level"] != "graduate"]
    by_course = {r["course"]: r for r in scoped}
    by_type = {group: counts([r for r in scoped if kind(r["block"]) == group])
               for group in ("standard", "seminar", "off_grid")}
    old_match = counts([r for r in scoped if r["pattern"] in old])
    current = counts([r for r in scoped if r["block"] != "off_grid"])
    frequency = Counter(r["block"] for r in scoped)
    distribution = {k: sum(kind(b) == k for b in frequency) for k in ("standard", "seminar")}
    exceptions = {}
    for course, (source, crn, block, label) in data["crosschecks"].items():
        r = by_course[course]
        require((r["source"], r["crn"], r["block"], r["limit_label"])
                == (refs[source]["url"], crn, block, label), "Rechecked class changed")
        conflicts = sorted(b for b, p in GRID.items() if b != block and overlaps(r["pattern"], p))
        exceptions[course] = {"crn": crn, "pattern": list(r["pattern"]), "block": block,
                              "overlapping_patterns": conflicts, "max_seats": label,
                              "target": None, "verified_role": None, "source": source}
    locs = data["rooms"]
    require(rules["courses"]["CSCI0111-E"]["lecture_room"] == locs["lectures"]["CSCI0111-E"][0],
            "Archive and room evidence disagree")
    named = [f"BH {k}" for k in locs["named"]]
    inferred = [f"BH {k}" for k in locs["within_range_listed"]]
    group = named + inferred
    require(len(group) == 10 and all(room_notice(locs, data["term"], r)["withhold"] for r in group),
            "Check planned exclusions")
    comparisons = {}
    for course, (room, capacity) in locs["lectures"].items():
        row = by_course[course]
        comparisons[course] = {"room": room, "capacity": capacity, "posted": row["posted"],
                               "capacity_minus_posted": capacity - row["posted"],
                               "known_available_seats": None, "notice": room_notice(locs, data["term"], room)}
    for course, obj in exceptions.items():
        known = comparisons.get(course, {})
        obj["policy"] = screen(block=obj["block"], room_capacity=known.get("capacity"),
                               withhold_room=known.get("notice", {}).get("withhold"))
    dates = fall_u_dates(profile["calendar"])
    result = dict(schema=SCHEMA, checked=data["checked"], school_id=data["school_id"], term=data["term"],
                  evidence_type="real_partial", status="reference_only", holdout_eligible=False,
                  digest=FROZEN, archived=cs["retrieved"], by_level=by_level, archive=counts(rows),
                  in_scope=counts(scoped), original_grid=old_match, expanded_grid=current,
                  frequencies=dict(sorted(frequency.items())), distinct=distribution, by_type=by_type,
                  early_reuse_verified=None, crosschecks=exceptions, room_comparisons=comparisons,
                  labels_missing_limit=sum(r["posted"] is None for r in scoped),
                  planned_rooms={"named": named, "inferred": inferred, "actual_fall_verified": None},
                  room_missing=len(scoped) - len(comparisons),
                  known_matches=sum(v["room"] in group for v in comparisons.values()),
                  u_dates=dates, **NONE)
    return result


def progress_rows():
    report = build()
    coverage = {k: report[k] for k in ("in_scope", "original_grid", "expanded_grid", "room_missing")}
    coverage.update(scope="archived_cs_undergraduate_or_mixed_crns", planned_closure_count=10)
    yield dict(school_id="brown.edu", term=report["term"], scenario_id="cs_block_policy_reconciliation",
               run_id=SCHEMA, coverage=coverage, evidence_type="real_partial", status="reference_only",
               blocker="no_campus_demand_or_verified_room_role_target_and_recovery_links",
               artifact_path="university/provenance/brown_blocks/README.md", **NONE)
