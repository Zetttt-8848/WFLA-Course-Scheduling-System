"""Virginia Chemical Engineering public curricula, distinct reference versions and audit."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from pathlib import Path

from ...model import digest, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import candidates
from ...verify import require
from ..westwood.proof import seal
from . import screen, source

SCHOOL = "virginia.edu"
VERSION = "uva-chemical-v1"
RELEASE = Path(__file__).parent / "data"
SEAL = "0b68b10204690be64fe5824188f61fe2ac40de2699e4a0be97b92512547dd3d7"
METRICS = ("evidence", "named_list", "sample", "sample_with_year_code", "sample_with_four_year_codes")


def directory():
    rows = [p for p in candidates(SCHOOL) if p["name"] == "Chemical Engineering"]
    require(len(rows) == 1 and "virginia.edu/u/338826eef41285493391" in rows[0]["unit_ids"], "directory link")
    return rows[0]


def sources(folder=RELEASE):
    return read_json(folder / "sources.json")["items"]


def rules(folder=RELEASE):
    return read_json(folder / "conditions.json")


def programs(folder=RELEASE):
    entry = directory()
    yield {**entry, "key": "chem", "directory_url": entry["url"], "url": source.URLS["chem"],
           "accepting_new_students": None}


def load_paths(folder=RELEASE):
    docs = {s["key"]: s for s in sources(folder)}
    p = directory()
    for chart in read_rows(folder / "plans.jsonl"):
        src = docs[chart["source"]]
        yield {"id": "uva-chem-"+chart["route"], "program_id": p["program_id"], "name": p["name"],
               "unit_ids": p["unit_ids"], "school_id": SCHOOL, "url": src["url"],
               "document_date": src["document_date"], "status": "reference_only",
               "guidance_only": chart["source"] == "premed", **chart}


def support(folder=RELEASE):
    ref = next(p for p in load_paths(folder) if p["route"] == "general")
    years = {t["year"] for t in ref["terms"] if any(s["codes"] for s in t["items"])}
    require(years == {1, 2, 3, 4}, "four-year labels")
    for m in METRICS:
        yield m, ref["program_id"], source.URLS["chem"] if m == "evidence" else ref["url"]


def _report(p, conditions):
    terms = p["terms"]
    cells = [s for t in terms for s in t["items"]]
    if p["basis"] == "ordinal_only":
        require([t["ordinal"] for t in terms] == list(range(1, 7)), "accelerated order")
        require(all(t["year"] is None and t["season"] is None for t in terms), "unverified semester assignment")
        prior = p["prior_block"]
        require(prior["ordinal"] is None and prior["printed_units"] == 29, "earlier credit")
        for t in [prior]+terms:
            require(sum(s["units"][0] for s in t["items"]) == t["printed_units"], "credit sum")
        require(29+sum(t["printed_units"] for t in terms) == p["minimum_total"] == 128, "degree sum")
    else:
        require([(t["year"], t["season"]) for t in terms] ==
                [(y, s) for y in range(1, 5) for s in ("fall", "spring")], "season order")
        require(all(t["printed_units"] is None for t in terms), "invented totals")
    options = list(screen.variants(p))
    aggregate = Counter()
    for v in options:
        for note in screen.screen(v, conditions)["review"]:
            aggregate[note["issue"]] += 1
    sample = options[0]
    diagnostics = [screen.screen(sample, conditions, edition=version, co_mode=mode)
                   for version in sorted(conditions["course_rules"]) for mode in ("prior_or_same", "same_only")]
    return {"id": p["id"], "source": p["source"], "basis": p["basis"], "prior_units": 29 if p["prior_block"] else None,
            "guidance_only": p["guidance_only"], "positions": len(terms), "slots": len(cells),
            "with_exact_codes": sum(bool(s["codes"]) for s in cells),
            "explicit_slot_units": sum(s["units"] is not None for s in cells),
            "variants": len(options), "review_in_all_variants": dict(aggregate),
            "first_variant_diagnostics": diagnostics}


def manifest(folder):
    docs = read_json(folder / "sources.json")
    require({x["key"]: x["url"] for x in docs["items"]} == source.URLS, "sources")
    policy = rules(folder)
    plans = list(load_paths(folder))
    require(len(plans) == 4 and {p["program_id"] for p in plans} == {directory()["program_id"]}, "crosswalk")
    routes = list(screen.chemistry_routes(policy))
    require(len(routes) == 6 and all(sum(q["credits"].values()) == 17 for q in routes), "chemistry amounts")
    details = [_report(p, policy) for p in plans]
    summary = {k: sum(s[k] for s in details) for k in ("positions", "slots", "with_exact_codes",
                                                        "explicit_slot_units", "variants")}
    summary.update({"linked_programs": 1, "templates_including_guidance": len(details),
                    "pre_med_guidance": sum(p["guidance_only"] for p in plans),
                    "sources": len(docs["items"]), "prerequisite_editions": len(policy["course_rules"]),
                    "changed_rule_rows": len(policy["differences"]), "named_chemistry_routes": len(routes),
                    "by_metric": dict(Counter(k for k, _, _ in support(folder)))})
    return {"version": VERSION, "reviewed": docs["reviewed"], "school_id": SCHOOL, "summary": summary,
            "plans": details, "directory_sha256": digest(packed(directory()).encode()),
            "files": {n: seal(folder / n) for n in ("sources.json", "conditions.json", "plans.jsonl")}}


def publish(raw, folder, reviewed):
    date.fromisoformat(reviewed)
    require(not folder.exists(), "fresh folder required")
    plans, policy, pages = source.extract(raw)
    docs = list(source.sources(pages, reviewed))
    folder.mkdir(parents=True, exist_ok=False)
    write_json(folder / "sources.json", {"reviewed": reviewed, "items": docs})
    write_rows(folder / "plans.jsonl", plans)
    write_json(folder / "conditions.json", policy)
    write_json(folder / "coverage.json", manifest(folder))
    return seal(folder / "coverage.json")


def verify(folder=RELEASE):
    path = folder / "coverage.json"
    require(seal(path) == SEAL, "release checksum")
    report = read_json(path)
    require(report == manifest(folder), "directory, curriculum or source change")
    return report["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": "undated_and_2023_11", "scenario_id": "uva_chemical",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "mixed_versions_cohort_assignment_actual_offerings_and_permissions_unknown",
           "artifact_path": "university/catalogs/pathways/uva_chemical/data/coverage.json"}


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
