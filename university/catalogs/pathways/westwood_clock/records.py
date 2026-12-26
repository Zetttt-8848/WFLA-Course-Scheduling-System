"""Observed times on UCLA math and computing pages and illustrative within-quarter combinations."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from pathlib import Path
import re

from ...model import digest, packed, read_json, read_rows, write_json, write_rows
from ...verify import require
from ..westwood.proof import seal
from ..westwood_load import examples, records as load
from . import source, trial
from .source import SCHOOL, REVIEW, TERM, VERSION

RELEASE = Path(__file__).parent / "data"
SEAL = "7fd86dd34a41a62a59a53b353367789210541043bd7a840c7fd2aa0042ceb29d"


def pages(folder=RELEASE):
    return read_rows(folder / "tables.jsonl")


def rows(folder=RELEASE):
    """All original positions, including variable, cancelled and repeated clocks."""
    for page in pages(folder):
        for r in page["rows"]:
            yield {**r, "school_id": SCHOOL, "source": page["source"], "retrieved": page["retrieved"],
                   "term": source.TERMS[r["term_code"]], "source_key": page["key"],
                   "locator": [page["key"], r["heading"], r["table"], r["row"]],
                   "component": None, "section_max": None, "seat_available": None, "room": None,
                   "first": None, "last": None, "eligibility_verified": None,
                   "status": "department_tentative",
                   "prefix": "program_in_computing_alias" if page["key"] == "pic" else "uppercased"}


def meetings(folder=RELEASE):
    """One published row with a clock. Use section_options for deduplicated intervals."""
    yield from (r for r in rows(folder) if r["state"] == "timed")


def section_options(folder=RELEASE):
    """Each new math/PIC section only. Legacy CS meetings are not counted in this source."""
    yield from trial.options(meetings(folder))


def scenarios(folder=RELEASE):
    """One analytical case per unique observed term and sorted comparable subset of same-column courses."""
    options = trial.index(meetings(folder))
    profiles = load.courses()
    found = defaultdict(list)
    for q in load.groups():
        term = next((v for v in source.TERMS.values() if v.endswith("-" + q["season"])), None)
        if not term:
            continue
        codes = tuple(sorted(c for c in q["eligible_codes"] if (term, c) in options))
        if len(codes) < 2:
            continue
        ref = {k: q[k] for k in ("template_id", "program_id", "year", "season", "season_origin", "locator", "url",
                                 "template_period", "other_positions", "source_load_check")}
        ref["positions"] = [q["positions"][q["eligible_codes"].index(c)] for c in codes]
        ref["additional_comparable"] = [c for c in q["eligible_codes"] if c not in codes]
        found[term, codes].append(ref)
    for (term, codes), refs in sorted(found.items()):
        layers = [options[term, c] for c in codes]
        yield {"term": term, "codes": list(codes), "columns": refs,
               "catalog_weekly": examples.workload([profiles[c] for c in codes]),
               "id": "ucla-clock-" + digest(packed([term, list(codes)]).encode())[:12], "layers": layers,
               "status": "partial_component_comparison", "complete_schedule": None, "verified_link": None}


def solve(folder=RELEASE, edges=trial.BOUNDARIES):
    """Enumerate just these times. No exclusions inferred for omitted activities, courses, capacities or dates."""
    for case in scenarios(folder):
        layers = case.pop("layers")
        yield {**case, "edges": list(edges), "minutes_by_weekday": trial.DAYS, **trial.solve(layers, edges)}


def _metrics(observations):
    timed = [r for r in observations if r["state"] == "timed"]
    options = list(trial.options(timed))
    distinct = sum(len(s["clocks"]) for s in options)
    return {"source_rows": len(observations), "statuses": dict(Counter(r["state"] for r in observations)),
            "distinct_codes": len({r["course"] for r in observations}),
            "timed_codes": len({r["course"] for r in timed}),
            "timed_section_keys": len(options), "distinct_clocks_per_section_sum": distinct,
            "same_clock_repetitions": len(timed)-distinct,
            "sections_with_multiple_clocks": sum(len(s["clocks"]) > 1 for s in options)}


def manifest(folder=RELEASE):
    docs = pages(folder)
    require([r["key"] for r in docs] == list(source.TABLES) and
            all(r["source"] == source.TABLES[r["key"]] and re.fullmatch("[0-9a-f]{64}", r["source_sha256"])
                for r in docs), "department source mismatch")
    observations = list(rows(folder))
    require(len({tuple(r["locator"]) for r in observations}) == len(observations), "duplicate table row")
    for p in docs:
        require(len({(r["heading"], r["table"]) for r in p["rows"]}) == p["tables"], "missing table")
        for r in p["rows"]:
            require(p["headings"][r["heading"]-1] == r["label"], "moved heading")
            require(r["label"].replace("Math ", "MATH ").replace("PIC ", "COMPTNG ") == r["course"],
                    "code drift")
            require((r["state"] == "timed") == bool(r["days"] and r["start"] and r["end"]), "invalid state")
    for opt in section_options(folder):
        require(trial.evaluate([opt]) is not None, "overlap within section")
    data = list(solve(folder))
    require(read_rows(folder / "comparisons.jsonl") == data, "scenario comparison changed")
    case_refs = [col for c in data for col in c["columns"]]
    metrics = {"all": _metrics(observations),
               "by_term": {t: _metrics([r for r in observations if r["term"] == t]) for t in source.TERMS.values()},
               "by_source": {key: _metrics([r for r in observations if r["source_key"] == key]) for key in source.TABLES},
               "template_columns": len(case_refs), "templates": len({r["template_id"] for r in case_refs}),
               "program_ids": len({r["program_id"] for r in case_refs}), "distinct_cases": len(data),
               "codes_in_cases": sorted({k for c in data for k in c["codes"]}),
               "combinations": sum(c["choices"] for c in data), "with_overlap": sum(c["overlap"] for c in data),
               "without_observed_overlap": sum(c["nonoverlap"] for c in data),
               "cases_without_nonoverlap": sum(c["nonoverlap"] == 0 for c in data),
               "frontier_combinations": sum(len(c["frontier"]) for c in data)}
    return {"version": VERSION, "reviewed": REVIEW, "school_id": SCHOOL, "term": TERM,
            "status": "department_clocks_and_partial_template_comparison", "pic": source.PIC_ALIASES,
            "term_keys": source.TERMS, "grouping": "term_course_section_then_distinct_clock",
            "days": trial.DAYS, "minimize": trial.COSTS, "edges_minutes_from_midnight": trial.BOUNDARIES,
            "inputs": {"westwood_load": load.SEAL, "cs31_candidates": digest(packed(list(trial.cs_options())).encode())},
            "scenario_inputs": digest(packed(list(scenarios(folder))).encode()),
            "files": {k: seal(folder / k) for k in ("tables.jsonl", "comparisons.jsonl")}, "summary": metrics}


def publish(folder):
    require(not (folder / "comparisons.jsonl").exists() and not (folder / "coverage.json").exists(),
            "use a fresh output directory")
    write_rows(folder / "comparisons.jsonl", list(solve(folder)))
    write_json(folder / "coverage.json", manifest(folder))
    return seal(folder / "coverage.json")


def verify(folder=RELEASE):
    path = folder / "coverage.json"
    require(seal(path) == SEAL, "manifest checksum")
    data = read_json(path)
    require(data == manifest(folder), "department clock release changed")
    return data["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": TERM, "scenario_id": "westwood_tentative_clocks",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "unknown_discussions_and_other_components_no_complete_registration_or_room_link",
           "artifact_path": "university/catalogs/pathways/westwood_clock/data/coverage.json"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--from-directory", type=Path, default=RELEASE)
    group = cli.add_mutually_exclusive_group()
    group.add_argument("--publish", action="store_true")
    group.add_argument("--cases", action="store_true")
    args = cli.parse_args()
    if args.publish:
        print(publish(args.from_directory))
    elif args.cases:
        for case in solve(args.from_directory):
            print(packed(case))
    else:
        print(packed(verify(args.from_directory)))
