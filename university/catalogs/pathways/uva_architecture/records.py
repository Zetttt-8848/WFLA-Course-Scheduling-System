"""UVA architecture undergraduate advising evidence, explicitly separate from sample curricula."""
from __future__ import annotations

import argparse
import math
from datetime import date
from pathlib import Path

from ...model import digest, packed, read_json, write_json
from ...plans.collect import candidates
from ...verify import require
from ..westwood.proof import seal
from . import source

SCHOOL = "virginia.edu"
VERSION = "uva-architecture-v1"
RELEASE = Path(__file__).parent / "data"
SEAL = "fb916b5cdfc8f6f1787a1699dc8059c6a8487370bc8a08d12d4b517776a557e6"


def directory():
    lookup = {p["name"]: p for p in candidates(SCHOOL) if "virginia.edu/u/ca71ff115a0525f3ffdd" in p["unit_ids"]}
    require(lookup.keys() == set(source.NAMES.values()), "architecture unit links")
    return {k: lookup[n] for k, n in source.NAMES.items()}


def sources(folder=RELEASE):
    return read_json(folder / "sources.json")["items"]


def rules(folder=RELEASE):
    return read_json(folder / "conditions.json")


def programs(folder=RELEASE):
    requirements = rules(folder)
    for key, ref in directory().items():
        yield {**ref, "key": key, "directory_url": ref["url"], "url": source.URLS[key],
               "conditions": requirements[key], "accepting_new_students": None}


def support(folder=RELEASE):
    for p in programs(folder):
        yield "evidence", p["program_id"], p["url"]


def thesis_windows(folder=RELEASE):
    d = rules(folder)["hist"]["thesis"]
    for season in d["seasons"]:
        yield {"program_id": directory()["hist"]["program_id"], "year": d["year"], "season": season,
               "units": d["units"], "course": d["course"], "url": source.URLS[d["source"]],
               "status": "2021_guide_only"}


def planning_thresholds(cumulative, major, folder=RELEASE):
    """Screen only stated GPA floors, not admissions or an individual application."""
    d = rules(folder)["uep"]["distinguished_major"]
    for x in (cumulative, major):
        require(x is None or (type(x) in {int, float} and math.isfinite(x) and x >= 0), "GPA value")
    missing = cumulative is None or major is None
    low = ((cumulative is not None and cumulative < d["min_cumulative_gpa"]) or
           (major is not None and major < d["min_major_gpa"]))
    return "below" if low else "unknown" if missing else "meets_floors_only"


def manifest(folder):
    docs = read_json(folder / "sources.json")
    require({d["key"]: d["url"] for d in docs["items"]} == source.URLS, "sources")
    rows = list(programs(folder))
    require(len({p["program_id"] for p in rows}) == 3, "crosswalk")
    require(all(p["conditions"]["years"] == 4 for p in rows), "duration")
    require(len(list(thesis_windows(folder))) == 2, "thesis choices")
    return {"version": VERSION, "school_id": SCHOOL, "reviewed": docs["reviewed"],
            "summary": {"linked_programs": len(rows), "catalogue_requirement_pages_read": 0,
                        "sources": len(docs["items"]), "named_lists": 0, "sample_plans": 0,
                        "degree_minima": {r["key"]: r["conditions"]["minimum_credits"] for r in rows}},
            "directory_sha256": digest(packed(directory()).encode()),
            "files": {n: seal(folder / n) for n in ("sources.json", "conditions.json")}}


def publish(raw, folder, reviewed):
    date.fromisoformat(reviewed)
    require(not folder.exists(), "fresh folder required")
    pages = source.read_index(raw)
    docs = list(source.sources(pages, reviewed))
    conditions = source.requirements(pages)
    folder.mkdir(parents=True, exist_ok=False)
    write_json(folder / "sources.json", {"reviewed": reviewed, "items": docs})
    write_json(folder / "conditions.json", conditions)
    write_json(folder / "coverage.json", manifest(folder))
    return seal(folder / "coverage.json")


def verify(folder=RELEASE):
    path = folder / "coverage.json"
    require(seal(path) == SEAL, "release checksum")
    report = read_json(path)
    require(report == manifest(folder), "directory or guidance changed")
    return report["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": "undated_and_historical", "scenario_id": "uva_architecture",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "degree_pages_without_full_undergraduate_record_requirements",
           "artifact_path": "university/catalogs/pathways/uva_architecture/data/coverage.json"}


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
