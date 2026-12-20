"""Independent undergraduate catalog paths, admissions crosswalks and arithmetic checks."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from pathlib import Path
import re
from urllib.parse import urlsplit

from ...model import BASE, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import candidates
from ...plans.parse import reconcile
from ...requirements.leaf.tables import CODE
from ...verify import require
from ..fetch import CACHE, file, load
from ..records import provenance, read_pages, seal, write_shards
from .directory import CMU, GA, INDEX, UT, basic_join, catalog, join
from .parse import CMU_NUMBER, hour_checks, parse

RELEASE = BASE / "pathways/branches/data"
VERSION = "branch-evidence-1"


def link(school, index, meta, programs):
    if meta["kind"] == "option_link":
        parent = index[meta["parent"]]
        require(parent["kind"] == "bachelor", "invalid program parent")
        ids = basic_join(school, parent["label"], programs)
        require(len(ids) == 1, "ambiguous program parent")
        meta = {**meta, "parent_program_ids": ids}
    return join(school, meta, programs)


def crosswalk(programs, pages):
    return [{"program_id": p["program_id"], "unit_ids": p["unit_ids"],
             "evidence": [r["url"] for r in pages if p["program_id"] in r["program_ids"]]}
            for p in programs]


def describe(school, origin, pages, links, files):
    grids = [g for p in pages for g in p["plans"]]
    periods = [b for g in grids for b in g["periods"]]
    cells = [c for b in periods for c in b["cells"]]
    tables = [t for p in pages for t in p["tables"]]
    groups = [g for t in tables for g in t["groups"]]
    rows = [r for t in tables for r in t["rows"]]
    contexts = [r for p in pages for b in p["context"] for r in b["rows"]]
    by_page = {p["url"]: p for p in pages}
    def matched(predicate):
        return sum(any(predicate(by_page[u]) for u in lk["evidence"]) for lk in links)
    def named(p):
        return any(r[3] for t in p["tables"] for r in t["rows"])
    return {
        "schema": VERSION, "school_id": school, "catalog": origin, "method": "public_html",
        "edition": "2026–27", "undergraduate_catalog": "2026–28" if school == UT else "2026–27",
        "entry_cohort": None, "term": None,
        "index_filter": {GA: "#bachelorstextcontainer & child /programs/ links",
                         UT: "#textcontainer /undergraduate/programs/ links with (B[A-Z]",
                         CMU: "school/college or intercollege program links with , B. / Additional Major / concentration"}[school],
        "fields": "sc_courselist, sc_plangrid, a.code, context markers in textcontainer, h2 hours (UT), breadcrumbs (CMU)",
        "listing_links": sum(len(r["source"].get("via", [1])) for r in pages),
        "unique_pages": len(pages),
        "page_kinds": dict(Counter(r["source"]["kind"] for r in pages)),
        "page_joins": dict(Counter(r["join"] for r in pages)),
        "pages_linked_to_multiple_entries": sum(len(r["program_ids"]) > 1 for r in pages),
        "distinct_navigation_urls": len({u for p in pages for _, u in p.get("navigation", [])}),
        "directory_entries": len(links),
        "entries_linked": sum(bool(lk["evidence"]) for lk in links),
        "entries_with_named_table": matched(named),
        "entries_with_grid": matched(lambda p: p["plans"]),
        "entries_with_grid_code": matched(lambda p: any(
            c[4] for g in p["plans"] for b in g["periods"] for c in b["cells"])),
        "pages_with_named_table": sum(named(p) for p in pages),
        "pages_with_grid": sum(bool(p["plans"]) for p in pages),
        "tables": len(tables), "table_rows": len(rows), "code_occurrences": sum(len(r[3]) for r in rows),
        "row_types": dict(Counter(r[1] for r in rows)),
        "simple_or": sum(g[0] == "or" and g[3] for g in groups),
        "simple_menu": sum(g[0] == "menu" and g[3] for g in groups),
        "unresolved_groups": sum(not g[3] for g in groups),
        "context_rows": len(contexts), "context_mentions": sum(len(c[2]) for c in contexts),
        "grids": len(grids), "periods": len(periods), "cells": len(cells),
        "year_and_term": sum(bool(p["year"] and p["term"]) for p in periods),
        "years": dict(Counter(p["year"] for p in periods if p["year"])),
        "grid_occurrences": sum(len(c[4]) for c in cells),
        "subtotal_checks": dict(Counter(b["check"] for b in periods)),
        "total_checks": dict(Counter(g["check"] for g in grids)),
        "header_to_grid_checks": dict(Counter(c for p in pages for c in p.get("hours_checks", []))),
        "issues": dict(sum((Counter(p["issues"]) for p in pages), Counter())), "files": files,
    }


def build(school, cache, out, replay, refresh=False):
    require(not out.exists() or not any(out.iterdir()), "empty output directory required")
    index = catalog(school, cache, refresh)
    prior = {}
    old = None
    if replay:
        old = read_json(RELEASE / school / "coverage.json")
        prior = {r["url"]: r for r in read_pages(RELEASE / school)}
    url = INDEX[school]
    origin = provenance(url, load(cache, url), file(cache, url), old and old["catalog"])
    pages = []
    programs = candidates(school)
    for u, meta in sorted(index.items()):
        raw = load(cache, u)
        mode, ids = link(school, index, meta, programs)
        pages.append({**provenance(u, raw, file(cache, u), prior.get(u)), "source": meta,
                      "join": mode, "program_ids": ids, "status": "public_html", **parse(school, raw)})
    links = crosswalk(programs, pages)
    out.mkdir(parents=True, exist_ok=True)
    write_shards(out, "pages", pages)
    write_rows(out / "links.jsonl", links)
    coverage = describe(school, origin, pages, links, seal(out))
    write_json(out / "coverage.json", coverage)
    if replay:
        require(coverage == old, "different catalog snapshot or extraction")


def validate_source(school, page):
    u = urlsplit(page["url"])
    require(u.hostname == urlsplit(INDEX[school]).hostname and u.scheme == "https", "catalog origin")
    require(re.fullmatch("[0-9a-f]{64}", page["sha256"]), "invalid fingerprint")
    date.fromisoformat(page["accessed"])


def validate(school, p):
    validate_source(school, p)
    require(p["status"] == "public_html", "unknown access state")
    pattern = CMU_NUMBER if school == CMU else CODE
    for i, t in enumerate(p["tables"], 1):
        require(t["table"] == i, "bad table index")
        by_id = {r[0]: r for r in t["rows"]}
        require(len(by_id) == len(t["rows"]) and list(by_id) == sorted(by_id), "invalid row order")
        for r in by_id.values():
            require(r[0] > 0 and all(pattern.fullmatch(c) for c in r[3]), "unrecognized row or code")
        for kind, head, rows, simple in t["groups"]:
            require(kind in {"or", "menu"} and rows and head in by_id, "bad group")
            require(rows == sorted(set(rows)) and by_id.keys() >= set(rows), "bad group members")
            signs = "indent" if kind == "menu" else "or_previous"
            require(all(signs in by_id[r][5] for r in (rows if kind == "menu" else rows[1:])), "marker")
            if simple:
                require(all(by_id[r][2] in {"single", "all"} and by_id[r][3] for r in rows), "unclear option")
    for section in p["context"]:
        require(all(pattern.fullmatch(c) for r in section["rows"] for c in r[2]), "unknown context code")
    for i, g in enumerate(p["plans"], 1):
        require(g["table"] == i and g["periods"], "plan index")
        require(g["check"] == reconcile(g["total"], [b["subtotal"] for b in g["periods"]]), "plan total")
        locations = set()
        for b in g["periods"]:
            require(b["year"] and b["term"], "missing year or term")
            cells = b["cells"]
            optional = [j for j, c in enumerate(cells) if "optional" in c[5]]
            require(b["check"] == reconcile(b["subtotal"], [c[2] for c in cells], optional), "term subtotal")
            for row, col, hours, relation, codes, flags in cells:
                require(min(row, col) > 0 and (row, col) not in locations, "invalid cell")
                locations.add((row, col))
                require(all(pattern.fullmatch(c) for c in codes), "unknown plan code")
    if school == UT:
        require(hour_checks(p["required_hours"], p["plans"]) == p["hours_checks"], "header hours")
    if school == CMU:
        for label, u in p["navigation"]:
            require(label and u.startswith("https://coursecatalog.web.cmu.edu/"), "external navigation")


def verify(school, folder):
    coverage = read_json(folder / "coverage.json")
    require(seal(folder) == coverage["files"], "file fingerprint mismatch")
    origin = coverage["catalog"]
    validate_source(school, origin)
    require(origin["url"] == INDEX[school], "wrong index")
    pages = read_pages(folder)
    programs = candidates(school)
    index = {r["url"]: r["source"] for r in pages}
    require([r["url"] for r in pages] == sorted(index), "duplicate or unsorted URL")
    positions = set()
    for r in pages:
        validate(school, r)
        require(link(school, index, r["source"], programs) == (r["join"], r["program_ids"]), "join mismatch")
        m = r["source"]
        refs = m["via"] if "via" in m else [[m["at"], m["label"]]]
        for n, label in refs:
            pos = m.get("parent", origin["url"]), n
            require(n > 0 and label and pos not in positions, "duplicated or invalid source position")
            positions.add(pos)
    links = read_rows(folder / "links.jsonl")
    require(links == crosswalk(programs, pages), "crosswalk mismatch")
    require(coverage == describe(school, origin, pages, links, seal(folder)), "incorrect totals")
    return {k: v for k, v in coverage.items() if isinstance(v, int) or k in
            {"school_id", "subtotal_checks", "total_checks", "header_to_grid_checks"}}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--school", choices=sorted(INDEX), action="append")
    cli.add_argument("--cache", type=Path, default=CACHE)
    cli.add_argument("--fetch", action="store_true")
    cli.add_argument("--out", type=Path)
    cli.add_argument("--replay", action="store_true")
    args = cli.parse_args()
    if not args.out and (args.fetch or args.replay):
        cli.error("--fetch and --replay require --out")
    for school in sorted(set(args.school or INDEX)):
        folder = (args.out or RELEASE) / school
        if args.out:
            build(school, args.cache, folder, args.replay, args.fetch)
        print(packed(verify(school, folder)))


if __name__ == "__main__":
    main()
