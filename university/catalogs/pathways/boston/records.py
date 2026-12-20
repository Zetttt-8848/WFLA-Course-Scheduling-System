"""Reviewed school and department contexts from Boston College's undergraduate catalog."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from pathlib import Path
import re

from ...model import BASE, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import candidates
from ...plans.parse import text
from ...verify import require
from ..fetch import CACHE, fetch, file, load
from ..native import document
from ..records import provenance, read_pages, seal, unit_names, write_shards
from .parse import HOME, INDEX, PREFIX, SCHOOL, SELECTED, YEARS, directory, mapping, parse

RELEASE = BASE / "pathways/boston/data"
EDITION = "2025–2026 University Catalog"


def links(targets):
    rows = []
    units = unit_names(SCHOOL)
    for p in candidates(SCHOOL):
        mode, target = mapping(p, targets, units)
        rows.append({"program_id": p["program_id"], "unit_ids": p["unit_ids"], "scope": mode, "key": target})
    return rows


def summarize(origins, rows, paths, files):
    pages = {p["key"]: p for p in rows}
    codes = [code for p in rows for obs in p["observations"] for code in obs[2]]
    samples = [s for p in rows for s in p["samples"]]
    years = [y for s in samples for y in s["years"]]
    items = [a for y in years for a in y["items"]]
    return {
        "schema": "bc-context-1", "school_id": SCHOOL, "method": "public_html",
        "catalog_heading": EDITION, "entry_cohort": None, "term": None, "origins": origins,
        "field": "undergraduate navigation / main / h3, h4, h5, p, terminal li and adjacent year sequences",
        "pages": len(rows), "navigation_links": sum(len(p["at"]) for p in rows),
        "directory_entries": len(paths), "linked_entries": sum(bool(x["key"]) for x in paths),
        "entry_scopes": dict(Counter(x["scope"] for x in paths)),
        "contexts_with_course_mentions": sum(any(r[2] for r in p["observations"]) for p in rows),
        "observations": sum(len(p["observations"]) for p in rows),
        "context_mentions": len(codes), "distinct_context_codes": len({k for k, _ in codes}),
        "context_shorthand_suffixes": sum(bool(t) for _, t in codes),
        "pages_with_samples": sum(bool(p["samples"]) for p in rows),
        "entries_with_samples": sum(bool(pages.get(x["key"], {}).get("samples")) for x in paths),
        "samples": len(samples), "years": len(years), "years_with_code": sum(
            any(it[1] for it in y["items"]) for y in years),
        "all_years_with_code": sum(all(any(it[1] for it in y["items"]) for y in s["years"]) for s in samples),
        "sample_items": len(items), "sample_mentions": sum(len(it[1]) for it in items), "files": files,
    }


def build(cache, folder, refresh, replay):
    require(not folder.exists() or not any(folder.iterdir()), "choose a fresh destination")
    if refresh:
        fetch([HOME, INDEX], cache)
    old = {}
    if replay:
        sources = read_json(RELEASE / "coverage.json")["origins"] + read_pages(RELEASE)
        old = {p["url"]: p for p in sources}

    def source(u):
        return provenance(u, load(cache, u), file(cache, u), old.get(u))

    origins = [source(HOME), source(INDEX)]
    home = document(load(cache, HOME))
    require(EDITION in [text(n) for n in home.xpath("//h3")], "catalog edition changed")
    targets = directory(load(cache, INDEX))
    if refresh:
        fetch([t["url"] for t in targets.values()], cache)
    rows = []
    for k, target in sorted(targets.items()):
        u = target["url"]
        rows.append({**target, **source(u), "status": "public_html", **parse(load(cache, u), k)})
    paths = links(targets)
    folder.mkdir(parents=True, exist_ok=True)
    write_rows(folder / "links.jsonl", paths)
    write_shards(folder, "pages", rows)
    result = summarize(origins, rows, paths, seal(folder))
    write_json(folder / "coverage.json", result)
    if replay:
        require(result == read_json(RELEASE / "coverage.json"), "Boston College snapshot changed")


def validate(codes):
    for code, tail in codes:
        require(re.fullmatch("[A-Z]{4}[0-9]{4}", code), "invalid code")
        if tail is not None:
            require(re.fullmatch("[0-9]{4}", tail), "bad abbreviated suffix")


def verify(folder=RELEASE):
    coverage = read_json(folder / "coverage.json")
    origins = coverage["origins"]
    require([p["url"] for p in origins] == [HOME, INDEX], "incorrect catalog root")
    paths = read_rows(folder / "links.jsonl")
    pages = read_pages(folder)
    targets = {p["key"]: p for p in pages}
    require([p["key"] for p in pages] == sorted(targets), "invalid catalog keys")
    require(paths == links(targets), "directory join differs")
    for p in origins + pages:
        date.fromisoformat(p["accessed"])
        require(re.fullmatch("[0-9a-f]{64}", p["sha256"]), "bad source fingerprint")
    positions = set()
    for p in pages:
        require(p["url"] == "https://www.bc.edu" + PREFIX + p["key"] + ".html", "unexpected URL")
        for n in p["at"]:
            require(n > 0 and n not in positions, "repeated navigation position")
            positions.add(n)
        require([s["title"] for s in p["samples"]] == SELECTED.get(p["key"], []), "sample changed")
        for i, tag, codes, flags, value in p["observations"]:
            require(i > 0 and tag in {"h3", "h4", "h5", "p", "li"}, "bad location")
            validate(codes)
        for sample in p["samples"]:
            yy = sample["years"]
            require(len(yy) == 4 and all(YEARS.fullmatch(y["label"]) for y in yy), "bad years")
            require([y["label"].split()[0] for y in yy] in [
                ["First", "Second", "Third", "Fourth"], ["Freshman", "Sophomore", "Junior", "Senior"],
                ["First", "Sophomore", "Junior", "Senior"]], "year order")
            for y in yy:
                require(y["items"] and y["heading"] > sample["heading"], "orphan year")
                semesters = {term for term, _, _ in y["items"]}
                require(semesters == ({"Semester I", "Semester II"} if p["key"] == "cson" else {None}),
                        "term not evidenced")
                for _, codes, _ in y["items"]:
                    validate(codes)
    require(coverage == summarize(origins, pages, paths, seal(folder)), "coverage differs")
    return {k: v for k, v in coverage.items() if isinstance(v, int)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cache", type=Path, default=CACHE)
    cli.add_argument("--fetch", action="store_true")
    cli.add_argument("--replay", action="store_true")
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    if args.out:
        build(args.cache, args.out, args.fetch, args.replay)
    elif args.fetch or args.replay:
        cli.error("--fetch and --replay require an empty --out folder")
    print(packed(verify(args.out or RELEASE)))


if __name__ == "__main__":
    main()
