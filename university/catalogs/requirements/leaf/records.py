"""Build and verify institution-specific curricular evidence. Offline checks are standard-library only."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path
import re
from urllib.parse import urlsplit

from .collect import ROOT, ALL, SAMPLES, candidates, location, path
from .tables import CODE, HEADER_NUMBER, parse
from ...model import BASE, digest, packed, read_json, read_rows, write_json, write_rows
from ...plans.records import SHARD_BYTES, shards
from ...verify import require

RELEASE = BASE / "requirements/leaf/programs"
VERSION = "ug-course-list-1"


def group_programs(school):
    by_url = defaultdict(list)
    for p in candidates(school):
        by_url[p["url"]].append(p["program_id"])
    return {k: sorted(v) for k, v in sorted(by_url.items())}


def extract(school, url, ids, root, old=None):
    row = {"url": url, "program_ids": ids, "accessed": None, "status": "not_observed",
           "sha256": None, "tables": [], "context": [], "issues": {}}
    if school in SAMPLES and SAMPLES[school] != url or old and old["status"] == "not_observed":
        return row
    f = location(path(root, school), url)
    if not f.is_file():
        require(not old, f"cache missing {url}")
        return row
    raw = f.read_bytes()
    row.update(parse(raw))
    row["sha256"] = digest(raw)
    row["accessed"] = old["accessed"] if old else datetime.fromtimestamp(f.stat().st_mtime).date().isoformat()
    row["status"] = ("different_edition" if row["issues"].get("edition_unverified") else
                     "tables" if row["tables"] else "context_only" if row["context"] else "no_matching_structure")
    return row


def describe(school, pages, files):
    tables = [t for p in pages for t in p["tables"]]
    rows = [r for t in tables for r in t["rows"]]
    groups = [g for t in tables for g in t["groups"]]
    contexts = [r for p in pages for block in p["context"] for r in block["rows"]]
    codes = [c for r in rows if r[1] == "code" for c in r[3]]
    statuses = Counter()
    observed = Counter()
    issues = Counter()
    for p in pages:
        statuses[p["status"]] += 1
        observed[p["status"]] += len(p["program_ids"])
        issues.update(p["issues"])
    return {
        "schema": VERSION, "school_id": school, "edition": "2026–27", "effective_entry_term": None,
        "method": "public_html", "field": "table.sc_courselist / tr / td, div.*textcontainer / p or li",
        "scope": "one_cs_example" if school in SAMPLES else "primary_program_links",
        "directory_entries": sum(observed.values()), "distinct_pages": len(pages),
        "observed_pages": len(pages) - statuses["not_observed"],
        "status_pages": dict(statuses), "status_entries": dict(observed),
        "tables": len(tables), "table_rows": len(rows), "table_tabs": dict(Counter(t["tab"] or "unknown" for t in tables)),
        "with_subject_rows": sum(any(r[1] == "code" and r[3] for t in p["tables"] for r in t["rows"]) for p in pages),
        "named_occurrences": len(codes), "distinct_course_labels": len(set(codes)),
        "markers": dict(Counter(r[2] for r in rows if r[2])),
        "credit_fields": sum(r[4] not in (None, "unparsed") for r in rows),
        "totals": sum(r[1] == "total" for r in rows),
        "or_groups": sum(g[0] == "or" for g in groups),
        "simple_or_groups": sum(g[0] == "or" and g[3] for g in groups),
        "quantity_groups": sum(g[0] == "menu" for g in groups),
        "simple_quantity_groups": sum(g[0] == "menu" and g[3] for g in groups),
        "context_rows": len(contexts), "context_mentions": sum(len(r[2]) for r in contexts),
        "tracking_rows_with_term": sum(bool(r[1]) for r in contexts),
        "gpa_mentions": sum(bool(r[6]) for r in contexts),
        "issues": dict(issues), "files": files,
    }


def normalized(file):
    return file.read_bytes().replace(b"\r\n", b"\n")


def partition(out, school, rows):
    files = []
    for i, chunk in enumerate(shards(rows), 1):
        file = out / (school + f"-{i:02d}.jsonl")
        require(not file.exists(), "do not overwrite release files")
        write_rows(file, chunk)
        files.append({"file": file.name, "sha256": digest(normalized(file))})
    return files


def read_school(school, folder=RELEASE):
    for part in sorted(folder.glob(school + "-*.jsonl")):
        yield from read_rows(part)


def build_one(school, root, out, replay):
    previous = {p["url"]: p for p in read_school(school)} if replay else {}
    pages = [extract(school, url, ids, root, previous.get(url)) for url, ids in group_programs(school).items()]
    return describe(school, pages, partition(out, school, pages))


def verify_files(data, folder):
    school = data["school_id"]
    for i, part in enumerate(data["files"], 1):
        require(part["file"] == school + f"-{i:02d}.jsonl", "invalid shard name")
        raw = normalized(folder / part["file"])
        require(len(raw) <= SHARD_BYTES and digest(raw) == part["sha256"], "invalid shard")
    require({p["file"] for p in data["files"]} == {p.name for p in folder.glob(school + "-*.jsonl")},
            "untracked shard")


def verify_row(p, school):
    require(urlsplit(p["url"]).hostname == ALL[school], "unexpected host")
    if p["status"] == "not_observed":
        require(not (p["sha256"] or p["accessed"] or p["tables"] or p["context"] or p["issues"]),
                "invented observations")
        return
    require(re.fullmatch(r"[a-f0-9]{64}", p["sha256"]), "invalid provenance")
    date.fromisoformat(p["accessed"])
    for index, t in enumerate(p["tables"], 1):
        require(t["table"] == index, "table numbering")
        by_row = {r[0]: r for r in t["rows"]}
        require(len(by_row) == len(t["rows"]) and list(by_row) == sorted(by_row), "duplicate or unordered row")
        for n, kind, marker, codes, credit, flags, quantity in t["rows"]:
            require(n > 0 and kind in {"code", "text", "heading", "subheading", "total"}, "bad row type")
            require(all(CODE.fullmatch(c) for c in codes), "invalid course code")
            if marker == "single":
                require(len(codes) == 1, "not a single code")
            if marker in {"all", "any", "slash", "sequence"}:
                require(len(codes) > 1, "not a group")
            if quantity:
                require(quantity[3] in {"min", "max", "range", "number"}, "quantity bound")
        for relation, at, options, simple in t["groups"]:
            require(at in by_row and relation in {"or", "menu"} and options, "unresolved menu")
            require(all(n in by_row for n in options), "missing menu row")
            if relation == "or":
                require(len(options) >= 2 and at == options[0] and
                        all("or_previous" in by_row[n][5] for n in options[1:]), "missing OR flag")
            else:
                require(by_row[at][6] and all("indent" in by_row[n][5] for n in options), "unbounded menu")
            if simple:
                require(all(by_row[n][2] in {"single", "all"} for n in options), "unclear course bundle")
    for block in p["context"]:
        for n, epoch, codes, flags, quantity, grade, gpa, period in block["rows"]:
            require(n > 0 and all(CODE.fullmatch(c) for c in codes), "untraceable context code")
            if epoch:
                require(block["tab"] == "criticaltrackingtextcontainer" and HEADER_NUMBER.fullmatch(epoch),
                        "undocumented checkpoint")


def verify(folder=RELEASE):
    coverage = read_json(folder / "coverage.json")
    require([d["school_id"] for d in coverage] == sorted(ALL), "incomplete campus coverage")
    for d in coverage:
        school = d["school_id"]
        verify_files(d, folder)
        pages = list(read_school(school, folder))
        by_url = group_programs(school)
        require(list(by_url) == [p["url"] for p in pages], "directory links differ")
        for p in pages:
            require(p["program_ids"] == by_url[p["url"]], "incorrect program links")
            verify_row(p, school)
        require(describe(school, pages, d["files"]) == d, "changed coverage")
    return {k: sum(x[k] for x in coverage) for k in
            ("directory_entries", "distinct_pages", "observed_pages", "tables", "with_subject_rows",
             "named_occurrences", "or_groups", "simple_or_groups", "quantity_groups", "simple_quantity_groups",
             "tracking_rows_with_term")}


def main():
    option = argparse.ArgumentParser(description=__doc__)
    option.add_argument("--cache", type=Path, default=ROOT)
    option.add_argument("--out", type=Path)
    option.add_argument("--replay", action="store_true")
    option.add_argument("--program", help="show the chart page containing this directory program_id")
    args = option.parse_args()
    if args.out:
        require(not args.out.exists() or not any(args.out.iterdir()), "output folder must be empty")
        args.out.mkdir(parents=True, exist_ok=True)
        summary = []
        for k in sorted(ALL):
            data = build_one(k, args.cache, args.out, args.replay)
            print(k, data["observed_pages"], "/", data["distinct_pages"], "pages", flush=True)
            summary.append(data)
        write_json(args.out / "coverage.json", summary)
        if args.replay:
            require(summary == read_json(RELEASE / "coverage.json"), "different source or normalized data")
    elif args.replay:
        option.error("--replay needs --out")
    folder = args.out or RELEASE
    metrics = verify(folder)
    if args.program:
        school = args.program.split("/")[0]
        require(school in ALL, "unavailable campus")
        result = [p for p in read_school(school, folder) if args.program in p["program_ids"]]
        require(len(result) == 1, "unknown or ambiguous program ID")
        print(packed(result[0]))
    else:
        print(packed(metrics))


if __name__ == "__main__":
    main()
