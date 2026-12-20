"""Reconcile course indicators and program IDs for non-standard pathways."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from pathlib import Path

from ...model import digest, packed, read_json, write_json
from ...plans.collect import candidates
from ...verify import require
from ..fetch import CACHE
from .sources import MAJORS, MAP, URL, REVIEWED, download, gt_rows, handbook, origins, participation
from .tracks import PROFILES

VERSION = "transitions-1"
RELEASE = Path(__file__).resolve().parent / "crosswalk.json"
SNAPSHOT = "64a284a02f296322ec1f6493ce0d0357552db1eeaa3854c96c35cb03ed389c3c"
EMORY, GT = "emory.edu", "gatech.edu"


def directory(s):
    return {p["name"]: p["program_id"] for p in candidates(s)}


def programs():
    local = directory(EMORY)
    tech = directory(GT)
    return {"partner": {"route_entry": local["Engineering Dual Degree"],
                        "official_major": False, "bba_entry": local["Business Administration"]},
            "destinations": {k: {"handbook_label": v[0], "name": v[1], "program_id": tech[v[1] + " (BS)"],
                                  "gpa_floor": v[2]} for k, v in MAJORS.items()}}


def compare(a, b):
    rows = sorted(a.keys() & b.keys())
    counts = Counter()
    diffs = []
    for code in rows:
        for k in MAJORS:
            x, y = a[code]["roles"][k], b[code]["roles"][k]
            if x != y:
                diffs.append([code, k, x, y])
            else:
                counts[x or "unmarked"] += 1
    return {"common": rows, "common_cells": len(rows) * len(MAJORS), "equal_markers": dict(counts),
            "marker_differences": diffs, "emory_only": sorted(a.keys() - b.keys()),
            "tech_only": sorted(b.keys() - a.keys())}


def describe(emory, tech, coop):
    agree = compare(emory, tech)
    programs_by_id = {p["program_id"]: p["mark"] for p in coop}
    options = programs()["destinations"]
    coops = sum(1 for spec in options.values() if programs_by_id[spec["program_id"]] == "Yes")
    ids = set(directory(GT).values())
    return {"matrix_check": agree, "participation_missing_ids": sorted(ids - programs_by_id.keys()),
            "schools": {
                EMORY: {"directory": len(candidates(EMORY)), "route_entries": 1, "independent_major": False,
                        "published_engineering_schools": 9, "published_engineering_options": 11,
                        "handbook_columns": len(MAJORS), "handbook_rows": len(emory),
                        "linked_destinations": len(options), "modeled_programs": None, "tested_programs": None},
                GT: {"directory": len(candidates(GT)), "co_op_table_entries": len(coop),
                     "co_op_yes": sum(p["mark"] == "Yes" for p in coop),
                     "co_op_blank": sum(p["mark"] is None for p in coop),
                     "admission_columns": len(MAJORS), "admission_rows": len(tech),
                     "linked_destinations": len(options), "destination_co_op_marks": coops,
                     "gpa_33": sum(v["gpa_floor"] == 3.3 for v in options.values()),
                     "gpa_30": sum(v["gpa_floor"] == 3.0 for v in options.values()),
                     "modeled_programs": None, "tested_programs": None},
            }}


def build(cache, path, refresh=False, replay=False):
    require(not path.exists(), "new output file required")
    require(not (refresh and replay), "choose new version or cache replay")
    if refresh:
        download(cache)
    previous = read_json(RELEASE) if replay else {}
    sources = origins(cache, previous.get("sources", {}))
    emory, tech = handbook(cache), gt_rows(cache)
    coop = list(participation(cache, directory(GT)))
    item = {"schema": VERSION, "summary": describe(emory, tech, coop), "sources": sources,
            "periods": {"handbook": "February 2026", "catalog": "2026-2027", "other": None},
            "programs": programs(), "policies": PROFILES, "participation": coop,
            "emory_matrix": emory, "tech_matrix": tech}
    if replay:
        require(previous == item, "new result differs from previous version")
    path.parent.mkdir(exist_ok=True, parents=True)
    write_json(path, item)


def verify(path=RELEASE):
    require(digest(path.read_bytes().replace(b"\r\n", b"\n")) == SNAPSHOT, "unexpected snapshot")
    record = read_json(path)
    require(record["schema"] == VERSION and record["programs"] == programs(), "directory links")
    require(set(record["sources"]) == set(URL), "source coverage")
    for key, p in record["sources"].items():
        require(p["url"] == URL[key] and p["sha256"] == REVIEWED[key], "source review identity")
        date.fromisoformat(p["accessed"])
    require(record["policies"] == PROFILES, "rules require review")
    emory, tech, coop = record["emory_matrix"], record["tech_matrix"], record["participation"]
    for i, (code, oxford, college, notes) in enumerate(MAP, 1):
        item = emory[code]
        require((item["row"], item["oxford"], item["emory"], item["notes"]) ==
                (i, oxford, college, notes), "map changes")
    require(len(emory) == len(MAP), "manual row count")
    for d in (emory, tech):
        require(sorted(item["row"] for item in d.values()) == list(range(1, len(d) + 1)), "row numbering")
        for code, item in d.items():
            require(set(item["roles"]) == set(MAJORS), "matrix coverage")
            marks = {None, "required", "recommended"}
            if d is tech and code == "CHEM 1310":
                marks.add("chem_choice")
            require(set(item["roles"].values()) <= marks, "unsupported marker")
    require(len(set(p["program_id"] for p in coop)) == len(coop), "duplicate participation")
    ids = directory(GT)
    for i, p in enumerate(coop, 1):
        title = p["name"].replace(" & ", " and ") + " (BS)"
        require(p["program_id"] == ids[title] and p["row"] == i and p["mark"] in ("Yes", None),
                "co-op program match")
    actual = describe(emory, tech, coop)
    require(actual == record["summary"], "checks differ")
    return actual


def progress_rows():
    report = read_json(RELEASE)
    for s, item in report["summary"]["schools"].items():
        yield {"school_id": s, "term": "2026-02-handbook" if s == EMORY else "2026-27-and-undated",
               "scenario_id": "sequential_degree_and_paid_study", "run_id": VERSION,
               "evidence_type": "real_partial", "coverage": item, "status": "reference_only",
               "blocker": "mixed_editions_partial_rules_no_transfer_or_work_approval",
               "artifact_path": "university/catalogs/pathways/transitions/crosswalk.json"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    p.add_argument("--cache", type=Path, default=CACHE)
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--replay", action="store_true")
    args = p.parse_args()
    if args.out:
        build(args.cache, args.out, args.fetch, args.replay)
    elif args.fetch or args.replay:
        p.error("output path required")
    print(packed(verify(args.out or RELEASE)))


if __name__ == "__main__":
    main()
