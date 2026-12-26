"""Read, verify or re-extract public undergraduate advising evidence for Virginia."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from functools import lru_cache
from pathlib import Path
import re
from urllib.parse import urlsplit

from ...model import BASE, digest, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import candidates
from ...verify import require
from ..fetch import CACHE, fetch, file, load
from ..records import provenance, seal
from . import charts, plans, profiles, rules
from .locators import RECORDS, URLS
from .profiles import SCHOOL, listed

RELEASE = BASE / "pathways/virginia/data"
VERSION = "uva-program-evidence-2026-12-v1"
SEAL = "381c0483cdfe98ca8590a9eaeda43a1738c322d1034642661469d527fa8f66bd"


def owners():
    directory = {p["name"]: p for p in candidates(SCHOOL)}
    require(RECORDS.keys() <= directory.keys(), "directory changed")
    linked = {r: [directory[n] for n in RECORDS if r in RECORDS[n]] for r in URLS}
    require(all(linked.values()) and {r for r in linked if len(linked[r]) > 1} == profiles.SHARED, "shared pages")
    return directory, {r: ps[0] for r, ps in linked.items() if len(ps) == 1}


def years(p):
    return {t["year"] for t in p["terms"] if t["year"] and any(i["labels"] for i in t["items"])}


def stats(progs, paths, groups):
    terms = [t for p in paths for t in p["terms"]]
    items = [i for t in terms for i in t["items"]]
    return {"directory": len(candidates(SCHOOL)), "program_ids": len({p["program_id"] for p in progs}),
            "source_urls": len(URLS), "pdf_charts": len(charts.PDFS),
            "credit_ids": sum(any(v["credit_count"] for v in p["variants"]) for p in progs),
            "named_ids": sum(any(listed(v) for v in p["variants"]) for p in progs),
            "labels_in_profiles": len({s for p in progs for v in p["variants"] for s in v["labels"]}),
            "paths": len(paths), "bases": dict(Counter(p["basis"] for p in paths)),
            "full_paths": sum(p["scope"] == "full" for p in paths),
            "sample_ids": len({p["program_id"] for p in paths}),
            "coded_ids": len({p["program_id"] for p in paths if years(p)}),
            "four_year_ids": len({p["program_id"] for p in paths if years(p) == {1, 2, 3, 4}}),
            "dated_year_and_semester": sum(t["season"] is not None for t in terms),
            "annual_blocks": sum(t["year"] is not None and t["season"] is None for t in terms),
            "ordinal_blocks": sum(t["year"] is None for t in terms),
            "rows": len(items), "coded_rows": sum(bool(i["labels"]) for i in items),
            "sample_labels": len({s for i in items for s in i["labels"]}),
            "ds_tracks": len(groups["ds"]["core"]) + len(groups["ds"]["collaborative"]),
            "physics_rule_rows": sum(len(groups[k]["relations"]) for k in ("physics_ba", "physics_bs")),
            "modeled_programs": None, "tested_programs": None}


def build(cache, folder, refresh=False):
    if refresh:
        fetch((u for r, u in URLS.items() if r not in charts.PDFS), cache, parallel=2)
    prior = {s["ref"]: s for s in read_rows(RELEASE / "sources.jsonl")} if RELEASE.exists() else {}
    sources = []
    for ref, u in URLS.items():
        if ref in charts.PDFS:
            raw, path = charts.document(cache.parent, ref, u, refresh)
        else:
            raw, path = load(cache, u), file(cache, u)
        s = {"ref": ref, "format": "pdf" if ref in charts.PDFS else "html",
             **provenance(u, raw, path, prior.get(ref))}
        require(not prior or s == prior.get(ref), f"changed source {ref}, review new edition")
        sources.append(s)

    @lru_cache(maxsize=None)
    def get(r):
        return profiles.body(load(cache, URLS[r]))

    directory, unique = owners()
    progs = [profiles.page(directory[n], get) for n in RECORDS]
    paths = list(plans.build(get, unique))
    groups = rules.build(get)
    folder.mkdir(parents=True)
    write_rows(folder / "sources.jsonl", sources)
    write_rows(folder / "programs.jsonl", progs)
    write_rows(folder / "paths.jsonl", paths)
    write_json(folder / "rules.json", groups)
    write_json(folder / "coverage.json", {"school_id": SCHOOL, "schema": VERSION, "edition": "mixed_and_undated",
              "summary": stats(progs, paths, groups), "files": seal(folder)})


def programs(folder=RELEASE):
    return read_rows(folder / "programs.jsonl")


def load_paths(folder=RELEASE):
    return read_rows(folder / "paths.jsonl")


def term_options(year, season, *, program_id=None, include_review=False, folder=RELEASE):
    """Yield semester-specific examples only. Preserve scope, electives and unresolved options."""
    require(type(year) is int and year in range(1, 5) and season in plans.SEASONS, "bad term")
    if program_id is not None:
        require(any(p["program_id"] == program_id for p in candidates(SCHOOL)), "unknown program")
    for p in load_paths(folder):
        if (program_id and p["program_id"] != program_id) or p.get("review_title") and not include_review:
            continue
        for t in p["terms"]:
            if (t["year"], t["season"]) == (year, season):
                yield {**{k: v for k, v in p.items() if k != "terms"}, **t}


def validate_path(p):
    terms = p["terms"]
    if p["basis"] == "semester":
        first = 2 if p["ref"] == "p26b" else 1
        require([(t["year"], t["season"]) for t in terms] ==
                [(y, s) for y in range(first, 5) for s in plans.SEASONS], "semester order")
    elif p["basis"] == "annual":
        first = 3 if p["ref"] == "p09a" else 1
        require(all(t["season"] is None for t in terms) and
                [t["year"] for t in terms] == list(range(first, 5)), "annual year")
    else:
        french = p["ref"] == "p40a"
        require(all(t["year"] is t["season"] is None for t in terms), "invented term")
        require([t["ordinal"] for t in terms if t["ordinal"]] == list(range(1, 9 if french else 11)),
                "ordinal terms")
        if french:
            require(len(terms) == 8 + p["extra_session"] and
                    sum(i["credits"] or 0 for t in terms for i in t["items"]) == 30, "French major credits")
    if p["ref"] == "p11b":
        totals = [sum(i["credits"] for i in t["items"]) for t in terms]
        require(sum(totals) == 120 and all(t["credit_range"] == [v, v] for t, v in zip(terms, totals)),
                "neuroscience totals")
    if p["ref"] == "p26b":
        require(all(t["major_year"] + 1 == t["year"] for t in terms), "DS entry")
    for t in terms:
        require(t["items"] and len({i["line"] for i in t["items"]}) == len(t["items"]), "duplicate line")
        for i in t["items"]:
            require(all(re.fullmatch(r"[A-Z]+ \d{4}", s) for s in i["labels"]), "course label")
            if "groups" in i:
                require(i["labels"] == [s for group in i["groups"] for s in group] + i.get("research_choices", []),
                        "chemistry grouping")
                require(all(0 <= lo <= hi for lo, hi in i["credits_in_print_order"]), "credit range")


def verify(folder=RELEASE):
    require(digest((folder / "coverage.json").read_bytes().replace(b"\r\n", b"\n")) == SEAL, "new edition")
    report = read_json(folder / "coverage.json")
    require(report["files"] == seal(folder) and report["schema"] == VERSION, "file mismatch")
    sources = read_rows(folder / "sources.jsonl")
    require(len(sources) == len({s["url"] for s in sources}) == len(URLS)
            and {s["ref"]: s["url"] for s in sources} == URLS, "source links")
    for s in sources:
        date.fromisoformat(s["accessed"])
        require(re.fullmatch("[a-f0-9]{64}", s["sha256"]) and
                urlsplit(s["url"]).hostname.endswith(".virginia.edu"), "source identity")
        if s["ref"] in charts.PDFS:
            require(s["sha256"] == charts.PDFS[s["ref"]][1], "PDF identity")
    directory, single = owners()
    progs = programs(folder)
    require(len(progs) == len(RECORDS) and {p["name"] for p in progs} == RECORDS.keys(), "program list")
    for p in progs:
        require(all(p[k] == directory[p["name"]][k] for k in ("program_id", "school_id", "unit_ids")), "ID")
        require([v["ref"] for v in p["variants"]] == RECORDS[p["name"]], "source list")
        for v in p["variants"]:
            require(v["url"] == URLS[v["ref"]] and all(re.fullmatch(r"[A-Z]+ \d{4}", s) for s in v["labels"]),
                    "source variant")
    paths = load_paths(folder)
    require(len(paths) == len({p["id"] for p in paths}), "duplicate table")
    for p in paths:
        require(p["program_id"] == single[p["ref"]]["program_id"] and p["url"] == URLS[p["ref"]], "path owner")
        validate_path(p)
    groups = read_json(folder / "rules.json")
    require(all(set(g.get("refs", [g.get("ref")])) <= URLS.keys() for g in groups.values()), "rule references")
    require(groups["human_biology"]["year3"]["terms_unresolved"], "conflicting timing")
    result = stats(progs, paths, groups)
    require(result == report["summary"], "count drift")
    return result


def progress_rows():
    yield {"school_id": SCHOOL, "term": "mixed_editions", "scenario_id": "uva_program_evidence",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "partial_department_rules_and_samples_not_enrollment",
           "artifact_path": "university/catalogs/pathways/virginia/data/coverage.json"}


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
