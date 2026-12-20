"""Student-facing Illinois Grainger degree maps. No enrollment or identity inputs."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from pathlib import Path
import re
from urllib.parse import urljoin

from ...model import BASE, digest, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import candidates
from ...verify import require
from ..fetch import CACHE, fetch, file, load
from ..records import provenance, seal, unit_names
from .maps import (INDEX, PHYSICS, PHYSICS_MAP, ROOT, COURSE, SEMESTERS, discover, document,
                   edge_groups, listing, parse, terms)

SCHOOL = "illinois.edu"
VERSION = "grainger-map-1"
RELEASE = BASE / "pathways/grainger/data"
SEAL = "7b4db2df9c879aab0b60b5fcf2d3c6677ef6d3eda406ad2dee516384e9afc3a2"
ALIASES = {
    "Agricultural and Biological Engineering": "Agricultural & Biological Engineering",
    "Materials Engineering": "Materials Science & Engineering",
    "Nuclear, Plasma and Radiological Engineering": "Nuclear, Plasma & Radiological Engineering",
    "Nuclear, Plasma and Radiological Engineering + Data Science":
        "Nuclear, Plasma, and Radiological Engineering + Data Science"}
# Reviewed separately in the linked PDF, page 1, first row. Its edition may differ from the map.
STATIC = {"url": "https://ws.engr.illinois.edu/sitemanager/getfile.asp?id=3962",
          "sha256": "41160daecfcc54452daabf3186295d861327f1bb7f4907b007dc319820911c81",
          "accessed": "2026-12-20", "revision_label": "3/22", "page": 1,
          "term_hours": [[15, 16], [17, 18], [16, 16], [17, 17], [15.5, 15.5],
                         [16.5, 16.5], [15, 15], [15, 15]]}


def directory():
    names = unit_names(SCHOOL)
    selected = [p for p in candidates(SCHOOL) if p["degree"] == "BS" and
                "Grainger College of Engineering" in [names[k] for k in p["unit_ids"]]]
    by_name = {p["name"]: p for p in selected}
    require(len(selected) == len(by_name), "degree name collision")
    return by_name


def crosswalk(spec, by_name):
    name = spec["program"]
    if name == "Physics" and spec["status"] == "historical":
        return {"program_id": None, "unit_ids": [], "method": "legacy_physics_unresolved"}
    p = by_name[ALIASES.get(name, name)]
    method = "explicit_alias" if name in ALIASES else "name"
    return {"program_id": p["program_id"], "unit_ids": p["unit_ids"],
            "method": "department_grid" if name == "Physics" else method}


def corroborate(get, pages, by_name):
    links = {urljoin(PHYSICS, v) for v in document(get(PHYSICS)).xpath("//main//a/@href")}
    url = by_name["Physics"]["url"]
    require(PHYSICS_MAP in links and url.removeprefix("https:") in
            {v.removeprefix("https:").removeprefix("http:") for v in links}, "department crosswalk")
    require(terms(document(get(PHYSICS_MAP))) == next(
        p["terms"] for p in pages if p["path_id"] == "physics-map"), "physics map differs")
    require(STATIC["url"] in document(get(ROOT + "mechanical-map")).xpath("//main//a/@href"),
            "static cross-check link")


def printed_comparison(pages):
    me = next(p for p in pages if p["path_id"] == "mechanical-map")
    mismatch, overlap = [], []
    for i, (term, expected) in enumerate(zip(me["terms"], STATIC["term_hours"], strict=True), 1):
        lo, hi = term["display_sum"]
        if [lo, hi] != expected:
            mismatch.append(i)
        if max(lo, expected[0]) <= min(hi, expected[1]):
            overlap.append(i)
    return {**STATIC, "ranges_not_equal": mismatch, "ranges_intersect": overlap}


def summary(pages):
    current = [p for p in pages if p["status"] != "historical"]
    coded = [(p, {t["year"] for t in p["terms"] if any("code" in i for i in t["items"])})
             for p in current]
    slots = [i for p in pages for t in p["terms"] for i in t["items"]]
    notes = [n for p in pages for n in p["notes"]]
    counts = Counter()
    absent = 0
    for p in pages:
        ids = {i["id"] for t in p["terms"] for i in t["items"]}
        for t in p["terms"]:
            for i in t["items"]:
                for name, values in edge_groups(i).items():
                    counts[name] += len(values)
                    absent += len(set(values) - ids)
    return {"directory": len(candidates(SCHOOL)), "grainger_bs_directory": len(directory()),
            "mapped_index_rows": len(current), "historical": len(pages) - len(current),
            "linked_directory_ids": len({p["program_id"] for p in current}),
            "dated_consistent_ids": len({p["program_id"] for p in current
                                         if p["edition"]["year_status"] == "labeled"}),
            "coded_all_years_ids": len({p["program_id"] for p, yrs in coded if len(yrs) == 4}),
            "indexed_year_status": dict(Counter(p["edition"]["year_status"] for p in current)),
            "indexed_terms": sum(len(p["terms"]) for p in current),
            "indexed_slots": sum(len(t["items"]) for p in current for t in p["terms"]),
            "indexed_coded_slots": sum("code" in i for p in current for t in p["terms"] for i in t["items"]),
            "paths": len(pages), "terms": sum(len(p["terms"]) for p in pages),
            "slots": len(slots), "coded_slots": sum("code" in i for i in slots),
            "distinct_course_labels": len({i["code"] for i in slots if "code" in i}),
            "credit_ranges": sum(i["credit"][0] != i["credit"][1] for i in slots),
            "references_per_item_deduped": dict(counts), "references_absent_from_map": absent,
            "repeated_course_paths": sum(bool(p["repeated_courses"]) for p in pages),
            "notes": len(notes), "unmatched_notes": sum(bool(n.get("unmatched")) for n in notes),
            "substitution_examples": sum("bundles" in n for n in notes),
            "external_transfer_notes": sum("for_external_transfer" in n for n in notes),
            "rotation_notes": sum("rotation_courses" in n for n in notes),
            "modeled_programs": None, "tested_programs": None}


def scope(entries):
    return {"index_headings": len({r["program"] for r in entries}), "index_links": len(entries),
            "link_scope": dict(Counter(r["status"] for r in entries))}


def build(cache, folder, refresh=False):
    if refresh:
        fetch([INDEX, PHYSICS, PHYSICS_MAP], cache)

    def get(url):
        return load(cache, url)

    entries = listing(get(INDEX))
    if refresh:
        fetch([r["url"] for r in entries if r["status"] == "direct"], cache)
    specs = discover(entries, get)
    if refresh:
        fetch([s["url"] for s in specs], cache)
    previous = {}
    if RELEASE.exists():
        previous = {r["url"]: r for r in read_rows(RELEASE / "sources.jsonl")}
    sources = []
    for u in [INDEX, PHYSICS, PHYSICS_MAP] + [s["url"] for s in specs]:
        record = provenance(u, get(u), file(cache, u), previous.get(u))
        require(not previous or previous.get(u) == record, "source changed, review before reissue")
        sources.append(record)
    registry = directory()
    pages = [{**parse(get(s["url"]), s), **crosswalk(s, registry)} for s in specs]
    corroborate(get, pages, registry)
    folder.mkdir(parents=True)
    write_rows(folder / "sources.jsonl", sources)
    write_rows(folder / "index.jsonl", entries)
    write_rows(folder / "maps.jsonl", pages)
    report = {"school_id": SCHOOL, "schema": VERSION, "scope": scope(entries), "summary": summary(pages),
              "secondary_check": printed_comparison(pages), "files": seal(folder)}
    write_json(folder / "coverage.json", report)


def load_paths(folder=RELEASE, *, historical=False):
    return [p for p in read_rows(folder / "maps.jsonl") if historical or p["status"] != "historical"]


def term_options(year, season="fall", *, program_id=None, historical=False):
    """Return a separate record per variant, keeping anonymous electives and source references."""
    if type(year) is not int or year not in range(1, 5) or season not in {"fall", "spring"}:
        raise ValueError("expected year 1..4 and fall or spring")
    for p in load_paths(historical=historical):
        if program_id is not None and program_id != p["program_id"]:
            continue
        info = {k: p[k] for k in ("program_id", "path_id", "label", "status", "edition", "url", "notes")}
        for t in p["terms"]:
            if t["year"] == year and t["season"] == season:
                yield {"school_id": SCHOOL, **info, **t}


def mechanical_variant(group):
    """Derived two-group illustration for the indexed Mechanical Engineering map only."""
    if group not in ("odd", "even"):
        raise ValueError("abstract group must be odd or even")
    p = next(p for p in load_paths() if p["path_id"] == "mechanical-map")
    notes = {n["rotation_courses"][0]: n for n in p["notes"] if "rotation_courses" in n}
    require(notes["RHET 105"]["odd_season"] == "spring" and notes["ME 470"]["even_season"] == "spring"
            and notes["ME 470"]["odd_season"] == "fall", "rotation changed")
    # The drawing puts RHET in fall (even case) and the capstone in fall (odd case).
    # Take the first of two interchangeable anonymous technical elective placeholders.
    a, b, first, second = ((0, 1, "RHET105", "ME170") if group == "odd" else (6, 7, "ME470", "ME-TE"))
    ta, tb = (p["terms"][j] for j in (a, b))
    ia = next(i for i, s in enumerate(ta["items"]) if s["id"] == first)
    ib = next(i for i, s in enumerate(tb["items"]) if s["id"] == second)
    ta["items"][ia], tb["items"][ib] = tb["items"][ib], ta["items"][ia]
    for t in p["terms"]:
        t["variant_sum"] = [sum(i["credit"][j] for i in t["items"]) for j in range(2)]
        del t["display_sum"]
    return {**p, "derived_group": group, "source_note_rows": [notes[k]["n"] for k in ("RHET 105", "ME 470")]}


def verify(folder=RELEASE):
    require(digest((folder / "coverage.json").read_bytes().replace(b"\r\n", b"\n")) == SEAL,
            "new version requires review")
    record = read_json(folder / "coverage.json")
    require(record["files"] == seal(folder) and record["schema"] == VERSION, "snapshot mismatch")
    entries = read_rows(folder / "index.jsonl")
    require(scope(entries) == record["scope"], "index denominator")
    pages = load_paths(folder, historical=True)
    sources = read_rows(folder / "sources.jsonl")
    urls = {s["url"] for s in sources}
    require(len(urls) == len(sources) == len(pages) + 3 and
            urls == {INDEX, PHYSICS, PHYSICS_MAP, *(p["url"] for p in pages)}, "source coverage")
    for s in sources:
        date.fromisoformat(s["accessed"])
        require(re.fullmatch("[a-f0-9]{64}", s["sha256"]), "source digest")
    registry = directory()
    require(len({p["path_id"] for p in pages}) == len(pages), "path collision")
    require({p["index_row"] for p in pages if p["index_row"] is not None} ==
            {r["index_row"] for r in entries if r["status"] != "outside_map_host"}, "index links")
    for p in pages:
        require(p["url"] == ROOT + p["path_id"] and p["via"] in urls, "path lookup")
        require(all(p[k] == v for k, v in crosswalk(p, registry).items()), "directory crosswalk")
        require(len(p["terms"]) == len(SEMESTERS), "semester count")
        for j, t in enumerate(p["terms"]):
            require(t["year"] == j // 2 + 1 and t["season"] == ("fall", "spring")[j % 2], "term order")
            for i in t["items"]:
                require(("code" in i) != ("category" in i), "slot type")
                if "code" in i:
                    require(COURSE.fullmatch(i["code"]) and i["code"].replace(" ", "") == i["id"], "ID")
                lo, hi = i["credit"]
                require(0 <= lo <= hi and 2 * lo % 1 == 2 * hi % 1 == 0, "credit range")
                edges = edge_groups(i)
                require(set(edges["pre_only"] + edges["credit_or_concurrent"]) == set(i["pre"]) and
                        set(edges["co_only"] + edges["credit_or_concurrent"]) == set(i["co"]), "edges")
            require(t["display_sum"] == [sum(i["credit"][k] for i in t["items"]) for k in range(2)],
                    "credit subtotal")
        for note in p["notes"]:
            if "bundles" in note:
                require(not note.get("unmatched") and len(note["targets"]) == 1, "ambiguous substitution")
    report = summary(pages)
    require(record["summary"] == report and printed_comparison(pages) == record["secondary_check"], "report")
    return report


def progress_rows():
    record = read_json(RELEASE / "coverage.json")
    yield {"school_id": SCHOOL, "term": "mixed catalog years through 2025-26 and undated",
           "scenario_id": "grainger_maps", "run_id": VERSION, "evidence_type": "real_partial",
           "status": "reference_only", "coverage": {**record["scope"], **record["summary"]},
           "blocker": "mixed_catalog_versions_dependency_tokens_only_no_registration_or_demand",
           "artifact_path": "university/catalogs/pathways/grainger/data/coverage.json"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--check-pdf", type=Path)
    args = parser.parse_args()
    if args.check_pdf:
        require(digest(args.check_pdf.read_bytes()) == STATIC["sha256"], "secondary PDF changed")
    if args.out:
        build(args.cache, args.out, args.fetch)
    elif args.fetch:
        parser.error("--out required")
    print(packed(verify(args.out or RELEASE)))
