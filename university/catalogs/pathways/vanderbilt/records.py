"""Vanderbilt A&S evidence replay and integrity check."""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
import re

from ...model import BASE, digest, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import candidates
from ...plans.parse import text
from ...verify import require
from ..fetch import CACHE, fetch, file, load
from ..records import provenance, seal
from . import rules
from .locators import LOCATORS
from .paths import ENTRY, paths
from .programs import (AXLE, BCB, ECON, INDEX, LEGACY, PPS, SCHOOL, TRACKS, article, historical,
                       indexed, listed, profile, region, url)

RELEASE = BASE / "pathways/vanderbilt/data"
VERSION = "vand-as-2026-12-v1"
SEAL = "258ef3d4459a92ce4e19b405c7fd836bc45687b81f916cafc8aa88e8e92b1a7e"


def targets():
    return list(dict.fromkeys([INDEX, AXLE, *(url(p) for p in indexed().values()),
                               *LEGACY.values(), *TRACKS.values()]))


def stats(pages, samples, ruleset, sources):
    rows = [v for p in pages for v in p["variants"]]
    terms = [t for s in samples for t in s["terms"]]
    cells = [c for t in terms for c in t["items"]]
    by_url = {s["url"]: s["sha256"] for s in sources}
    return {"directory": len(candidates(SCHOOL)), "as_majors": len(pages), "department_urls": len(
            {p["url"] for p in pages}), "distinct_bodies": len({by_url[p["url"]] for p in pages}),
            "linked_ids": len({p["program_id"] for p in pages}), "named_lists": sum(listed(p) for p in pages),
            "variants": len(rows), "profiles_with_hours": sum(q["hours"] is not None for q in rows),
            "ids_with_hours": sum(any(v["hours"] for v in p["variants"]) for p in pages),
            "distinct_labels": len({s for q in rows for s in q["labels"]}),
            "variant_cohorts": sum(bool(q["cohort"]) for q in rows),
            "rulesets": len(ruleset), "historical_maps": len(samples), "historical_terms": len(terms),
            "scheduled_sample_rows": len(cells), "rows_with_labels": sum(bool(c["labels"]) for c in cells),
            "rows_with_hours": sum(c["hours"] is not None for c in cells),
            "unslotted": sum(len(s["unplaced"]) for s in samples),
            "historical_ids": len({p["program_id"] for p in samples}),
            "modeled_programs": None, "tested_programs": None}


def build(cache, folder, refresh=False):
    if refresh:
        fetch(targets(), cache)

    def get(u):
        return article(load(cache, u))

    idx = indexed()
    major_links = [(text(a.getparent().getparent().xpath("./td")[0]), a.get("href"))
                   for a in get(INDEX).xpath(".//a[@href]") if text(a) == "Major"]
    require(len(major_links) == len(idx) == len(LOCATORS) and
            set(major_links) == {(p["name"], p["url"]) for p in idx.values()}, "A&S denominator")
    require("enrolled before Fall 2025" in text(get(AXLE)), "AXLE boundary")
    pages = [profile(n, p, load(cache, url(p))) for n, p in idx.items()]
    prior = {}
    if RELEASE.is_dir():
        prior = {s["url"]: s for s in read_rows(RELEASE / "sources.jsonl")}
    sources = []
    for u in targets():
        row = provenance(u, load(cache, u), file(cache, u), prior.get(u))
        require(not prior or prior.get(u) == row, "source changed, review edition")
        sources.append(row)
    history = {name: {"url": u, "regions": historical(name, get(u))} for name, u in LEGACY.items()}
    samples = [s for track, u in TRACKS.items() for s in paths(get(u), track, u, idx[BCB]["program_id"])]
    ruleset = rules.build(lambda name: region(name, get(url(idx[name]))))
    folder.mkdir(parents=True)
    write_rows(folder / "sources.jsonl", sources)
    write_rows(folder / "programs.jsonl", pages)
    write_rows(folder / "samples.jsonl", samples)
    write_json(folder / "rules.json", ruleset)
    write_json(folder / "legacy.json", history)
    write_json(folder / "coverage.json", {"schema": VERSION, "school_id": SCHOOL,
              "edition": "mixed_and_undated", "summary": stats(pages, samples, ruleset, sources), "files": seal(folder)})


def programs(folder=RELEASE):
    return read_rows(folder / "programs.jsonl")


def load_paths(folder=RELEASE):
    return read_rows(folder / "samples.jsonl")


def term_options(year, season, *, track, placement, folder=RELEASE):
    """An independent historical example, never a substitute for the BS curriculum."""
    require(type(year) is int and year in range(1, 5) and season in ("spring", "fall"), "bad term")
    require(track in TRACKS and placement in ENTRY, "unknown route")
    p, = [s for s in load_paths(folder) if s["track"] == track and s["placement"] == placement]
    term, = [t for t in p["terms"] if (t["year"], t["season"]) == (year, season)]
    return {**{k: v for k, v in p.items() if k != "terms"}, **term}


def verify(folder=RELEASE):
    require(digest((folder / "coverage.json").read_bytes().replace(b"\r\n", b"\n")) == SEAL, "edition")
    report = read_json(folder / "coverage.json")
    require(report["files"] == seal(folder) and report["schema"] == VERSION, "file mismatch")
    sources = read_rows(folder / "sources.jsonl")
    require([s["url"] for s in sources] == targets(), "sources")
    for source in sources:
        date.fromisoformat(source["accessed"])
        require(re.fullmatch("[a-f0-9]{64}", source["sha256"]), "digest")
    pages = programs(folder)
    idx = indexed()
    require(len(pages) == len(idx) == len(LOCATORS) and set(idx) == {p["name"] for p in pages}, "major list")
    for p in pages:
        source = idx[p["name"]]
        require((p["program_id"], p["url"], p["h2"], p["directory_url"]) ==
                (source["program_id"], url(source), LOCATORS[p["name"]][0], source["url"]), "directory match")
        for v in p["variants"]:
            require(all(re.fullmatch(r"[A-Z-]+ \d{4}[A-Z]{0,2}", s) for s in v["labels"]), "non-course text")
            if v["hours"]:
                require(0 < v["hours"][0] <= v["hours"][1], "hour range")
    samples = load_paths(folder)
    require(len(samples) == 6 and {(p["track"], p["placement"]) for p in samples} ==
            {(trk, ap) for trk in TRACKS for ap in ENTRY}, "track placement")
    for p in samples:
        require(p["program_id"] == idx[BCB]["program_id"] and p["url"] == TRACKS[p["track"]]
                and p["scope"] == "AXLE_legacy", "historical path")
        require([(t["year"], t["season"]) for t in p["terms"]] ==
                [(y, s) for y in range(1, 5) for s in ("fall", "spring")], "semester order")
        for t in p["terms"]:
            for item in t["items"]:
                require(all(re.fullmatch(r"[A-Z]+ \d{4}L?", s) for s in item["labels"]), "sample label")
                require(item["hours"] in (None, 1, 3, 4, 6), "sample hours")
        require(all("season" not in t for t in p["unplaced"]), "unsupported semester")
    links = read_json(folder / "rules.json")
    bcb = links[BCB]
    require(sum(bcb["bs_from"].values()) == 40 and sum(bcb["ba_prior"].values()) == 32, "degree totals")
    eco = links[ECON]["economics"]
    require(len(eco["all_of_any"]) * 3 + sum(e["hours"] for e in eco["electives"]) == eco["total"], "ECON core")
    joint = links[ECON]["joint"]
    require(joint["economics"] + joint["history"] + joint["economic_history"] == joint["total"], "joint degree")
    require(sum(links[PPS]["hours"].values()) == 30 and sum(links["National Security"]["hours"].values()) == 39,
            "policy degree")
    result = stats(pages, samples, links, sources)
    require(result == report["summary"], "counts")
    return result


def progress_rows():
    yield {"school_id": SCHOOL, "term": "mixed_editions", "scenario_id": "vand_as_majors",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "partial_major_rules_legacy_axle_samples_only",
           "artifact_path": "university/catalogs/pathways/vanderbilt/data/coverage.json"}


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
