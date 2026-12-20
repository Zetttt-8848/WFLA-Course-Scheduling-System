"""Reproducible Duke undergraduate evidence. Not a degree, annual offering or enrollment audit."""
from __future__ import annotations

import argparse
from datetime import date
from collections import Counter
from functools import lru_cache
from pathlib import Path
import re
from urllib.parse import urlsplit

from ...model import BASE, digest, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import candidates
from ...verify import require
from ..fetch import CACHE, fetch, file, load
from ..records import provenance, seal
from . import plans, rules
from .locators import RECORDS, URLS
from .profiles import SCHOOL, body, listed, page

RELEASE = BASE / "pathways/duke/data"
VERSION = "duke-programs-2026-12-v1"
SEAL = "8662441914a5acee9c0c690e2cfc921e4c3402b814bff8ba4395445b4729ed91"


def owners():
    progs = {p["name"]: p["program_id"] for p in candidates(SCHOOL)}
    require(progs.keys() == RECORDS.keys(), "directory changed")
    ids = {}
    for name, links in RECORDS.items():
        for ref in links:
            ids.setdefault(ref, set()).add(progs[name])
    require(ids.keys() == URLS.keys(), "unlinked source")
    return progs, {ref: next(iter(pids)) for ref, pids in ids.items() if len(pids) == 1}


def years(p):
    return {t["year"] for t in p["terms"] if any(i["labels"] for i in t["items"])}


def stats(programs, paths):
    variants = [v for p in programs for v in p["variants"]]
    terms = [t for p in paths for t in p["terms"]]
    rows = [i for t in terms for i in t["items"]]
    return {"directory": len(candidates(SCHOOL)), "program_ids": len({p["program_id"] for p in programs}),
            "source_urls": len(URLS), "source_regions": len(variants),
            "programs_with_selected_counts": sum(any(v["course_count"] for v in p["variants"]) for p in programs),
            "cohort_or_date_regions": sum(v["cohort"] is not None for v in variants),
            "named_ids": sum(any(listed(v) for v in p["variants"]) for p in programs),
            "labels_in_profiles": len({s for v in variants for s in v["labels"]}),
            "paths": len(paths), "joint_paths": sum(bool(p.get("partner")) for p in paths),
            "full_paths": sum(p["scope"] == "full" for p in paths),
            "class_year_mismatch": sum(bool(p.get("calendar_conflict")) for p in paths),
            "sample_ids": len({p["program_id"] for p in paths}),
            "coded_ids": len({p["program_id"] for p in paths if years(p)}),
            "four_year_ids": len({p["program_id"] for p in paths if years(p) == {1, 2, 3, 4}}),
            "terms": len(terms), "terms_with_calendar_date": sum(t["calendar_year"] is not None for t in terms),
            "source_slots": len(rows), "relation": dict(Counter(i["relation"] for i in rows)),
            "coded_slots": sum(bool(i["labels"]) for i in rows),
            "sample_labels": len({s for i in rows for s in i["labels"]}),
            "modeled_programs": None, "tested_programs": None}


def build(cache, folder, refresh=False):
    if refresh:
        fetch(URLS.values(), cache, parallel=2)
    prior = {}
    if RELEASE.is_dir():
        prior = {s["url"]: s for s in read_rows(RELEASE / "sources.jsonl")}
    sources = []
    for ref, url in URLS.items():
        item = {"ref": ref, **provenance(url, load(cache, url), file(cache, url), prior.get(url))}
        require(not prior or prior.get(url) == item, "source changed, review edition")
        sources.append(item)

    @lru_cache(maxsize=None)
    def get(ref):
        return body(load(cache, URLS[ref]), ref)

    progs, ids = owners()
    data = [page(n, progs[n], get) for n in RECORDS]
    samples = list(plans.build(get, ids))
    folder.mkdir(parents=True)
    write_rows(folder / "sources.jsonl", sources)
    write_rows(folder / "programs.jsonl", data)
    write_rows(folder / "paths.jsonl", samples)
    write_json(folder / "rules.json", rules.build(get))
    write_json(folder / "coverage.json", {"schema": VERSION, "school_id": SCHOOL, "edition": "mixed_and_undated",
              "summary": stats(data, samples), "files": seal(folder)})


def programs(folder=RELEASE):
    return read_rows(folder / "programs.jsonl")


def load_paths(folder=RELEASE):
    return read_rows(folder / "paths.jsonl")


def term_options(year, season, *, program_id=None, include_joint=False, include_conflict=False,
                 include_fragment=False, folder=RELEASE):
    """Hold back cross-program, conflicting-date or study abroad fragment samples by default."""
    require(type(year) is int and year in range(1, 5) and season in plans.SEASONS, "bad term")
    if program_id is not None:
        require(program_id in owners()[0].values(), "unknown directory ID")
    for p in load_paths(folder):
        if program_id and p["program_id"] != program_id:
            continue
        if p.get("partner") and not include_joint or p.get("calendar_conflict") and not include_conflict:
            continue
        if p["scope"] == "partial" and not include_fragment:
            continue
        for t in p["terms"]:
            if (year, season) == (t["year"], t["season"]):
                yield {**{k: v for k, v in p.items() if k != "terms"}, **t}


def verify(folder=RELEASE):
    require(digest((folder / "coverage.json").read_bytes().replace(b"\r\n", b"\n")) == SEAL, "new edition")
    report = read_json(folder / "coverage.json")
    require(report["files"] == seal(folder) and report["schema"] == VERSION, "file mismatch")
    sources = read_rows(folder / "sources.jsonl")
    require(len(sources) == len({s["url"] for s in sources}) == len(URLS)
            and {s["ref"]: s["url"] for s in sources} == URLS, "sources")
    for source in sources:
        date.fromisoformat(source["accessed"])
        require(re.fullmatch("[a-f0-9]{64}", source["sha256"])
                and urlsplit(source["url"]).hostname.endswith(".duke.edu"), "source identity")
    progs, ids = owners()
    body_rows = programs(folder)
    require(len(body_rows) == len(progs) and {p["name"]: p["program_id"] for p in body_rows} == progs,
            "program alignment")
    for row in body_rows:
        require({v["ref"] for v in row["variants"]} == set(RECORDS[row["name"]]), "missing source variant")
        for v in row["variants"]:
            require(v["url"] == URLS[v["ref"]] and all(re.fullmatch(r"[A-Z/]+ \d{3}[A-Z]{0,3}(?:-\d)?", s)
                    for s in v["labels"]), "unrecognized class code")
    samples = load_paths(folder)
    require(len(samples) == len({(p["ref"], p["terms"][0]["table"]) for p in samples}), "duplicate schedule")
    for sample in samples:
        require(sample["program_id"] == ids[sample["ref"]] and sample["url"] == URLS[sample["ref"]],
                "plan owner")
        first_year = 1 if sample["scope"] == "full" else 3
        require([(t["year"], t["season"]) for t in sample["terms"]] ==
                [(y, s) for y in range(first_year, 5) for s in plans.SEASONS], "year and term order")
        calendar = [t["calendar_year"] for t in sample["terms"]]
        if any(calendar):
            require(calendar == [calendar[0] + (j + 1) // 2 for j in range(8)], "calendar sequence")
            require(sample["calendar_conflict"] == (calendar[-1] != sample["class_of"]), "date conflict")
        for t in sample["terms"]:
            for i in t["items"]:
                require(all(re.fullmatch(r"[A-Z/ ]+ \d{2,3}[A-Z]{0,3}(?:-\d)?", s) for s in i["labels"]),
                        "bad plan code")
                if "season_only" in i:
                    require(i["season_only"] == t["season"], "season restriction")
                if "before_year" in i:
                    require(t["year"] < i["before_year"], "deadline")
    subset = read_json(folder / "rules.json")
    require(subset["me"]["general"] + subset["me"]["departmental"] == subset["me"]["total_courses"],
            "ME total")
    require(all(set(r.get("refs", [r.get("ref")])) <= URLS.keys() for r in subset.values()), "rule sources")
    result = stats(body_rows, samples)
    require(result == report["summary"], "count drift")
    return result


def progress_rows():
    yield {"school_id": SCHOOL, "term": "mixed_editions", "scenario_id": "duke_program_evidence",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "partial_department_rules_and_samples_not_enrollment",
           "artifact_path": "university/catalogs/pathways/duke/data/coverage.json"}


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
