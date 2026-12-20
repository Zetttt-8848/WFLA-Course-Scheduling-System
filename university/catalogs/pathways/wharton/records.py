"""Penn Wharton concentration crosswalk, shared BS rules, and direct section matching."""
from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import date
from pathlib import Path
import re

from ...model import BASE, digest, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import candidates
from ...verify import require
from ..fetch import CACHE, fetch, file, load
from ..records import provenance, seal, unit_names
from ..wharton_sections import records as schedule
from .curriculum import core, sequence
from .rules import (COMMON, INDEX, SAMPLE, SCHOOL, codes, concentrations, detail, document,
                    mapping, scope)

VERSION = "wharton-bs-1"
RELEASE = BASE / "pathways/wharton/data"
SEAL = "ff508ae15c9e287f459f1dbec4107115d00b234513fc46a3211156adfb586765"
CROSS_TERMS = ("202630", "202710")


def directory():
    units = unit_names(SCHOOL)
    return [p for p in candidates(SCHOOL) if p["degree"] == "BS" and
            "The Wharton School" in [units[u] for u in p["unit_ids"]]]


def sources(cache, refresh, prior):
    if refresh:
        fetch([INDEX, COMMON], cache)
    targets = scope(document(load(cache, INDEX)), document(load(cache, COMMON)))
    docs = {}

    def doc(ref):
        if ref not in docs:
            docs[ref] = document(load(cache, targets[ref]))
        return docs[ref]

    if refresh:
        fetch(list(targets.values()), cache)
    extra = detail(targets, doc)
    targets.update(extra)
    if refresh:
        fetch(list(extra.values()), cache)
    records = {}
    for ref, url in targets.items():
        meta = provenance(url, load(cache, url), file(cache, url), prior.get(ref))
        require(not prior or prior[ref] == meta, "source changed, review version")
        records[ref] = meta
    return doc, records


def load_paths(folder=RELEASE):
    return {"sources": read_json(folder / "sources.json"), "core": read_json(folder / "core.json"),
            "sample": read_json(folder / "sample.json"), "concentrations": read_rows(folder / "concentrations.jsonl")}


def term_options(year, season=None):
    """Do not invent semester or course assignments for later years."""
    if type(year) is not int or year not in range(1, 5) or season not in (None, "fall", "spring"):
        raise ValueError("expected year 1..4 and optional fall or spring")
    return [{**x, "school_id": SCHOOL, "source": SAMPLE, "scope": "single_degree_common"}
            for x in read_json(RELEASE / "sample.json") if x["year"] == year and
            (season is None or x["season"] == season)]


def references(p):
    return {code for lines in p["cited_codes"].values() for _, labels in lines for code in labels}


def linked_lists(p):
    """Leave isolated common prerequisites, no published menu, and the general OID route out."""
    if p["n"] in {12, 21}:
        return
    for link in p["links"]:
        ref = p["principal"]
        if p["n"] == 17:
            track = p["rules"]["track_rules"].get(link["track"])
            if not track:
                continue
            ref = track["source"]
        yield link["program_id"], ref


def offerings(data, term):
    """Three distinct comparisons: citations, selected core options, common sample."""
    core_data = data["core"]
    funds = core_data["fundamentals"]
    common = set(funds["all_of"]) | {v for row in funds["one_of"] + funds["statistics_paths"] for v in row}
    common |= set(core_data["math"]["one_of"]) | set(core_data["leadership"]) | {core_data["econ"]["course"]}
    season = {"202630": "fall", "202710": "spring"}[term]
    for cat in ("gebs", "tia"):
        for e in core_data[cat]["menu"]:
            if e["no_longer_offered"]:
                continue
            if term == "202630" and e.get("prior_to_spring_2027"):
                common.add(e["prior_to_spring_2027"])
            else:
                common.update(e["labels"])
    for e in core_data["senior"]["options"]:
        if e["season"] == season and schedule.TERMS[term] not in e.get("not_offered", []):
            common.update(e["labels"])
    cited = set()
    for row in data["concentrations"]:
        if row["links"]:
            cited |= references(row)
    sample = {code for row in data["sample"] if row["season"] == season for code in codes(str(row))}
    return {"department_mentions": cited, "shared_options": common, "sample_mentions": sample}


def course_matches(term="202630", *, folder=RELEASE, data=None):
    """Only exact code joins with undergraduate department schedules. No inferential clock by default."""
    if term not in CROSS_TERMS:
        raise ValueError("select 202630 or 202710")
    scopes = offerings(data or load_paths(folder), term)
    records = defaultdict(list)
    for section in schedule.sections(term):
        records[section["course"]].append(section)
    return [{"course": code, "term": term, "layers": [k for k, values in scopes.items() if code in values],
             "sections": records[code]} for code in sorted(set().union(*scopes.values()))]


def comparison(data, term):
    cross = course_matches(term, data=data)
    scopes = offerings(data, term)
    result = {}
    for name in [*scopes, "union"]:
        matches = [r for r in cross if name == "union" or name in r["layers"]]
        sections = [s for r in matches for s in r["sections"]]
        result[name] = {"distinct_codes": len(matches), "with_section": sum(bool(r["sections"]) for r in matches),
                        "section_ids": len({s["section_id"] for s in sections}),
                        "confirmed_clock": sum(bool(s["start"]) for s in sections)}
    return result


def stats(data):
    pages = data["concentrations"]
    linked = [p for p in pages if p["links"]]
    programs = {a["program_id"] for p in linked for a in p["links"]}
    labels = {v for p in linked for v in references(p)}
    cited = [label for p in pages for lines in p["cited_codes"].values() for _, refs in lines for label in refs]
    base = data["core"]
    return {"directory": len(candidates(SCHOOL)), "wharton_bs_ids": len(directory()),
            "source_pages": len(data["sources"]), "concentration_entries": len(pages),
            "linked_entries": len(linked), "linked_directory_ids": len(programs),
            "named_lists_linked_ids": len({pid for p in linked for pid, _ in linked_lists(p)}),
            "multiple_track_entries": sum(len(p["links"]) > 1 for p in linked),
            "coded_reference_entries": sum(bool(references(p)) for p in pages),
            "block_label_references": len(cited), "distinct_labels_all_entries": len(set(cited)),
            "distinct_labels_linked_entries": len(labels), "common_sample_paths": 1,
            "common_labeled_terms": sum(r["season"] is not None for r in data["sample"]),
            "common_labeled_years": len({r["year"] for r in data["sample"]}),
            "common_allocate_to_concentrations": False,
            "business_analytics_rows": len(pages[3]["rules"]["menu"]),
            "real_estate_menu_rows": len(pages[17]["rules"]["menu"]),
            "capstone_season_rows": len(base["senior"]["options"]),
            "category_rows": {key: len(base[key]["menu"]) for key in ["gebs", "tia"]},
            "modeled_programs": None, "tested_programs": None}


def build(cache, folder, refresh=False):
    prior = read_json(RELEASE / "sources.json") if RELEASE.exists() else {}
    doc, evidence = sources(cache, refresh, prior)
    data = {"sources": evidence, "core": core(doc), "sample": sequence(doc),
            "concentrations": concentrations(doc, directory())}
    folder.mkdir(parents=True)
    for key in ["sources", "core", "sample"]:
        write_json(folder / (key + ".json"), data[key])
    write_rows(folder / "concentrations.jsonl", data["concentrations"])
    write_json(folder / "coverage.json",
               {"schema": VERSION, "school_id": SCHOOL, "summary": stats(data), "files": seal(folder),
                "sections_schema": schedule.VERSION, "section_links": {t: comparison(data, t) for t in CROSS_TERMS}})


def verify(folder=RELEASE):
    require(digest((folder / "coverage.json").read_bytes().replace(b"\r\n", b"\n")) == SEAL,
            "new version requires source review")
    record = read_json(folder / "coverage.json")
    require(record["files"] == seal(folder) and record["schema"] == VERSION and
            record["sections_schema"] == schedule.VERSION, "snapshot mismatch")
    schedule.verify()
    data = load_paths(folder)
    sources = data["sources"]
    require(sources["index"]["url"] == INDEX and sources["curriculum"]["url"] == COMMON and
            sources["sample"]["url"] == SAMPLE, "index source")
    for row in sources.values():
        date.fromisoformat(row["accessed"])
        require(re.fullmatch("[0-9a-f]{64}", row["sha256"]), "source identity")
    d = directory()
    mapped = []
    for n, p in enumerate(data["concentrations"], 1):
        require(p["n"] == n and p["links"] == mapping(n, p["name"], d), "crosswalk")
        require(set(p["cited_codes"]) <= set(sources) and p["entry"] in sources, "source linkage")
        require(set(codes(str(p["rules"]))) <= references(p), "course in rule has no source reference")
        mapped.extend(link["program_id"] for link in p["links"])
        for program, ref in linked_lists(p):
            require(program in mapped and p["cited_codes"][ref], "empty supporting list")
    require(len(mapped) == len(set(mapped)) and set(mapped) == {p["program_id"] for p in d}, "denominator")
    require([i["season"] for i in data["sample"]] == ["fall", "spring"] * 2 + [None, None],
            "sample season precision")
    require(set(data["core"]["citations"]) <= set(sources), "core citations")
    for term in CROSS_TERMS:
        require(comparison(data, term) == record["section_links"][term], "section counts")
    counts = stats(data)
    require(counts == record["summary"], "coverage")
    return counts


def progress_rows():
    data = read_json(RELEASE / "coverage.json")
    yield {"school_id": SCHOOL, "term": "undated + selected 2026-27 rules", "scenario_id": "wharton_bs",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": data["summary"], "blocker": "common_sequence_only_partial_rules_no_individual_demand",
           "artifact_path": "university/catalogs/pathways/wharton/data/coverage.json"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    if args.out:
        build(args.cache, args.out, args.fetch)
    elif args.fetch:
        parser.error("--out required")
    print(packed(verify(args.out or RELEASE)))
