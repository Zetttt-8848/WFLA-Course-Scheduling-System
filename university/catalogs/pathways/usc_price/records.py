"""USC Price undergraduate curriculum requirements and local menu combinations."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from pathlib import Path

from ...model import digest, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import candidates
from ...verify import require
from ..westwood.proof import seal
from . import source, options


RELEASE = Path(__file__).parent / "data"
SCHOOL = "usc.edu"
VERSION = "usc-price-v1"
SEAL = "7051641a18822b1dd515a05d2e8df98ca26bddafb6611d9f648f57f9df7284cd"


def directory():
    return {k: next(r for r in candidates(SCHOOL) if r["name"] == name) for k, name in source.TITLES.items()}


def programs(folder=RELEASE):
    for k, item in directory().items():
        yield {**item, "directory_url": item["url"], "url": source.URLS[k], "key": k}


def subject(key):
    return "policy" if key in source.TRACKS else "urban" if key == "oldurban" else key


def rules(folder=RELEASE):
    return {r["key"]: r for r in read_rows(folder / "rules.jsonl")}


def courses(folder=RELEASE):
    primary = directory()
    for k, doc in rules(folder).items():
        item = primary[subject(k)]
        for label, values in doc["groups"].items():
            for v in values:
                yield {"program_id": item["program_id"], "unit_ids": item["unit_ids"], "school_id": SCHOOL,
                       "key": k, "group": label, "url": doc["url"], "edition": doc["edition"], **v}


def support(folder=RELEASE):
    inventory = directory()
    for k, doc in rules(folder).items():
        for metric in ("evidence", "named_list"):
            yield metric, inventory[subject(k)]["program_id"], doc["url"]


def checks(folder=RELEASE):
    return read_json(folder / "checks.json")


def manifest(folder):
    meta = read_json(folder / "sources.json")
    data = rules(folder)
    require({k: v["url"] for k, v in data.items()} == source.URLS, "source set")
    require(set(meta["sources"]) == set(data), "scope")
    require(options.audit(data) == checks(folder), "menu arithmetic drift")
    rows = list(courses(folder))
    require(all(r["codes"] and r["line"] > 0 for r in rows), "empty source selector")
    require(len(rows) == len({(r["key"], r["line"]) for r in rows}), "row repeated")
    stats = {"program_ids": len(set(r["program_id"] for r in rows)), "sources": len(data),
             "policy_tracks": len(source.TRACKS), "urban_specializations": 3, "course_slots_excluding_capstones": len(rows),
             "course_labels": len({code for r in rows for code in r["codes"]}),
             "season_rows": sum(bool(r["seasons"]) for r in rows),
             "cadence_rows": dict(Counter(r["cadence"] or "unspecified" for r in rows)),
             "explicit_unit_rows": sum(r["units"] is not None for r in rows),
             "prerequisite_rows": sum(bool(r["prerequisites_of_first"]) for r in rows),
             "alternatives": sum(len(r["codes"]) > 1 for r in rows),
             "rows_per_source": dict(Counter(r["key"] for r in rows))}
    return {"version": VERSION, "school_id": SCHOOL, "reviewed": meta["reviewed"], "summary": stats,
            "directory_digest": digest(packed(directory()).encode()),
            "files": {n: seal(folder / n) for n in ("sources.json", "rules.jsonl", "checks.json")}}


def publish(raw, folder, reviewed):
    date.fromisoformat(reviewed)
    require(not folder.exists(), "new folder required")
    docs = source.extract(raw)
    folder.mkdir(parents=True, exist_ok=False)
    write_rows(folder / "rules.jsonl", docs)
    write_json(folder / "checks.json", options.audit({d["key"]: d for d in docs}))
    write_json(folder / "sources.json", {"reviewed": reviewed, "access": "official_public_index",
        "sources": {d["key"]: {name: d[name] for name in ("url", "section", "edition", "reviewed_lines",
                                                          "projection_sha256", "raw_sha256")} for d in docs}})
    write_json(folder / "coverage.json", manifest(folder))
    return seal(folder / "coverage.json")


def verify(folder=RELEASE):
    path = folder / "coverage.json"
    require(seal(path) == SEAL, "release checksum")
    report = read_json(path)
    require(report == manifest(folder), "extraction drift")
    return report["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": "mixed_urban_cohorts_and_undated_usc_price",
           "scenario_id": "usc_price_tracks", "run_id": VERSION, "evidence_type": "real_partial",
           "status": "reference_only", "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "advising_and_credit_ambiguities_no_enrollment_or_sample_sequence",
           "artifact_path": "university/catalogs/pathways/usc_price/data/coverage.json"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--raw", type=Path)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--reviewed")
    args = cli.parse_args()
    if args.raw or args.out or args.reviewed:
        require(all((args.raw, args.out, args.reviewed)), "need --raw --out --reviewed")
        print(publish(args.raw, args.out, args.reviewed))
    else:
        print(packed(verify()))
