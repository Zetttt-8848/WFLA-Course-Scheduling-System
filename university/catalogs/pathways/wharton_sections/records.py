"""Wharton WU schedules with independent AM/PM corroboration and explicit uncertainty."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
import re

from ...model import BASE, digest, packed, read_json, read_rows, write_json, write_rows
from ...verify import require
from ..fetch import CACHE, load
from ..records import seal
from .source import PAGES, TERMS, POLICY, SPECIAL, collect, deadlines, iso_date, query, validate

SCHOOL = "upenn.edu"
VERSION = "wharton-ug-sections-1"
RELEASE = BASE / "pathways/wharton_sections/data"
SEAL = "fc634261cb81fc8a4be643816c9b95f3dae4530de7ff3f6b56bd3202728d7861"
FALL = "202630"
# Pennbook, Policy on Class Meeting Times, p.1, revision May 2021.
COMMON = ["08:30", "10:15", "12:00", "13:45", "15:30", "17:15", "19:00", "20:30"]
PLACEHOLDERS = {("ONL", "0"), ("NRN", "00"), ("WHRT", "RM")}


def minutes(value):
    h, m = map(int, value.split(":"))
    require(0 <= h <= 23 and 0 <= m < 60, "clock")
    return 60 * h + m


def candidates(start, end):
    """Policy-aligned alternatives only. Exceptions are possible. Never impute a TBA."""
    if (start, end) == ("TBA", "TBA"):
        return []
    raw = minutes(start)
    stop = minutes(end)
    require(60 <= raw < 780 and 60 <= stop < 780, "12 hour clock")
    length = (stop - raw) % 720
    require(length, "unknown duration")
    times = []
    for label in COMMON:
        slot = minutes(label)
        if slot % 720 == raw % 720 and slot + length < 1440:
            h, m = divmod(slot + length, 60)
            times.append([label, f"{h:02}:{m:02}"])
    return times


def match(row, corroboration):
    sid = row["section_id"]
    times = candidates(row["start_time"], row["stop_time"])
    keys = {"first": iso_date(row["start_date"]), "last": iso_date(row["end_date"]), "days": row["days_code"]}
    mismatch = []
    chosen = None
    if corroboration:
        require(corroboration["section_id"] == sid, "corroboration key")
        mismatch = [k for k, v in keys.items() if v != corroboration[k]]
        for raw, name in [("start_time", "start"), ("stop_time", "end")]:
            if row[raw] == "TBA" or minutes(row[raw]) % 720 != minutes(corroboration[name]) % 720:
                mismatch.append(name)
        if mismatch:
            status = "source_conflict"
        else:
            chosen = [corroboration["start"], corroboration["end"]]
            status = "independent_ampm"
    elif not times or not keys["days"]:
        status = "unspecified"
    elif len(times) == 1:
        status = "unique_policy_candidate"
    else:
        status = "multiple_policy_candidates"
    room = row["building_code"], row["room_number"]
    return {**keys, "course": sid[:-7] + " " + sid[-7:-3], "section": sid[-3:], "section_id": sid,
            "credits": float(row["credits"]), "building": room[0], "room": room[1],
            "room_key": None if room in PLACEHOLDERS else ":".join(room),
            "start_raw": row["start_time"], "end_raw": row["stop_time"],
            "start": chosen[0] if chosen else None, "end": chosen[1] if chosen else None,
            "clock_status": status, "clock_candidates": times, "conflicts": mismatch,
            "exception": corroboration}


def load_inputs(folder=RELEASE):
    data = read_rows(folder / "sources.jsonl")
    lookup = {(r["term"], r["page"]): r for r in data if "term" in r}
    tables = read_json(folder / "deadlines.json")
    return lookup, tables


def from_rows(data, tables, term):
    cross = {r["section_id"]: r for r in tables["special"]} if term == FALL else {}
    for page, i, row in data:
        result = match(row, cross.get(row["section_id"]))
        yield {"school_id": SCHOOL, "term": term, "term_label": TERMS[term],
               "source": page["page"], "public_query": page["url"], "source_row": i,
               "ug_basis": "department_undergraduate_schedule_wu",
               "secondary_source": SPECIAL if result["exception"] else None, **result}


def rows_for(folder, lookup, term):
    path = folder / (term + ".jsonl")
    if not path.exists() and all(lookup[term, page]["count"] == 0 for page in PAGES.values()):
        return
    for r in read_rows(path):
        yield lookup[term, PAGES[r["dept"]]], r["row"], r["facts"]


def sections(term=FALL, *, folder=RELEASE):
    """Return all published WU sections, preserving ambiguous and missing times."""
    if term not in TERMS:
        raise ValueError("term must be one of " + ",".join(TERMS))
    lookup, tables = load_inputs(folder)
    return list(from_rows(rows_for(folder, lookup, term), tables, term))


def meetings(term=FALL, *, allow_policy=False, folder=RELEASE):
    """Return only section-time pairs with matching evidence unless explicitly modeling a clock."""
    result = []
    for s in sections(term, folder=folder):
        if s["clock_status"] == "independent_ampm":
            result.append({**s, "estimated": False})
        elif allow_policy and s["clock_status"] == "unique_policy_candidate":
            start, end = s["clock_candidates"][0]
            result.append({**s, "start": start, "end": end, "estimated": True, "policy": POLICY})
    return result


def exception_rows(folder=RELEASE):
    """Read an independent list of deadlines and times. Inclusion does not attest eligibility."""
    data = read_json(folder / "deadlines.json")
    return [{**r, "source": SPECIAL, "term": FALL} for r in data["special"]]


def shared_locations(rows):
    """Same place, day pattern, raw clocks and date bounds. Do not infer cross-listing."""
    groups = defaultdict(list)
    for r in rows:
        if r["room_key"] and r["days"]:
            signature = tuple(r[k] for k in ["room_key", "days", "first", "last", "start_raw", "end_raw"])
            groups[signature].append(r["section_id"])
    return [sorted(ids) for ids in groups.values() if len(ids) > 1]


def summary(folder):
    result = {}
    lookup, tables = load_inputs(folder)
    unique = {r["section_id"] for r in tables["special"]}
    for term in TERMS:
        ids = sections(term, folder=folder)
        course = {r["course"] for r in ids}
        sections_set = {r["section_id"] for r in ids}
        clocks = Counter(r["clock_status"] for r in ids)
        result[term] = {
            "term": TERMS[term],
            "public_list_rows": {dept: lookup[term, page]["count"] for dept, page in PAGES.items()},
            "rows": len(ids), "section_ids": len(sections_set), "course_codes": len(course),
            "multirow_section_ids": sum(v > 1 for v in Counter(r["section_id"] for r in ids).values()),
            "days_and_raw_clocks": sum(bool(r["days"]) and r["start_raw"] != "TBA" for r in ids),
            "clock_status": dict(clocks), "verified_meetings": clocks["independent_ampm"],
            "with_policy_estimates": clocks["independent_ampm"] + clocks["unique_policy_candidate"],
            "credit_labels": dict(Counter(str(r["credits"]) for r in ids)),
            "unusable_location_codes": sum(r["room_key"] is None for r in ids),
            "matching_place_and_raw_window": shared_locations(ids),
            "date_windows": len({(r["first"], r["last"]) for r in ids})}
        if term == FALL:
            result[term]["independent"] = {
                "listed_ids": len(unique), "overlap": len(unique & sections_set),
                "additional_unmerged_ids": sorted(unique - sections_set),
                "disagreements": {r["section_id"]: r["conflicts"] for r in ids if r["conflicts"]}}
    return result


def build(cache, filtered, folder, refresh=False):
    prior = {s["url"]: s for s in read_rows(RELEASE / "sources.jsonl")} if RELEASE.exists() else {}
    source = collect(cache, filtered, refresh, prior)
    evidence = deadlines(load(cache, SPECIAL))
    shards = {k: [] for k in TERMS}
    for s in source:
        if "rows" in s:
            dept, = [label for label, page in PAGES.items() if page == s["page"]]
            for i, facts in enumerate(s.pop("rows"), 1):
                shards[s["term"]].append({"dept": dept, "row": i, "facts": facts})
        require(not prior or prior.get(s["url"]) == s, "changed source requires review")
    folder.mkdir(parents=True)
    write_rows(folder / "sources.jsonl", source)
    for term, rows in shards.items():
        if rows:
            write_rows(folder / (term + ".jsonl"), rows)
    write_json(folder / "deadlines.json", evidence)
    report = {"schema": VERSION, "school_id": SCHOOL,
              "policy": {"url": POLICY, "reviewed": "2026-12-20", "edition": "2021-05", "page": 1,
                         "common_starts": COMMON},
              "scope": {"departments": len(PAGES), "requests": len(PAGES) * len(TERMS),
                        "institution_denominator": None},
              "summary": summary(folder), "files": seal(folder)}
    write_json(folder / "coverage.json", report)


def verify(folder=RELEASE):
    require(digest((folder / "coverage.json").read_bytes().replace(b"\r\n", b"\n")) == SEAL,
            "new version requires review")
    record = read_json(folder / "coverage.json")
    require(record["schema"] == VERSION and record["files"] == seal(folder), "release mismatch")
    require(record["policy"]["common_starts"] == COMMON and record["policy"]["url"] == POLICY, "policy")
    lookup, tables = load_inputs(folder)
    source = read_rows(folder / "sources.jsonl")
    require(len(source) == len(PAGES) + 1 + len(PAGES) * len(TERMS), "source count")
    require({r["url"] for r in source if "term" not in r} == {*PAGES.values(), SPECIAL}, "public pages")
    for r in source:
        date.fromisoformat(r["accessed"])
        require(re.fullmatch("[a-f0-9]{64}", r["sha256"]), "source digest")
    require(set(lookup) == {(t, page) for t in TERMS for page in PAGES.values()}, "filter coverage")
    require(len(tables["special"]) == len({r["section_id"] for r in tables["special"]}), "deadline duplicates")
    rules = {(r["table"], r["row"]) for r in tables["rules"]}
    for row in tables["special"]:
        require((row["deadline_table"], row["deadline_row_candidate"]) in rules, "deadline link")
        require(row["first"] <= row["last"] and minutes(row["start"]) < minutes(row["end"]), "special window")
    for term in TERMS:
        seen = Counter()
        for src, n, facts in rows_for(folder, lookup, term):
            seen[src["page"]] += 1
            validate(facts)
            require(n == seen[src["page"]], "row locator")
        for page in PAGES.values():
            src = lookup[term, page]
            require(query(src["department"], term) == src["url"] and seen[page] == src["count"], "filter audit")
        batch = sections(term, folder=folder)
        require(len(batch) == len({r["section_id"] for r in batch}), "multirow data needs review")
        for row in batch:
            require(row["first"] <= row["last"], "date window")
            require(bool(row["start"]) == (row["clock_status"] == "independent_ampm"), "unverified time")
            if row["start"]:
                require([row["start"], row["end"]] in row["clock_candidates"], "policy exception review")
    result = summary(folder)
    require(record["summary"] == result, "release counts")
    return result


def progress_rows():
    report = read_json(RELEASE / "coverage.json")
    for term, data in report["summary"].items():
        if not data["rows"]:
            continue
        fields = {k: v for k, v in data.items() if k not in ("independent", "matching_place_and_raw_window")}
        yield {"school_id": SCHOOL, "term": TERMS[term], "scenario_id": "wharton_sections_" + term,
               "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
               "coverage": fields, "blocker": "partial_departments_missing_ampm_links_capacity_or_demand",
               "artifact_path": "university/catalogs/pathways/wharton_sections/data/coverage.json"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--filtered", type=Path, default=Path("tmp/catalogs/wpenn"))
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    if args.out:
        build(args.cache, args.filtered, args.out, args.fetch)
    elif args.fetch:
        parser.error("--out required")
    print(packed(verify(args.out or RELEASE)))
