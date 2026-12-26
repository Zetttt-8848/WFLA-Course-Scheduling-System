"""Official Dornsife samples. Verify offline or rebuild from the public advising index."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
import re
from urllib.parse import urlsplit

from ...model import BASE, digest, packed, read_json, read_rows, write_json, write_rows
from ...verify import require
from ..fetch import CACHE, file, load
from ..records import seal
from . import cells, derive, grid
from .collect import HOST, INDEX, chart_path, collect, listing
from .derive import SCHOOL, directory, target

RELEASE = BASE / "pathways/dornsife/data"
VERSION = "usc-dornsife-chart-2026-12-v1"
LATEST = "2026-2027"
SEAL = "5f6c595fb282b8e6c647a8c28acb5f60f5aa79343740ef81a3db86bed92673d4"


def years(path, *, omit_general=False):
    return {t["year"] for t in path["terms"] for i in t["items"] for v in i["labels"]
            if not omit_general or v.split()[0] not in ("WRIT", "GESM")}


def codes(path):
    return sorted({label for t in path["terms"] for i in t["items"] for label in i["labels"]})


def listed(path):
    return len(codes(path)) >= 2


def repeated_positions(path):
    """Single-code repeats for inspection. Some are intentional or alternative placements."""
    positions = {}
    for col, t in enumerate(path["terms"], 1):
        for i in t["items"]:
            if i["kind"] == "course":
                positions.setdefault(i["labels"][0], []).append([col, i["row"]])
    return {k: v for k, v in positions.items() if len(v) > 1}


def stats(paths):
    current = [p for p in paths if p["edition"] == LATEST]
    blocks = [t for p in paths for t in p["terms"]]
    items = [i for t in blocks for i in t["items"]]
    current_items = [i for p in current for t in p["terms"] for i in t["items"]]
    idx = lambda rows: len({p["program_id"] for p in rows})
    return {"directory": len(directory()), "chart_pdfs": len({p["ref"] for p in paths}),
            "program_ids": idx(paths), "paths": len(paths),
            "editions": dict(Counter(p["edition"] for p in paths)),
            "named_ids": idx(p for p in paths if listed(p)),
            "coded_ids": idx(p for p in paths if years(p)),
            "four_year_ids": idx(p for p in paths if len(years(p)) == 4),
            "four_year_ids_without_writ_gesm": idx(p for p in paths if len(years(p, omit_general=True)) == 4),
            "terms": len(blocks), "rows": len(items), "coded_rows": sum(bool(i["labels"]) for i in items),
            "labels": len({s for i in items for s in i["labels"]}),
            "item_types": dict(Counter(i["kind"] for i in items)),
            "explicit_unit_rows": sum("units" in i for i in items),
            "season_or_option_note": sum(bool(i.get("season_note") or i.get("by_option")) for i in items),
            "year_parity_rows": sum("parity" in i for i in items),
            "special_session_rows": sum("special_session" in i for i in items),
            "paths_with_footnote_rules": sum(bool(p["notes"]) for p in paths),
            "paths_with_review": sum(bool(p["review"]) for p in paths),
            "review_counts": dict(Counter(s for p in paths for row in p["review"] for s in row["issues"])),
            "latest": {"edition": LATEST, "paths": len(current), "program_ids": idx(current),
                       "paths_without_detected_warnings": sum(not p["review"] for p in current),
                       "four_year_ids": idx(p for p in current if len(years(p)) == 4),
                       "rows": len(current_items), "coded_rows": sum(bool(i["labels"]) for i in current_items),
                       "labels": len({s for i in current_items for s in i["labels"]})},
            "modeled_programs": None, "tested_programs": None}


def build(cache, folder, refresh=False):
    import pymupdf
    require(not folder.exists(), "choose a new directory")
    if refresh:
        collect(cache)
    prior = {s["ref"]: s for s in read_rows(RELEASE / "sources.jsonl")} if RELEASE.exists() else {}
    entries = directory()
    paths, refs = [], []

    def add(i, u, path, raw, **more):
        observed = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).date().isoformat()
        s = {"ref": i, "url": u, "sha256": digest(raw), "accessed": prior.get(i, {}).get("accessed", observed),
             **more}
        require(not prior or s == prior.get(i), f"source changed, review {i}")
        refs.append(s)
        return s

    add(0, INDEX, file(cache, INDEX), load(cache, INDEX))
    for i, (name, u) in listing(cache).items():
        pg = target(i, name, entries)
        path = chart_path(cache, u)
        with pymupdf.open(path) as doc:
            s = add(i, u, path, path.read_bytes(), listing=name, program_id=pg["program_id"], pages=len(doc))
            for j, page in enumerate(doc, 1):
                paths.append(derive.make_path(i, j, page, s, pg))
    folder.mkdir(parents=True)
    write_rows(folder / "paths.jsonl", paths)
    write_rows(folder / "sources.jsonl", refs)
    write_json(folder / "coverage.json", {"school_id": SCHOOL, "schema": VERSION, "edition": "mixed_editions",
                                        "summary": stats(paths), "files": seal(folder)})


def load_paths(folder=RELEASE):
    return read_rows(folder / "paths.jsonl")


def term_options(year, season="Fall", *, program_id=None, edition=LATEST, start_year=None,
                 include_review=False, folder=RELEASE):
    """Chart positions only. Exclude Maymester and audited warnings by default.

    start_year is the optional calendar year of a Fall entry. Only use it to
    constrain explicit conditions, not to infer a program's eligibility or catalog.
    """
    require(type(year) is int and year in range(1, 5) and season in grid.SEASONS, "bad academic term")
    require(start_year is None or type(start_year) is int and 2000 <= start_year < 2100, "bad start year")
    paths = load_paths(folder)
    require(edition is None or any(p["edition"] == edition for p in paths), "unknown chart edition")
    require(program_id is None or any(p["program_id"] == program_id for p in paths), "unknown chart program")
    for p in paths:
        if program_id is not None and p["program_id"] != program_id or edition and p["edition"] != edition:
            continue
        if p["review"] and not include_review:
            continue
        if start_year is not None:
            v = p["variant"]
            if v.get("entry_parity") and v["entry_parity"] != ("even", "odd")[start_year % 2]:
                continue
            if start_year >= v.get("before_fall", 2100):
                continue
            if "start_terms" in v and f"Fall {start_year}" not in v["start_terms"]:
                continue
        term = next(t for t in p["terms"] if (t["year"], t["season"]) == (year, season))
        yield {**{k: v for k, v in p.items() if k != "terms"}, **term,
               "items": [i for i in term["items"] if not i.get("special_session")],
               "separate_sessions": [i for i in term["items"] if i.get("special_session")]}


def validate_path(p):
    terms = p["terms"]
    require(len(terms) == 8 and [(t["year"], t["season"]) for t in terms] ==
            [(y, s) for y in range(1, 5) for s in grid.SEASONS], "term headers")
    require(p["degree_units"] == 128 and re.fullmatch(r"20\d\d-20\d\d", p["edition"]), "degree metadata")
    expected = set()
    for j, t in enumerate(terms, 1):
        require(3 <= len(t["items"]) <= 6, "grid boundaries")
        for k, i in enumerate(t["items"], 1):
            require(i["row"] == k and all(re.fullmatch(r"[A-Z]{2,6} \d{3}[a-zA-Z]{0,3}", x)
                                           for x in i["labels"]), "cell address or label")
            if i.get("units"):
                require(0 < min(i["units"]) <= max(i["units"]) <= 9, "units")
            if i.get("by_option"):
                require(i["by_option"].keys() <= set(i["labels"]), "unattached restriction")
            if i["kind"] == "one_group":
                require([v for g in i["groups"] for v in g] == i["labels"], "mixed group")
            if cells.conflicts(i, t, p["variant"].get("entry_parity")):
                expected.add((j, k))
    require(expected <= {(r.get("column"), r.get("row")) for r in p["review"]}, "unmarked season conflict")


def verify(folder=RELEASE):
    require(digest((folder / "coverage.json").read_bytes().replace(b"\r\n", b"\n")) == SEAL, "new edition")
    report = read_json(folder / "coverage.json")
    require(report["files"] == seal(folder) and report["schema"] == VERSION, "file mismatch")
    refs = read_rows(folder / "sources.jsonl")
    require(len(refs) == len({r["url"] for r in refs}) == 132 and refs[0]["url"] == INDEX, "source URLs")
    lookup, entries = {}, directory()
    for r in refs:
        date.fromisoformat(r["accessed"])
        require(urlsplit(r["url"]).hostname == HOST and re.fullmatch("[0-9a-f]{64}", r["sha256"]), "source identity")
        if r["ref"]:
            pg = target(r["ref"], r["listing"], entries)
            require(r["program_id"] == pg["program_id"], "directory join")
            lookup[r["ref"]] = r, pg
    require(set(lookup) == set(range(2, 133)), "registry")
    tally = set()
    paths = load_paths(folder)
    for p in paths:
        r, pg = lookup[p["ref"]]
        require(p["url"] == r["url"] and all(pg[k] == p[k] for k in ("name", "school_id", "program_id", "unit_ids")),
                "chart ownership")
        require(p["id"] == "usc-dornsife-{:03d}-{}".format(p["ref"], p["page"]), "chart ID")
        tally.add((p["ref"], p["page"]))
        validate_path(p)
    require(len(tally) == len(paths) and tally == {(i, j) for i, (r, _) in lookup.items()
                                                     for j in range(1, r["pages"] + 1)}, "page coverage")
    summary = stats(paths)
    require(summary == report["summary"], "count mismatch")
    return summary


def progress_rows():
    yield {"school_id": SCHOOL, "term": "mixed_editions", "scenario_id": "usc_dornsife_advising",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "sample_plans_do_not_establish_registration_or_actual_choices",
           "artifact_path": "university/catalogs/pathways/dornsife/data/coverage.json"}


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
