"""Machine-readable observations from degree-plan grids. Offline validation has no web dependencies."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date, datetime
from pathlib import Path
import re

from .collect import CACHE, TARGETS, SAMPLES, candidates
from .parse import LABEL, parse, reconcile
from ..model import BASE, digest, packed, read_json, read_rows, write_json, write_rows
from ..verify import require


RELEASE = BASE / "plans"
VERSION = "courseleaf-grid-1"
MARKERS = {"uncoded", "one", "or_marker", "and_marker", "review"}
SHARD_BYTES = 480_000


def page_record(program, cache=CACHE, replay=None):
    school, url = program["school_id"], program["url"]
    path = cache / school / (digest(url.encode()) + ".html")
    result = dict(program_id=program["program_id"], school_id=school, url=url,
                  accessed=None, sha256=None, status="not_observed", plans=[])
    if school in SAMPLES and url != SAMPLES[school]:
        return result
    if replay and replay["status"] == "not_observed":
        return result
    if not path.is_file():
        if replay:
            raise FileNotFoundError(path)
        return result
    raw = path.read_bytes()
    if not re.search(r"2026(?:-|–|—|&ndash;|&#x2013;|&#8211;)(20)?27", raw.decode("utf-8")):
        raise ValueError(f"missing 2026–27 catalog marker; review edition for {url}")
    result["sha256"] = digest(raw)
    if replay:
        require(replay["sha256"] == result["sha256"], "raw HTML changed")
    result["accessed"] = replay["accessed"] if replay else datetime.fromtimestamp(path.stat().st_mtime).date().isoformat()
    result["plans"] = parse(raw, school)
    result["status"] = "plan_grid" if result["plans"] else "no_matching_table"
    return result


def describe(school, observations, files):
    tables = [p for record in observations for p in record["plans"]]
    periods = [block for p in tables for block in p["periods"]]
    cells = [row for block in periods for row in block["cells"]]
    codes = [c for row in cells for c in row[4]]
    return {
        "school_id": school, "schema": VERSION, "edition": "2026–27",
        "scope": "single_cs_example" if school in SAMPLES else "directory_primary_links",
        "method": "public_html", "field": "table.sc_plangrid / tr / td.codecol, td.hourscol, a.code",
        "directory_entries": len(observations),
        "inspected": sum(x["status"] != "not_observed" for x in observations),
        "not_observed": sum(x["status"] == "not_observed" for x in observations),
        "no_matching_table": sum(x["status"] == "no_matching_table" for x in observations),
        "with_plan": sum(x["status"] == "plan_grid" for x in observations),
        "with_linked_code": sum(any(cell[4] for t in x["plans"] for b in t["periods"]
                                    for cell in b["cells"]) for x in observations),
        "tables": len(tables),
        "period_blocks": len(periods), "year_and_term": sum(bool(b["year"] and b["term"]) for b in periods),
        "year_only": sum(bool(b["year"] and not b["term"]) for b in periods),
        "term_only": sum(bool(b["term"] and not b["year"]) for b in periods),
        "cells": len(cells), "linked_codes": len(codes), "distinct_codes": len(set(codes)),
        "markers": dict(sorted(Counter(row[3] for row in cells).items())),
        "flags": dict(sorted(Counter(flag for cell in cells for flag in cell[5]).items())),
        "subtotal_checks": dict(sorted(Counter(block["check"] for block in periods).items())),
        "total_checks": dict(sorted(Counter(t["check"] for t in tables).items())),
        "issues": dict(sorted(sum((Counter(p["issues"]) for p in tables), Counter()).items())),
        "files": files,
    }


def shards(records):
    chunk = []
    size = 0
    for r in records:
        n = len(packed(r).encode()) + 1
        if chunk and n + size > SHARD_BYTES:
            yield chunk
            chunk = []
            size = 0
        if n > SHARD_BYTES:
            raise ValueError(f"one program exceeds shard size {r['program_id']}")
        chunk.append(r)
        size += n
    if chunk:
        yield chunk


def read_school(school, folder=RELEASE):
    summary = next(s for s in read_json(folder / "coverage.json") if s["school_id"] == school)
    for item in summary["files"]:
        yield from read_rows(folder / item["file"])


def build(cache, out, replay=False):
    out.mkdir(parents=True, exist_ok=True)
    coverage = []
    for school in TARGETS:
        previous = {r["program_id"]: r for r in read_school(school)} if replay else {}
        pages = [page_record(p, cache, previous.get(p["program_id"])) for p in candidates(school)]
        files = []
        for i, chunk in enumerate(shards(pages), start=1):
            path = out / f"{school}-{i:02d}.jsonl"
            write_rows(path, chunk)
            files.append({"file": path.name, "sha256": digest(path.read_bytes())})
        coverage.append(describe(school, pages, files))
    write_json(out / "coverage.json", coverage)
    if replay:
        require(coverage == read_json(RELEASE / "coverage.json"), "mismatch in normalized plan grids")


def validate_record(row, candidate):
    require(all(row[k] == candidate[k] for k in ("school_id", "program_id", "url")), "broken program join")
    if row["status"] == "not_observed":
        require(not row["plans"] and row["sha256"] is None and row["accessed"] is None, "phantom observation")
        return
    date.fromisoformat(row["accessed"])
    require(re.fullmatch(r"[0-9a-f]{64}", row["sha256"]), "missing page hash")
    require(row["status"] == ("plan_grid" if row["plans"] else "no_matching_table"), "incorrect plan status")
    for ordinal, t in enumerate(row["plans"], 1):
        require(ordinal == t["table"] and t["periods"], "unreadable grid")
        require(t["check"] == reconcile(t["total"], [b["subtotal"] for b in t["periods"]]),
                "incorrect total check")
        seen = set()
        for b in t["periods"]:
            require((b["year"] or b["term"]) and b["cells"], "undated grid cell")
            optional = [i for i, cell in enumerate(b["cells"]) if "optional" in cell[5]]
            require(b["check"] == reconcile(b["subtotal"], [cell[2] for cell in b["cells"]], optional),
                    "incorrect subtotal check")
            for ri, col, credit, relation, codes, flags in b["cells"]:
                require(set(flags) <= {"footnote", "optional", "recommended", "choice", "general", "elective"},
                        "invalid context flag")
                require(ri > 0 and col > 0 and (ri, col) not in seen, "repeated cell")
                seen.add((ri, col))
                require(relation in MARKERS, "unrecognized marker")
                require(all(LABEL.fullmatch(c) for c in codes), "invalid course identifier")
                require(credit is None or (isinstance(credit, str) and len(credit) <= 30), "invalid credit")
                if relation != "review":
                    expected = "uncoded" if not codes else "one" if len(codes) == 1 else "multi"
                    require(relation == expected or expected == "multi" and relation in {"or_marker", "and_marker"},
                            "marker and code count differ")


def verify(folder=RELEASE):
    coverage = read_json(folder / "coverage.json")
    require([s["school_id"] for s in coverage] == list(TARGETS), "school coverage changed")
    files = set()
    for summary in coverage:
        school = summary["school_id"]
        for part in summary["files"]:
            name = part["file"]
            require(re.fullmatch(re.escape(school) + r"-\d{2}\.jsonl", name) and name not in files,
                    "invalid school shard")
            files.add(name)
            data = (folder / name).read_bytes().replace(b"\r\n", b"\n")
            require(digest(data) == part["sha256"] and len(data) <= SHARD_BYTES, "invalid shard digest or size")
        rows = list(read_school(school, folder))
        entries = candidates(school)
        require(len(rows) == len(entries), "incomplete program coverage")
        for r, item in zip(rows, entries):
            validate_record(r, item)
        require(summary == describe(school, rows, summary["files"]), "incorrect coverage counts")
    require(files == {f.name for f in folder.glob("*.jsonl")}, "stale shards")
    return {k: sum(s[k] for s in coverage) for k in (
        "directory_entries", "inspected", "not_observed", "no_matching_table", "with_plan",
        "with_linked_code", "tables", "year_only", "term_only", "year_and_term", "cells", "linked_codes")}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cache", type=Path, default=CACHE)
    cli.add_argument("--out", type=Path, help="extract local pages into an empty candidate folder")
    cli.add_argument("--replay", action="store_true", help="require raw and normalized digests to match")
    args = cli.parse_args()
    if args.out:
        if args.out.resolve().is_relative_to(BASE) or (args.out.is_dir() and any(args.out.iterdir())):
            cli.error("choose a fresh candidate path under tmp/")
        build(args.cache, args.out, args.replay)
    elif args.replay:
        cli.error("--replay requires --out")
    print(packed(verify(args.out or RELEASE)))


if __name__ == "__main__":
    main()
