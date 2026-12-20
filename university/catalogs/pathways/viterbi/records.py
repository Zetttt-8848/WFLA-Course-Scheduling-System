"""USC Viterbi semester maps with annotated units, entry variants, and review flags."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date, datetime
from pathlib import Path
import re
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

from ...model import BASE, digest, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import AGENT, candidates, read
from ...verify import require
from ..fetch import CACHE, fetch, file, load
from ..records import provenance, seal
from .geometry import extract
from .panels import CEE, CURRENT, DETAILS, EMPHASES, GRID_PAGES, PDF, RAW_SHA, layout

SCHOOL = "usc.edu"
VERSION = "viterbi-handbook-2025-26-v1"
RELEASE = BASE / "pathways/viterbi/data"
SEAL = "e71ef3af895067a23d827787ff4219bb2ee797fe344e9393b69ad3d3f0322136"
WEB = {"construction": CEE, "current_cs": CURRENT}


def download(pdf_path):
    require(not pdf_path.resolve().is_relative_to(BASE), "keep raw PDF outside release")
    host = urlsplit(PDF).hostname
    robot = RobotFileParser()
    try:
        robot.parse(read("https://" + host + "/robots.txt", host).decode("utf-8").splitlines())
    except HTTPError as exc:
        if exc.code != 404:
            raise
        robot.parse([])
    require(robot.can_fetch(AGENT, PDF), "access restriction")
    time.sleep(max(3, robot.crawl_delay(AGENT) or 0))
    request = Request(PDF, headers={"User-Agent": AGENT + "/1.0 (undergraduate catalog research)"})
    with urlopen(request, timeout=45) as response:
        require(response.status == 200 and response.geturl() == PDF, "unexpected response")
        chunk = response.read(8_000_001)
    require(digest(chunk) == RAW_SHA, "changed source")
    pdf_path.parent.mkdir(exist_ok=True, parents=True)
    pdf_path.write_bytes(chunk)


def registry():
    items = candidates(SCHOOL)
    selected = {name for n in GRID_PAGES for name, *_ in layout(n)}
    found = {}
    for p in items:
        if p["name"] in selected:
            require(p["name"] not in found and p["degree"] == "BS", "ambiguous degree")
            found[p["name"]] = {"program_id": p["program_id"], "unit_ids": p["unit_ids"]}
    require(set(found) == selected, "directory names")
    return found


def label(page, panel):
    return f"USC-25-26-p{page:02d}-{panel}"


def stats(plans):
    terms = [t for p in plans for t in p["terms"]]
    items = [i for t in terms for i in t["items"]]
    by_year = [p for p in plans if len({t["year"] for t in p["terms"] if t["year"]
                                        and any(i["codes"] for i in t["items"])}) == 4]
    return {"directory": len(candidates(SCHOOL)), "pdf_pages": 57, "diagram_pages": len(GRID_PAGES),
            "linked_directory_ids": len({p["program_id"] for p in plans}), "paths": len(plans),
            "full_grids": sum(p["scope"] == "full" for p in plans),
            "emphasis_fragments": sum(p["scope"] == "partial" for p in plans),
            "explicit_year_and_code_ids": len({p["program_id"] for p in plans if any(
                t["year"] and any(i["codes"] for i in t["items"]) for t in p["terms"])}),
            "all_years_with_code_paths": len(by_year),
            "all_years_with_code_ids": len({p["program_id"] for p in by_year}),
            "year_term_blocks": sum(t["year"] is not None for t in terms),
            "unassigned_cells": sum(len(t["items"]) for t in terms if not t["year"]),
            "cells": len(items), "coded_cells": sum(bool(i["codes"]) for i in items),
            "distinct_course_labels": len({c for i in items for c in i["codes"]}),
            "cell_kinds": dict(Counter(i["kind"] for i in items)),
            "unit_fields": sum(i["units"] is not None for i in items),
            "unit_ranges": sum("-" in (i["units"] or "") for i in items),
            "coded_annotations": sum("annotation_codes" in i for i in items),
            "explicit_coreq_cells": sum("explicit_coreq" in i for i in items),
            "explicit_prereq_cells": sum("explicit_prereq" in i for i in items),
            "modeled_programs": None, "tested_programs": None}


def build(folder, cache=CACHE, pdf_path=Path("tmp/catalogs/usc-handbook.pdf"), refresh=False):
    import pymupdf
    require(not folder.exists(), "new output directory required")
    if refresh:
        fetch(WEB.values(), cache)
        if not pdf_path.is_file():
            download(pdf_path)
    require(digest(pdf_path.read_bytes()) == RAW_SHA, "handbook review required")
    previous = read_json(RELEASE / "coverage.json")["sources"] if RELEASE.exists() else {}
    sources = {"handbook": {"url": PDF, "sha256": RAW_SHA, "edition": "2025-26",
               "accessed": previous.get("handbook", {}).get(
                   "accessed", datetime.fromtimestamp(pdf_path.stat().st_mtime).date().isoformat())}}
    for key, url in WEB.items():
        ref = provenance(url, load(cache, url), file(cache, url), previous.get(key))
        ref["edition"] = None
        require(not previous or previous[key] == ref, "web version requires review")
        sources[key] = ref
    with pymupdf.open(pdf_path) as doc:
        require(len(doc) == 57 and "2025-26" in doc[0].get_text(), "unknown year")
        paths = extract(doc)
    index = registry()
    for item in paths:
        n = item["page"]
        item.update(index[item["name"]])
        item["id"] = label(n, item["panel"])
        item["scope"] = "partial" if n in EMPHASES else "full"
        item["base_context_page"] = EMPHASES[n][0] if n in EMPHASES else None
    folder.mkdir(parents=True)
    write_rows(folder / "paths.jsonl", paths)
    write_json(folder / "coverage.json", {"school_id": SCHOOL, "schema": VERSION, "sources": sources,
               "details": DETAILS, "grid_pages": GRID_PAGES, "summary": stats(paths), "files": seal(folder)})


def load_paths(folder=RELEASE):
    require(digest((folder / "coverage.json").read_bytes().replace(b"\r\n", b"\n")) == SEAL, "snapshot")
    require(read_json(folder / "coverage.json")["files"] == seal(folder), "data changed")
    return read_rows(folder / "paths.jsonl")


def term_options(year, season="fall", *, program_id=None):
    """One bundle per diagram with printed term. A bundle can include choices and placeholders."""
    require(type(year) is int and 1 <= year <= 4 and season in {"fall", "spring"}, "year or term")
    for path in load_paths():
        if program_id is not None and program_id != path["program_id"]:
            continue
        for t in path["terms"]:
            if t["year"] == year and t["season"] == season:
                yield {"school_id": SCHOOL, "path_id": path["id"], "program_id": path["program_id"],
                       "name": path["name"], "entry_cs": path["entry_cs"], "track": path["track"],
                       "scope": path["scope"], "page": path["page"], **t}


def verify(folder=RELEASE):
    paths = load_paths(folder)
    spec = read_json(folder / "coverage.json")
    require((spec["schema"], spec["school_id"], spec["grid_pages"]) == (VERSION, SCHOOL, GRID_PAGES),
            "published scope")
    require(spec["details"] == DETAILS and spec["sources"]["handbook"]["sha256"] == RAW_SHA,
            "policy or source")
    for k, url in {"handbook": PDF, **WEB}.items():
        source = spec["sources"][k]
        date.fromisoformat(source["accessed"])
        require(source["url"] == url and re.fullmatch("[0-9a-f]{64}", source["sha256"]), "source key")
    index = registry()
    expected = {label(n, j): (n, j, name, track, periods, entry)
                for n in GRID_PAGES for j, (name, track, periods, entry) in enumerate(layout(n), 1)}
    require([path["id"] for path in paths] == list(expected), "diagram coverage")
    positions = set()
    for p in paths:
        n, j, name, track, periods, entry = expected[p["id"]]
        require((p["page"], p["panel"], p["name"], p["track"], p["entry_cs"]) == (n, j, name, track, entry),
                "panel identity")
        require(all(p[k] == v for k, v in index[name].items()), "program links")
        require([(t["year"], t["season"]) for t in p["terms"]] == list(dict.fromkeys(periods)), "term labels")
        if p["entry_cs"]:
            first = [code for t in p["terms"] for item in t["items"] for code in item["codes"]
                     if re.match(r"CSCI 10[23]", code)]
            require(first[0].startswith("CSCI " + p["entry_cs"]), "entry path")
        for t in p["terms"]:
            require(t["items"], "empty term")
            for item in t["items"]:
                pos = n, item["col"], item["row"]
                require(pos not in positions, "overlap")
                positions.add(pos)
                require((item["units"] is None) == (pos == (42, 16, 2)), "missing units")
                if item["units"] is not None:
                    require(re.fullmatch(r"\d(?:-\d)?", item["units"]), "credit format")
                require((item["kind"] == "placeholder") == (not item["codes"]), "kind")
                for c in item["codes"] + item.get("annotation_codes", []):
                    require(re.fullmatch(r"[A-Z]{2,5} \d{3}[a-zA-Z]{0,3}", c), "course label")
                if "explicit_coreq" in item:
                    require(set(item["explicit_coreq"]) <= set(item["annotation_codes"]), "corequisite")
    result = stats(paths)
    require(result == spec["summary"], "figure counts")
    return result


def progress_rows():
    yield {"school_id": SCHOOL, "term": "2025-26", "scenario_id": "viterbi_semester_diagrams",
           "run_id": VERSION, "status": "reference_only", "evidence_type": "real_partial",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "prior_year_examples_partial_tracks_not_current_registration",
           "artifact_path": "university/catalogs/pathways/viterbi/data/coverage.json"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--pdf", type=Path, default=Path("tmp/catalogs/usc-handbook.pdf"))
    parser.add_argument("--out", type=Path)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    if args.out:
        build(args.out, args.cache, args.pdf, args.fetch)
    elif args.fetch:
        parser.error("--out required")
    print(packed(verify(args.out or RELEASE)))
