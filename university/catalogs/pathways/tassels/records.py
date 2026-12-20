"""Rebuild and verify UCLA Tassels historical plans. No network for replay or verification."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from pathlib import Path
import re
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
import time

from ...model import BASE, digest, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import AGENT, candidates
from ...verify import require
from ..fetch import CACHE, fetch, file, load, read
from ..records import provenance, seal
from .geometry import INDEX, RENAME, SCHOOL, SEASONS, extract, link, maps

PDFS = Path("tmp/catalogs/ucla-maps")
RELEASE = BASE / "pathways/tassels/data"
VERSION = "ucla-quarter-plans-2024-v1"
SEAL = "a552b437e07331761577576c47c9bcf06cfde6c489cd173ff73d3551956ca307"


def pdf_file(folder, url):
    return folder / (digest(url.encode())[:24] + ".pdf")


def download(folder, urls):
    require(not folder.resolve().is_relative_to(BASE), "cache outside release")
    folder.mkdir(parents=True, exist_ok=True)
    host = urlsplit(INDEX).hostname
    bot = RobotFileParser()
    try:
        bot.parse(read("https://" + host + "/robots.txt", host).decode().splitlines())
    except HTTPError as exc:
        if exc.code != 404:
            raise
        bot.parse([])
    for url in urls:
        target = pdf_file(folder, url)
        if target.exists():
            continue
        require(urlsplit(url).hostname == host and url.startswith("https://") and bot.can_fetch(AGENT, url),
                "unexpected PDF URL")
        time.sleep(max(3, bot.crawl_delay(AGENT) or 0))
        body = read(url, host)
        require(body.startswith(b"%PDF"), "unexpected body")
        target.write_bytes(body)


def coded_years(plan):
    return {t["year"] for t in plan["terms"] if any("labels" in i for i in t["items"])}


def problems(plan):
    for t in plan["terms"]:
        if sum(i["units"] for i in t["items"]) != t["units"]:
            yield ("subtotal", t["band"], t["column"])
        if any(i.get("missing_label") for i in t["items"]):
            yield ("unnamed", t["band"], t["column"])
    for t in plan["outside"]:
        if t["units"] or t["items"]:
            yield ("unassigned", t["band"], t["column"])


def stats(plans):
    terms = [t for p in plans for t in p["terms"]]
    slots = [i for t in terms for i in t["items"]]
    extra = [t for p in plans for t in p["outside"]]
    return {"directory": len(candidates(SCHOOL)), "maps": len({p["url"] for p in plans}),
            "ids": len({p["program_id"] for p in plans}), "paths": len(plans),
            "length_3": sum(p["plan_years"] == 3 for p in plans),
            "length_4": sum(p["plan_years"] == 4 for p in plans),
            "paths_without_unit_flags": sum(not list(problems(p)) for p in plans),
            "issues": dict(Counter(k for p in plans for k, _, _ in problems(p))),
            "quarters": len(terms), "positive_quarters": sum(t["units"] > 0 for t in terms),
            "aligned_headers": sum(t["season_origin"] == "aligned" for t in terms),
            "year4_template_only": sum(1 for p in plans if p["outside"]
                                       and p["outside"][0]["outside_plan"] == "extra_heading"),
            "outside_units": sum(t["units"] for t in extra), "outside_slots": sum(len(t["items"]) for t in extra),
            "slots": len(slots), "slots_with_labels": sum("labels" in i for i in slots),
            "distinct_labels": len({s for i in slots for s in i.get("labels", [])}),
            "multiple_labels": sum(len(i.get("labels", [])) > 1 for i in slots),
            "slash": sum("/" in i.get("links", []) for i in slots),
            "or": sum("or" in i.get("links", []) for i in slots),
            "coded_year_ids": len({p["program_id"] for p in plans if coded_years(p)}),
            "coded_four_year_ids": len({p["program_id"] for p in plans if coded_years(p) == {1, 2, 3, 4}}),
            "modeled_programs": None, "tested_programs": None}


def build(cache, pdf_dir, folder, refresh=False):
    if refresh:
        fetch([INDEX, RENAME], cache)
    targets = maps(load(cache, INDEX))
    require(b"from Chicana and Chicano Studies to Chicana/o and Central American Studies" in load(cache, RENAME),
            "rename evidence missing")
    if refresh:
        download(pdf_dir, targets)
    prior = {}
    if RELEASE.is_dir():
        prior = {r["url"]: r for r in read_rows(RELEASE / "sources.jsonl")}
    sources, plans = [], []
    directory = candidates(SCHOOL)
    for url in [INDEX, RENAME] + targets:
        if url in (INDEX, RENAME):
            raw, path = load(cache, url), file(cache, url)
        else:
            path = pdf_file(pdf_dir, url)
            raw = path.read_bytes()
            found = list(extract(raw, url, directory))
            require(found, "no diagram in major PDF")
            plans.extend(found)
        source = provenance(url, raw, path, prior.get(url))
        require(not prior or prior.get(url) == source, "source changed, review edition")
        sources.append(source)
    folder.mkdir(parents=True)
    write_rows(folder / "plans.jsonl", plans)
    write_rows(folder / "sources.jsonl", sources)
    write_json(folder / "coverage.json", {"schema": VERSION, "school_id": SCHOOL, "edition": "Fall 2024",
                                          "summary": stats(plans), "files": seal(folder)})


def load_paths(folder=RELEASE):
    return read_rows(folder / "plans.jsonl")


def term_options(year, season="fall", *, program_id=None, plan_years=None, include_flagged=False, folder=RELEASE):
    """Yield positive-credit term samples. The entire plan is held back on any unresolved unit anomaly."""
    require(type(year) is int and year in range(1, 5) and season in SEASONS, "bad year or season")
    require(plan_years in (None, 3, 4), "bad path length")
    if program_id is not None:
        require(program_id in {p["program_id"] for p in candidates(SCHOOL)}, "unknown program ID")
    for p in load_paths(folder):
        if program_id is not None and p["program_id"] != program_id:
            continue
        if plan_years and p["plan_years"] != plan_years:
            continue
        flags = list(problems(p))
        if flags and not include_flagged:
            continue
        for t in p["terms"]:
            if (year, season) == (t["year"], t["season"]) and t["units"]:
                yield {**{k: p[k] for k in ("program_id", "title", "url", "page", "plan_years")},
                       "edition": "Fall 2024", "plan_issues": flags, **t}


def verify(folder=RELEASE):
    require(digest((folder / "coverage.json").read_bytes().replace(b"\r\n", b"\n")) == SEAL, "new edition")
    report = read_json(folder / "coverage.json")
    require(report["files"] == seal(folder) and report["schema"] == VERSION, "file mismatch")
    sources = read_rows(folder / "sources.jsonl")
    plans = load_paths(folder)
    require(len(plans) == len({(p["program_id"], p["plan_years"]) for p in plans})
            == len({(p["url"], p["page"]) for p in plans}), "duplicate plan")
    urls = {s["url"] for s in sources}
    require(len(sources) == len(urls) and urls == {INDEX, RENAME, *(p["url"] for p in plans)}, "source set")
    for r in sources:
        date.fromisoformat(r["accessed"])
        require(re.fullmatch("[a-f0-9]{64}", r["sha256"]), "source fingerprint")
    programs = candidates(SCHOOL)
    for p in plans:
        require(all(p[k] == v for k, v in link(p["title"], programs).items()), "degree link")
        require(len(p["terms"]) == p["plan_years"] * 4 and len(p["terms"] + p["outside"]) == 16,
                "plan coverage")
        running = 0
        for j, t in enumerate(p["terms"] + p["outside"]):
            k, n = divmod(j, 4)
            require((t["band"], t["column"]) == (k + 1, n + 1), "grid order")
            if k < p["plan_years"]:
                require((t["year"], t["season"]) == (k + 1, SEASONS[n]), "year or quarter")
            else:
                require("year" not in t and "season" not in t and "outside_plan" in t, "unassigned units")
            running += t["units"]
            require(t.get("cumulative") == (running if j else None), "printed cumulative vs subtotals")
            require(len({i["line"] for i in t["items"]}) == len(t["items"]), "double counted line")
            for i in t["items"]:
                require(i["units"] > 0 and 1 <= i["line"] <= 5, "bad unit row")
                refs = i.get("labels", [])
                require(all(re.fullmatch(r"[A-Za-z &]+ M?\d+[A-Z]*", v) for v in refs), "noncourse reference")
                require(all(0 < n < len(refs) for n in i.get("expanded", [])), "orphan continuation")
                if refs:
                    require(len(refs) == 1 + sum(op in ("or", "/", "+") for op in i.get("links", [])),
                            "label connectors")
    result = stats(plans)
    require(result == report["summary"], "coverage differs")
    return result


def progress_rows():
    yield {"school_id": SCHOOL, "term": "Fall 2024", "scenario_id": "ucla_tassels_quarter_paths",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "historical_samples_not_current_degree_or_enrollment",
           "artifact_path": "university/catalogs/pathways/tassels/data/coverage.json"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--pdf-dir", type=Path, default=PDFS)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    if args.out:
        build(args.cache, args.pdf_dir, args.out, args.fetch)
    elif args.fetch:
        parser.error("--out required")
    print(packed(verify(args.out or RELEASE)))
