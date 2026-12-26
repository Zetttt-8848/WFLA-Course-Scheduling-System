"""Structured curriculum groups and degree-specific restrictions from USC Dramatic Arts."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from ...model import digest, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import candidates
from ...verify import require
from ..westwood.proof import seal
from . import source

SCHOOL = "usc.edu"
UNIT = "USC School of Dramatic Arts"
RELEASE = Path(__file__).parent / "data"
VERSION = "usc-drama-v1"
SEAL = "4b550cfd2d20e18c3b4b57ccfc591feb173effa8b3facb329c777f890ce71606"
NAMED = {"course", "one_of"}
METRICS = ("evidence", "named_list", "sample", "sample_with_year_code", "sample_with_four_year_codes")


def directory():
    return {p["name"]: p for p in candidates(SCHOOL) if p["identity"] == UNIT}


def sources(folder=RELEASE):
    return read_json(folder / "sources.json")["items"]


def programs(folder=RELEASE):
    """Link each emphasis by title, without inheriting sample groups from its parent."""
    refs = directory()
    for entry in sources(folder)[1:]:
        facts = entry["facts"]
        shared = {"url": entry["url"], "program_page": entry["slug"], "catalogue_pointer_read": False}
        name = entry["name"]
        yield {**refs[name], "directory_url": refs[name]["url"], **shared, "facts": facts,
               "has_groups": entry["slug"] != source.VPA, "parent_id": None}
        for emphasis in facts.get("emphases", []):
            row = refs[emphasis["name"]]
            conditions = {key: facts[key] for key in ("earliest_emphasis_semester", "elective_line")}
            if emphasis["name"] == facts["audition"]["for"]:
                conditions["audition"] = facts["audition"]
            yield {**row, "directory_url": row["url"], **shared, "parent_id": refs[name]["program_id"],
                   "has_groups": False, "facts": {**emphasis, **conditions}}


def load_paths(folder=RELEASE):
    """Heading year is explicit. Each pair is printed in order with no season labels."""
    refs = directory()
    src = {s["slug"]: s for s in sources(folder)}
    for p in read_rows(folder / "groups.jsonl"):
        meta = src[p["slug"]]
        program = refs[meta["name"]]
        yield {"id": "usc-drama-"+p["slug"], "program_id": program["program_id"],
               "school_id": SCHOOL, "name": program["name"], "unit_ids": program["unit_ids"],
               "url": meta["url"], "status": "illustrative_groups", "catalog_year": None,
               "approval_warning": meta["facts"]["approval_note_line"] is not None, **p}


def group_options(year, *, program_id=None, folder=RELEASE):
    """Two blocks per year by original order. No generated Fall or Spring assignment."""
    for path in load_paths(folder):
        if program_id and path["program_id"] != program_id:
            continue
        for g in path["groups"]:
            if g["year"] != year:
                continue
            items = g["items"]
            yield {k: path[k] for k in ("id", "program_id", "name", "url", "approval_warning")} | {
                **g, "named_slots": [s["slot"] for s in items if s["kind"] in NAMED],
                "without_units": [s["slot"] for s in items if s["units"] is None],
                "printed_numerals_sum": sum(s["units"][0] for s in items if s["units"])}


def _years(path):
    return {g["year"] for g in path["groups"] if any(x["kind"] in NAMED for x in g["items"])}


def support(folder=RELEASE):
    for p in programs(folder):
        yield "evidence", p["program_id"], p["url"]
    for path in load_paths(folder):
        years = _years(path)
        for metric in METRICS[1:4]:
            yield metric, path["program_id"], path["url"]
        if years == {1, 2, 3, 4}:
            yield METRICS[4], path["program_id"], path["url"]


def manifest(folder):
    docs = read_json(folder / "sources.json")
    indexed = docs["items"]
    require(len(indexed) == 9 and indexed[0]["linked"] == sorted(m["url"] for m in indexed[1:]),
            "index mismatch")
    programs_found = list(programs(folder))
    chart = list(load_paths(folder))
    ids = [a["program_id"] for a in programs_found]
    require(len(ids) == len(set(ids)) and set(directory()) == {a["name"] for a in programs_found}, "degree scope")
    expected = {p["program_id"] for p in programs_found if p["has_groups"]}
    require(expected == {p["program_id"] for p in chart} and len(expected) == len(chart), "path linkage")
    stats = []
    for p in chart:
        require([(g["year"], g["group"]) for g in p["groups"]] ==
                [(y, k) for y in range(1, 5) for k in (1, 2)], "group order")
        require(all(g["season"] is None for g in p["groups"]), "unverified season")
        for g in p["groups"]:
            require([s["slot"] for s in g["items"]] == list(range(1, len(g["items"])+1)), "slot order")
        labels = {c for g in p["groups"] for s in g["items"] if s["kind"] in NAMED for c in s["codes"]}
        require(len(labels) >= 2 and _years(p), "review sparse list")
        stats.append({"id": p["id"], "program_id": p["program_id"], "years_with_named_slots": sorted(_years(p)),
                      "named_labels": len(labels), "catalog_year": None})
    slots = [s for p in chart for g in p["groups"] for s in g["items"]]
    counts = defaultdict(set)
    for key, pid, _ in support(folder):
        counts[key].add(pid)
    summary = {"directory_school_unit_ids": len(directory()), "page_count_excluding_index": len(indexed)-1,
               "linked_programs": len(programs_found), "groups_by_year": sum(len(p["groups"]) for p in chart),
               "season_assigned": 0, "paths": len(chart), "slots": len(slots),
               "kinds": dict(Counter(s["kind"] for s in slots)),
               "with_approval_warning": sum(p["approval_warning"] for p in chart),
               "without_unit_numeral": sum(s["units"] is None for s in slots),
               "multi_named_groups": sum(sum(s["kind"] in NAMED for s in g["items"]) >= 2
                                         for p in chart for g in p["groups"]),
               "by_metric": {k: len(counts[k]) for k in METRICS}}
    return {"version": VERSION, "school_id": SCHOOL, "status": "undated_curriculum_groups",
            "reviewed": docs["reviewed"], "summary": summary, "paths": stats,
            "directory_sha256": digest(packed(directory()).encode()),
            "files": {n: seal(folder / n) for n in ("sources.json", "groups.jsonl")}}


def publish(raw, folder, reviewed):
    require(not folder.exists(), "fresh folder required")
    date.fromisoformat(reviewed)
    docs, groups = source.extract(raw)
    folder.mkdir(parents=True, exist_ok=False)
    write_json(folder / "sources.json", {"reviewed": reviewed, "items": docs})
    write_rows(folder / "groups.jsonl", groups)
    write_json(folder / "coverage.json", manifest(folder))
    return seal(folder / "coverage.json")


def verify(folder=RELEASE):
    path = folder / "coverage.json"
    require(seal(path) == SEAL, "release checksum")
    report = read_json(path)
    require(report == manifest(folder), "curriculum or directory change")
    return report["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": "undated", "scenario_id": "usc_drama_year_groups",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "no_season_labels_approval_warnings_and_component_identity",
           "artifact_path": "university/catalogs/pathways/drama/data/coverage.json"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--raw", type=Path)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--reviewed")
    args = cli.parse_args()
    if args.raw or args.out or args.reviewed:
        require(all((args.raw, args.out, args.reviewed)), "require --raw --out --reviewed")
        print(publish(args.raw, args.out, args.reviewed))
    else:
        print(packed(verify()))
