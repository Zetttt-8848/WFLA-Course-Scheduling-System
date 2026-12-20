"""Cross-check published planning examples against tentative 2026-27 UCLA engineering postings."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
import re
import time
from urllib.robotparser import RobotFileParser

from ...model import BASE, packed, read_json, write_json, write_rows, read_rows
from ...plans.collect import AGENT, candidates
from ...verify import require
from ..fetch import CACHE, fetch, file, load, read
from ..records import provenance, read_pages, seal, write_shards
from .parse import (HOST, INDEX, QUARTERS, TERMS, YEARS, check_total,
                    quarter_plan, targets, tentative, transfers)

SCHOOL = "ucla.edu"
RELEASE = BASE / "pathways/samueli/data"


def workbook(cache, u):
    return file(cache, u).with_suffix("").with_suffix(".xlsx")


def collect(cache):
    require(not cache.resolve().is_relative_to(BASE), "keep raw files outside release")
    fetch([INDEX], cache)
    items = targets(load(cache, INDEX))
    fetch([u for u in items if u.endswith((".html", "/"))], cache)
    host = "www.seasoasa.ucla.edu"
    robots = RobotFileParser()
    robots.parse(read(HOST + "robots.txt", host).decode().splitlines())
    for u, spec in items.items():
        target = workbook(cache, u)
        if spec["role"] != "transfer" or target.exists():
            continue
        require(u.startswith(HOST + "wp-content/uploads/seasoasa/Sample_") and robots.can_fetch(AGENT, u),
                "workbook URL not permitted")
        time.sleep(max(2, robots.crawl_delay(AGENT) or 0))
        body = read(u, host)
        require(body[:2] == b"PK", "expected an Office workbook")
        target.write_bytes(body)


def compare(pages):
    """One plan reference is comparable only when one course and one posting row are unambiguous."""
    by_code = defaultdict(list)
    for p in pages:
        if p["role"] == "tentative":
            for i, code, marks in p["rows"]:
                by_code[code].append((p["at"], i, marks))
    checks = []
    skipped = Counter()
    for p in pages:
        if p["role"] != "quarter_plan":
            continue
        for b in p["blocks"]:
            q = QUARTERS.index(b["quarter"])
            for row, _, codes, tags, refs in b["cells"]:
                if not codes:
                    skipped["no_explicit_code"] += 1
                elif len(codes) != 1 or {"choice", "slash"} & set(tags):
                    skipped["compound_or_choice"] += 1
                elif codes[0] not in by_code:
                    skipped["no_posting_match"] += 1
                elif len(by_code[codes[0]]) != 1:
                    skipped["multiple_postings"] += 1
                else:
                    origin, source_row, marks = by_code[codes[0]][0]
                    checks.append({"plan": p["at"], "year": b["year"], "row": row, "code": codes[0],
                                   "quarter_position": q + 1, "assumed_term": TERMS[q], "posting": origin,
                                   "source_row": source_row, "marker": marks[q]})
    return checks, dict(skipped)


def describe(origin, pages, files):
    plans = [p for p in pages if p["role"] == "quarter_plan"]
    terms = [b for p in plans for b in p["blocks"]]
    cells = [c for b in terms for c in b["cells"]]
    postings = [r for p in pages if p["role"] == "tentative" for r in p["rows"]]
    examples = [r for p in pages if p["role"] == "transfer" for r in p["tracks"]]
    checks, skipped = compare(pages)
    return {
        "schema": "samueli-1", "school_id": SCHOOL, "origin": origin, "offering_status": "tentative",
        "offering_cycle": "2026–27", "plan_path": "curric-24-25", "uniform_cohort": None,
        "method": "public_html_and_xlsx", "field": "index a[href], tr/td, et_pb_row (CS), Sheet1 transfer blocks",
        "directory_ids": len({p["program_id"] for p in pages if p.get("program_id")}),
        "roles": dict(Counter(p["role"] for p in pages)),
        "quarter_plan_ids": len({p["program_id"] for p in plans}),
        "plan_quarters": len(terms), "plan_cells": len(cells),
        "plan_code_mentions": sum(len(c[2]) for c in cells),
        "unit_interval_checks": dict(Counter(p["check"] for p in plans)),
        "transfer_examples": len(examples),
        "transfer_periods": sum(len(e["periods"]) for e in examples),
        "transfer_mentions": sum(bool(c[1]) for e in examples for b in e["periods"] for c in b["cells"]),
        "posting_rows": len(postings), "distinct_posting_codes": len({code for _, code, _ in postings}),
        "posting_cells": dict(Counter(v for _, _, vals in postings for v in vals)),
        "compared_cells": len(checks), "comparison_markers": dict(Counter(c["marker"] for c in checks)),
        "skipped_cells": skipped, "files": files,
    }


def program_ids():
    return {p["code"]: p["program_id"] for p in candidates(SCHOOL)}


def build(cache, folder, replay):
    require(not folder.exists() or not any(folder.iterdir()), "choose a fresh destination")
    existing = {}
    if replay:
        old = [read_json(RELEASE / "coverage.json")["origin"]] + read_pages(RELEASE)
        existing = {p["url"]: p for p in old}
    source = load(cache, INDEX)
    origin = provenance(INDEX, source, file(cache, INDEX), existing.get(INDEX))
    pages = []
    programs = program_ids()
    for u, target in targets(source).items():
        is_excel = target["role"] == "transfer"
        path = workbook(cache, u) if is_excel else file(cache, u)
        raw = path.read_bytes() if is_excel else load(cache, u)
        p = {**target, **provenance(u, raw, path, existing.get(u))}
        if is_excel:
            p.update(transfers(raw))
        elif target["role"] == "quarter_plan":
            p.update(quarter_plan(raw))
        else:
            p.update(tentative(raw, u))
        if "code" in p:
            p["program_id"] = programs[p["code"]]
        pages.append(p)
    folder.mkdir(exist_ok=True, parents=True)
    write_shards(folder, "pages", pages)
    write_rows(folder / "comparison.jsonl", compare(pages)[0])
    info = describe(origin, pages, seal(folder))
    write_json(folder / "coverage.json", info)
    if replay:
        require(info == read_json(RELEASE / "coverage.json"), "source changed")


def verify(folder=RELEASE):
    info = read_json(folder / "coverage.json")
    pages = read_pages(folder)
    origin = info["origin"]
    require(origin["url"] == INDEX and len(pages) == len({p["url"] for p in pages}), "wrong source")
    programs = program_ids()
    for p in pages + [origin]:
        require(p["url"].startswith(HOST) and re.fullmatch(r"[a-f0-9]{64}", p["sha256"]), "origin")
        date.fromisoformat(p["accessed"])
    require([p["at"] for p in pages] == sorted({p["at"] for p in pages}), "bad navigation order")
    for p in pages:
        if p["role"] == "tentative":
            for i, code, marks in p["rows"]:
                require(i > 0 and code and len(marks) == 3, "invalid posting")
            continue
        require(programs[p["code"]] == p["program_id"], "wrong program")
        if p["role"] == "quarter_plan":
            require([(b["year"], b["quarter"]) for b in p["blocks"]] ==
                    [(y, t) for y in YEARS for t in QUARTERS], "year or quarter missing")
            require(all(b["cells"] for b in p["blocks"]), "missing courses")
            require(check_total(p) == p["check"], "unit verification")
        else:
            require(p["role"] == "transfer", "invalid type")
            require([(r["variant"], r["with_summer"], len(r["periods"])) for r in p["tracks"]]
                    == [(1, False, 9), (1, True, 8), (2, False, 9)], "transfer variants")
    expected, skipped = compare(pages)
    require(read_rows(folder / "comparison.jsonl") == expected, "incorrect comparison witnesses")
    require(len(expected) + sum(skipped.values()) == info["plan_cells"], "comparison denominator")
    require(info == describe(origin, pages, seal(folder)), "published counts changed")
    return info


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cache", type=Path, default=CACHE)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--fetch", action="store_true")
    cli.add_argument("--replay", action="store_true")
    args = cli.parse_args()
    if (args.fetch or args.replay) and not args.out:
        cli.error("--out required")
    if args.fetch:
        collect(args.cache)
    if args.out:
        build(args.cache, args.out, args.replay)
    print(packed(verify(args.out or RELEASE)))


if __name__ == "__main__":
    main()
