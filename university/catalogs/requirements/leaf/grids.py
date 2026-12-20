"""Supplemental published plan grids, including dotted Johns Hopkins course identifiers."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from .collect import ROOT, ADDITIONAL, path, location
from .records import partition, read_school, verify_files
from .tables import CODE, linked, tab
from ...model import BASE, digest, packed, read_json, write_json
from ...plans.parse import columns, plan_grid, reconcile
from ...verify import require

RELEASE = BASE / "requirements/leaf/grids"


def extract(raw):
    from lxml import html
    if b"sc_plangrid" not in raw:
        return []
    doc = html.fromstring(raw.decode("utf-8"))
    grids = []
    for i, t in enumerate(doc.xpath('//table[@class="sc_plangrid"]'), 1):
        plan = plan_grid(t, i, tab(t))
        trs = t.xpath(".//tr")
        for b in plan["periods"]:
            for cell in b["cells"]:
                if cell[3] != "review":
                    continue
                node = dict(columns(trs[cell[0] - 1].xpath("./td")))[cell[1] - 1]
                numbers, anchors = linked(node, Counter())
                if len(numbers) == len(anchors) == 1:
                    cell[3] = "one"
                cell[4] = numbers
        grids.append(plan)
    return grids


def describe(school, pages, all_pages, files):
    grids = [g for r in pages for g in r["plans"]]
    periods = [b for g in grids for b in g["periods"]]
    cells = [c for b in periods for c in b["cells"]]
    return {"school_id": school, "schema": "ug-plan-supplement-1", "edition": "2026–27",
            "field": "table.sc_plangrid / tr / td.codecol, td.hourscol, a.code",
            "scope": "observed_primary_links", "method": "public_html", "pages_checked": len(all_pages),
            "pages_with_grid": len(pages), "grids": len(grids), "periods": len(periods),
            "year_and_term": sum(bool(b["year"] and b["term"]) for b in periods),
            "term_only": sum(bool(not b["year"] and b["term"]) for b in periods),
            "native_year_labels": dict(Counter(b["year"] for b in periods if b["year"])),
            "cells": len(cells), "linked_occurrences": sum(len(c[4]) for c in cells),
            "markers": dict(Counter(c[3] for c in cells)),
            "subtotal_checks": dict(Counter(b["check"] for b in periods)),
            "total_checks": dict(Counter(g["check"] for g in grids)), "files": files}


def observed(school):
    return [r for r in read_school(school) if r["status"] not in {"not_observed", "different_edition"}]


def build(root, out):
    require(not out.exists() or not any(out.iterdir()), "output folder must be empty")
    out.mkdir(parents=True, exist_ok=True)
    summary = []
    for school in sorted(ADDITIONAL):
        pages = []
        all_pages = observed(school)
        for origin in all_pages:
            raw = location(path(root, school), origin["url"]).read_bytes()
            require(digest(raw) == origin["sha256"], "rebuild degree evidence first")
            if grids := extract(raw):
                pages.append({"plans": grids, **{k: origin[k] for k in ("url", "program_ids", "sha256", "accessed")}})
        summary.append(describe(school, pages, all_pages, partition(out, school, pages)))
    write_json(out / "coverage.json", summary)


def verify(folder=RELEASE):
    summary = read_json(folder / "coverage.json")
    require([d["school_id"] for d in summary] == sorted(ADDITIONAL), "missing campus")
    for d in summary:
        school = d["school_id"]
        verify_files(d, folder)
        pages = list(read_school(school, folder))
        links = {p["url"]: p for p in observed(school)}
        require(len(pages) == len({p["url"] for p in pages}), "duplicate page")
        for p in pages:
            origin = links[p["url"]]
            require(all(p[k] == origin[k] for k in ("program_ids", "sha256", "accessed")), "source mismatch")
            for i, grid in enumerate(p["plans"], 1):
                periods = grid["periods"]
                require(i == grid["table"] and periods, "invalid grid")
                require(reconcile(grid["total"], [b["subtotal"] for b in periods]) == grid["check"],
                        "incorrect total")
                positions = set()
                for b in periods:
                    require(b["year"] or b["term"], "undated plan")
                    cells = b["cells"]
                    optional = [j for j, c in enumerate(cells) if "optional" in c[5]]
                    require(b["check"] == reconcile(b["subtotal"], [c[2] for c in cells], optional),
                            "incorrect subtotal")
                    for row, col, credit, marker, codes, flags in cells:
                        require(row > 0 and col > 0 and (row, col) not in positions, "invalid location")
                        positions.add((row, col))
                        require(all(CODE.fullmatch(c) for c in codes), "unrecognized subject code")
        require(describe(school, pages, links, d["files"]) == d, "grid coverage mismatch")
    return {k: sum(d[k] for d in summary) for k in
            ("pages_checked", "pages_with_grid", "grids", "year_and_term", "term_only", "linked_occurrences")}


def main():
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("--cache", type=Path, default=ROOT)
    cmd.add_argument("--out", type=Path)
    cmd.add_argument("--replay", action="store_true")
    args = cmd.parse_args()
    if args.out:
        build(args.cache, args.out)
        if args.replay:
            require(read_json(args.out / "coverage.json") == read_json(RELEASE / "coverage.json"),
                    "changed normalized grid")
    elif args.replay:
        cmd.error("--replay needs --out")
    print(packed(verify(args.out or RELEASE)))


if __name__ == "__main__":
    main()
