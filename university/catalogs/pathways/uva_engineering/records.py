"""University of Virginia engineering evidence. Degree templates and guidance only."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from pathlib import Path

from ...model import digest, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import candidates
from ...verify import require
from ..westwood.proof import seal
from . import branches, source

SCHOOL = "virginia.edu"
VERSION = "uva-engineering-v1"
RELEASE = Path(__file__).parent / "data"
SEAL = "18348a9c131f5cf52abf8dccd58e44d0bc9695c5b0ccb237ea4e44eb9532bb6e"
METRICS = ("evidence", "named_list", "sample", "sample_with_year_code", "sample_with_four_year_codes")


def directory():
    programs = {p["name"]: p for p in candidates(SCHOOL) if "virginia.edu/u/338826eef41285493391" in p["unit_ids"]}
    require(set(programs) == set(source.NAMES.values()) | {"Chemical Engineering"}, "engineering directory")
    return {k: programs[name] for k, name in source.NAMES.items()}


def sources(folder=RELEASE):
    return read_json(folder / "sources.json")["items"]


def rules(folder=RELEASE):
    return read_json(folder / "conditions.json")


def programs(folder=RELEASE):
    docs = {d["key"]: d for d in sources(folder)}
    for key, program in directory().items():
        yield {**program, **docs[key], "directory_url": program["url"],
               "accepting_new_students": False if key == "es" else None,
               "requirements_key": "mae" if key in {"ae", "me"} else key}


def load_paths(folder=RELEASE):
    """A physical column is not necessarily one semester. Use the basis and unit_scope fields."""
    docs = {s["key"]: s for s in sources(folder)}
    programs_by_key = directory()
    for p in read_rows(folder / "plans.jsonl"):
        ref = programs_by_key[p["key"]]
        meta = docs[p["source"]]
        yield {"id": "uva-eng-"+p["key"]+"-"+p["route"], "school_id": SCHOOL,
               "program_id": ref["program_id"], "unit_ids": ref["unit_ids"], "name": ref["name"],
               "url": meta["url"], "cohort": meta["cohort"], "document_date": meta["document_date"],
               "status": "reference_only", **p}


def support(folder=RELEASE):
    """No general first-year or thesis recommendations promoted to major-specific samples."""
    charts = {}
    for p in load_paths(folder):
        charts.setdefault(p["key"], p)
    for p in programs(folder):
        pid = p["program_id"]
        yield "evidence", pid, p["url"]
        if p["key"] != "es":
            yield "named_list", pid, charts.get(p["key"], p)["url"]
        if p["key"] not in charts:
            continue
        chart = charts[p["key"]]
        yield "sample", pid, chart["url"]
        years = {t["year"] for t in chart["terms"] if t["year"] and any(s["codes"] for s in t["items"])}
        if years:
            yield "sample_with_year_code", pid, chart["url"]
        if years == {1, 2, 3, 4}:
            yield "sample_with_four_year_codes", pid, chart["url"]


def _stats(p, requirements):
    terms = p["terms"]
    cells = [s for t in terms for s in t["items"]]
    require(all(t["year"] in (None, 1, 2, 3, 4) for t in terms), "year")
    require(all(t["season"] in (None, "fall", "spring") for t in terms), "season")
    if p["basis"] == "ordinal_only":
        require(all(t["season"] is None and t["year"] is None for t in terms), "inferred ordinal calendar")
    if p["basis"] == "ordinal_season":
        require(all(t["season"] and t["year"] is None for t in terms), "MSE year inference")
    if p["basis"] == "year_and_column":
        require(all(t["season"] is None and t["ordinal"] is None for t in terms), "unverified chart headers")
    totals = [t["printed_units"] for t in terms]
    if p["unit_scope"] == "slot_and_term":
        for t in terms:
            require(t["printed_units"] == sum(s["units"][0] for s in t["items"]), "term credits")
    elif p["unit_scope"] == "printed_term_only":
        require(all(s["units"] is None for s in cells), "inferred credits")
    else:
        require(all(u is None for u in totals) and all(s["units"] for s in cells), "missing BME credit")
    stats = {"id": p["id"], "program_id": p["program_id"], "basis": p["basis"],
             "cohort": p["cohort"], "unit_scope": p["unit_scope"], "columns": len(terms),
             "slots": len(cells), "with_exact_codes": sum(bool(s["codes"]) for s in cells),
             "explicit_slot_units": sum(s["units"] is not None for s in cells),
             "printed_units": totals, "family_placeholders": sum(bool(s["labels"]) for s in cells)}
    if p["key"] == "bme":
        results = list(branches.split_core_options(p, requirements))
        require(len(results) == 24, "BME balancing scenario")
        stats["modeled_balanced_splits"] = len(results)
        stats["derived_slot_sum"] = sum(s["units"][0] for s in cells)
    elif p["key"] == "mse":
        diagnostics = branches.mse_screen(terms, requirements)
        stats["rotation_matches"] = len(diagnostics)
        stats["rotation_unresolved"] = [x for x in diagnostics if x["unresolved"]]
        stats["rotation_conflicts"] = [x for x in diagnostics if x["failures"]]
        if p["route"] == "transfer":
            stats["conditional_variants"] = len(list(branches.mse_transfer_options(p)))
    else:
        stats["named_choice_branches"] = len(list(branches.course_options(p)))
    return stats


def manifest(folder):
    docs = read_json(folder / "sources.json")
    require({d["key"]: d["url"] for d in docs["items"]} == source.URLS, "sources")
    entries = list(programs(folder))
    require(len({e["program_id"] for e in entries}) == len(entries) == 10, "mapping")
    requirements = rules(folder)
    stats = [_stats(p, requirements) for p in load_paths(folder)]
    require(len({s["id"] for s in stats}) == len(stats) == 8, "chart scope")
    hits = Counter(k for k, _, _ in support(folder))
    totals = {k: sum(s[k] for s in stats) for k in
              ("columns", "slots", "with_exact_codes", "explicit_slot_units", "family_placeholders")}
    totals.update({"linked_programs": len(entries), "templates": len(stats),
                   "sources": len(docs["items"]), "closed_to_new_students": 1,
                   "by_metric": {m: hits[m] for m in METRICS},
                   "by_basis": dict(Counter(s["basis"] for s in stats)),
                   "by_unit_scope": dict(Counter(s["unit_scope"] for s in stats)),
                   "bscs_apma_combinations": len(list(branches.bscs_math(requirements))),
                   "ee_prerequisite_rows": len(requirements["ee"]["prerequisites"]),
                   "mse_rotation_rows": len(requirements["mse"]["prior_guide"]["rotation"])})
    return {"version": VERSION, "reviewed": docs["reviewed"], "school_id": SCHOOL, "summary": totals,
            "plans": stats, "directory_sha256": digest(packed(directory()).encode()),
            "files": {n: seal(folder / n) for n in ("sources.json", "conditions.json", "plans.jsonl")}}


def publish(raw, folder, reviewed):
    date.fromisoformat(reviewed)
    require(not folder.exists(), "fresh folder required")
    plans, requirements, pages = source.extract(raw)
    docs = list(source.sources(pages, reviewed))
    folder.mkdir(parents=True, exist_ok=False)
    write_json(folder / "sources.json", {"reviewed": reviewed, "items": docs})
    write_rows(folder / "plans.jsonl", plans)
    write_json(folder / "conditions.json", requirements)
    write_json(folder / "coverage.json", manifest(folder))
    return seal(folder / "coverage.json")


def verify(folder=RELEASE):
    path = folder / "coverage.json"
    require(seal(path) == SEAL, "release checksum")
    report = read_json(path)
    require(report == manifest(folder), "directory, curriculum or source change")
    return report["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": "mixed_2023_undated_2029_2030", "scenario_id": "uva_engineering",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "mixed_cohorts_ordinal_semesters_missing_components_and_code_conflicts",
           "artifact_path": "university/catalogs/pathways/uva_engineering/data/coverage.json"}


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
