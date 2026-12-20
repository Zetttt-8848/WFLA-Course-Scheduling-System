"""Emory undergraduate catalog audit, retaining degree variants and provenance."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from pathlib import Path
import re

from ...model import BASE, digest, packed, read_json, read_rows, write_json, write_rows
from ...plans.parse import text
from ...verify import require
from ..fetch import CACHE, fetch, file, load
from ..records import provenance, seal
from .catalog import (DEGREE, INDEX, LABEL, LOAD, POLICY_DEPT, ROOT, SCHOOL, body, departments, directory,
                      inventory, link, paragraphs, profile, references)
from .rules import institution

RELEASE = BASE / "pathways/emory/data"
VERSION = "ecas-catalog-2026-27-v1"
SEAL = "eb33de720acca700c88a3752ed3b2790fb178b647002f38f6c70f5aab1c1b0b3"
ORIGINS = [ROOT, INDEX, DEGREE, LOAD, POLICY_DEPT]


def listed(page):
    # Two individually labeled courses in the major requirements. A trailing bare number is insufficient.
    return len(references(page)) >= 2


def stats(depts, pages, excluded):
    linked = {p["program_id"] for p in pages if p["program_id"]}
    hits = [p for p in pages if p["program_id"]]
    labels = {k for p in pages for k in references(p)}
    structured = [p for p in pages if p["structured"]]
    return {
        "directory": len(directory()), "department_entries": len(depts),
        "departments_with_major_links": sum(bool(d["links"]) for d in depts),
        "internal_links": sum(len(d["links"]) for d in depts) + sum(excluded.values()),
        "excluded": excluded, "degree_links": sum(len(d["links"]) for d in depts),
        "distinct_urls": len(pages), "linked_pages": len(hits), "linked_directory_ids": len(linked),
        "name_match": dict(Counter(p["method"] for p in pages)), "degrees": dict(Counter(
            p["fields"]["degree"] for p in pages)),
        "multiple_pages_per_id": sum(n > 1 for n in Counter(p["program_id"] for p in hits).values()),
        "hours_fields": sum("hours" in p["fields"] for p in pages),
        "course_count_fields": sum("courses" in p["fields"] for p in pages),
        "pages_with_explicit_labels": sum(bool(references(p)) for p in pages),
        "named_list_pages": sum(listed(p) for p in pages),
        "named_list_ids": len({p["program_id"] for p in hits if listed(p)}),
        "distinct_source_labels": len(labels), "continuation_numbers": sum(
            len(r[4]) for p in pages for r in p["blocks"]),
        "extra_table_cells": sum(len(p["table_labels"]) for p in pages),
        "structured_pages": len(structured),
        "structured_ids": len({p["program_id"] for p in structured}),
        "biology_amounts_for_review": sum(bool(p["structured"].get("different_published_quantities"))
                                          for p in structured),
        "modeled_programs": None, "tested_programs": None}


def build(cache, folder, refresh=False):
    def get(url):
        return load(cache, url)

    if refresh:
        fetch(ORIGINS, cache)
    require("Catalog 2026-2027" in text(body(get(ROOT))), "catalog edition")
    require(b"Public Policy and Analysis" in get(POLICY_DEPT), "public policy alias")
    depts = departments(body(get(INDEX)))
    if refresh:
        fetch([d["url"] for d in depts], cache)
    targets, excluded = inventory(depts, get)
    if refresh:
        fetch([s["url"] for s in targets], cache)
    prior = {}
    if RELEASE.is_dir():
        prior = {r["url"]: r for r in read_rows(RELEASE / "sources.jsonl")}
    sources = []
    for u in ORIGINS + [d["url"] for d in depts] + [s["url"] for s in targets]:
        item = provenance(u, get(u), file(cache, u), prior.get(u))
        require(not prior or prior.get(u) == item, "source changed, review version")
        sources.append(item)
    names = directory()
    pages = [profile(get(s["url"]), s, names) for s in targets]
    rules = institution(paragraphs(body(get(DEGREE))), paragraphs(body(get(LOAD))))
    folder.mkdir(parents=True)
    write_rows(folder / "departments.jsonl", depts)
    write_rows(folder / "pages.jsonl", pages)
    write_rows(folder / "sources.jsonl", sources)
    write_json(folder / "rules.json", {"degree_source": DEGREE, "load_source": LOAD, **rules})
    write_json(folder / "coverage.json", {"schema": VERSION, "school_id": SCHOOL, "edition": "2026-2027",
                                          "summary": stats(depts, pages, excluded), "files": seal(folder)})


def load_paths(folder=RELEASE):
    return read_rows(folder / "pages.jsonl")


def program_pages(program_id, *, folder=RELEASE):
    if not program_id or program_id not in {p["program_id"] for p in directory().values()}:
        raise ValueError("unknown program ID")
    return [p for p in load_paths(folder) if p["program_id"] == program_id]


def verify(folder=RELEASE):
    require(digest((folder / "coverage.json").read_bytes().replace(b"\r\n", b"\n")) == SEAL, "new edition")
    report = read_json(folder / "coverage.json")
    require(report["files"] == seal(folder) and report["schema"] == VERSION, "file mismatch")
    sources = read_rows(folder / "sources.jsonl")
    depts = read_rows(folder / "departments.jsonl")
    pages = load_paths(folder)
    urls = {r["url"] for r in sources}
    require(len(sources) == len(urls) == len(ORIGINS) + len(depts) + len(pages), "source count")
    require(urls == {*ORIGINS, *(d["url"] for d in depts), *(p["url"] for p in pages)}, "coverage")
    for r in sources:
        date.fromisoformat(r["accessed"])
        require(re.fullmatch("[a-f0-9]{64}", r["sha256"]), "source fingerprint")
    require([d["index"] for d in depts] == list(range(1, len(depts) + 1)), "department index")
    require({(d["index"], name, u) for d in depts for n, name, u in d["links"]} ==
            {(k, p["label"], p["url"]) for p in pages for k in p["departments"]}, "directory back links")
    selected = directory()
    for page in pages:
        require(all(page[k] == v for k, v in link(page, selected).items()), "unverified program link")
        label = LABEL.fullmatch(page["label"])[2]
        degree = page["fields"]["degree"]
        require(degree == {"Co-Major": "BA", "Second Major": "BBA"}.get(label, label), "degree drift")
        for field in ("hours", "courses"):
            lo, hi = page["fields"][field]
            require(lo > 0 and (hi is None or lo <= hi), "invalid interval")
        for n, refs, flags, amounts, continuation in page["blocks"]:
            require(1 <= n <= page["paragraphs"], "missing source block")
            require(all(key in refs for key, _ in continuation), "unanchored number")
        data = page["structured"]
        if data and "optional_areas" in data:
            require(all(sum(r["choose"] for r in a["groups"]) == 4 for a in data["optional_areas"]),
                    "economics group size")
        if data and "different_published_quantities" in data:
            require(data["body_minimum_hours"] != page["fields"]["hours"][0], "minimum vs header")
    result = stats(depts, pages, report["summary"]["excluded"])
    require(result == report["summary"], "count mismatch")
    return result


def progress_rows():
    data = read_json(RELEASE / "coverage.json")
    yield {"school_id": SCHOOL, "term": "2026-27", "scenario_id": "ecas_degree_requirements",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": data["summary"], "blocker": "partial_program_rules_not_enrollment_or_scheduling",
           "artifact_path": "university/catalogs/pathways/emory/data/coverage.json"}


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
