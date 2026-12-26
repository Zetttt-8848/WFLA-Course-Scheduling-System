"""Princeton 2026–27 academic requirements, optional school-authored templates and label comparisons."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import re

from ...model import digest, packed, read_json, read_rows, write_json, write_rows
from ...verify import require
from . import announcement as a, rules
from .announcement import AB, BSE, SCHOOL, ACCESSED, VERSION
from .samples import MAE_RULES, load_paths, paired_options, term_options

RELEASE = Path(__file__).parent
FIELDS = "fields.jsonl"
SEAL = "d4dcf4dd6215ab8340a9e13c7bc3f974e86f52ec1433d593a03d9755721c8539"
COLUMNS = ("line", "scope", "track_line", "codes", "short_candidates", "course_count_mentions",
           "year_mentions", "calendar_year_mentions", "markers")
COUNTABLE = {"program", "tracks", "language", "additional"}


def programs(folder=RELEASE):
    """Return one record per old directory ID. Program identity is title AND degree."""
    refs = a.catalog()
    seen, menu = set(), set()
    for p in read_rows(folder / FIELDS):
        key = p["degree"], p["title"]
        item = refs[key]
        require(key not in seen and (key[0], p["menuLine"]) not in menu, "duplicate program")
        seen.add(key)
        menu.add((key[0], p["menuLine"]))
        require(p["url"].startswith(a.MENU[key[0]] + "/") or (
            key == (BSE, "Computer Science") and p["url"] == rules.COS_URL), "wrong major link")
        rows = [dict(zip(COLUMNS, r, strict=True)) for r in p["fields"]]
        line = p["start"]
        require(p["sections"] and rows and all(n > line for n, _ in p["sections"]), "missing sections")
        sections = dict(p["sections"])
        tracks = dict(p["tracks"])
        for r in rows:
            require(line < r["line"] and (not p["end"] or r["line"] < p["end"]), "panel boundary")
            line = r["line"]
            require(r["scope"] == sections[max(n for n in sections if n <= line)], "section label")
            if r["track_line"] is not None:
                require(r["scope"] == "tracks" and r["track_line"] in tracks and r["track_line"] <= line,
                        "unlinked track")
            require(all(re.fullmatch(r"[A-Z]{2,5} \d{3}[A-Z]?", c) for c in r["codes"] + r["short_candidates"]),
                    "label shape")
            require(set(r["year_mentions"]) <= {1, 2, 3, 4} and set(r["markers"]) <= a.MARKS.keys(), "mentions")
        active = {code for r in rows if r["scope"] in COUNTABLE for code in r["codes"]}
        yield {**item, "rows": rows, "sections": p["sections"], "tracks": p["tracks"], "source": p["url"],
               "panel": [p["start"], p["end"]], "menu_line": p["menuLine"], "edition": a.EDITION,
               "menu": a.MENU[key[0]], "accessed": ACCESSED, "named": len(active) >= 2,
               "status": "partial_public_index", "source_bytes_sha256": None}
    require(seen == refs.keys(), "not all directory programs matched")


def _years(path):
    return {t["year"] for t in path["terms"] if any(it["codes"] and it["kind"] != "unresolved_slash"
                                                     for it in t["items"])}


def support(folder=RELEASE):
    for row in programs(folder):
        yield "evidence", row["program_id"], row["source"]
        if row["named"]:
            yield "named_list", row["program_id"], row["source"]
    for path in load_paths():
        pid, url = path["program_id"], path["url"]
        yield "sample", pid, url
        if years := _years(path):
            yield "sample_with_year_code", pid, url
        if years == {1, 2, 3, 4}:
            yield "sample_with_four_year_codes", pid, url


def _audit(directory, paths):
    require(len(directory) == 38 and Counter(p["degree"] for p in directory) == {AB: 32, BSE: 6}, "degree menu")
    for row in directory:
        if row["name"] == "Computer Science":
            first, last = rules.CS["common"]["lines"][row["degree"]]
            codes = {c for r in row["rows"] if first <= r["line"] <= last for c in r["codes"]}
            require({c for choice in rules.cs_core() for c in choice} | {"COS 240"} <= codes, "core mismatch")
        if row["name"] == "Economics":
            codes = {c for r in row["rows"] if r["line"] in (79, 80, 93) for c in r["codes"]}
            require({c for choice in (*rules.eco_entrance(), *rules.eco_core()) for c in choice} <= codes, "ECO")
    require(len({p["id"] for p in paths}) == len(paths), "duplicate sample")
    ids = {p["program_id"] for p in directory if p["named"]}
    for path in paths:
        require(path["program_id"] in ids and path["url"].startswith("https://") and _years(path), "orphan")
        slots = set()
        for t in path["terms"]:
            slot = t["year"], t["season"]
            require(slot not in slots and slot[0] in (1, 2, 3, 4) and slot[1] in (None, "Fall", "Spring"),
                    "invalid or duplicate slot")
            require(0 < t["source_lines"][0] <= t["source_lines"][1] and t["items"], "missing locator")
            slots.add(slot)
        if path["couplings"]:
            require(len(list(paired_options(path, 4))) == 2, "senior pairing")


def manifest(folder=RELEASE):
    directory = list(programs(folder))
    paths = load_paths()
    _audit(directory, paths)
    rows = [r for p in directory for r in p["rows"]]
    terms = [t for p in paths for t in p["terms"]]
    items = [it for t in terms for it in t["items"]]
    comp = rules.comparison()
    summary = {
        "directory_ids": len(directory), "pages": len({p["source"] for p in directory}),
        "degrees": dict(Counter(p["degree"] for p in directory)),
        "named_lists": sum(p["named"] for p in directory),
        "tracks": sum(len(p["tracks"]) for p in directory),
        "ids_with_track_headings": sum(bool(p["tracks"]) for p in directory),
        "open_panel_ends": sum(p["panel"][1] is None for p in directory),
        "rule_rows": len(rows), "rows_with_course_labels": sum(bool(r["codes"]) for r in rows),
        "distinct_direct_labels": len({c for r in rows for c in r["codes"]}),
        "direct_label_occurrences": sum(len(r["codes"]) for r in rows),
        "examples": len(paths), "sample_ids": len({p["program_id"] for p in paths}),
        "examples_all_years_coded": sum(len(_years(p)) == 4 for p in paths),
        "ids_all_years_coded": len({p["program_id"] for p in paths if len(_years(p)) == 4}),
        "examples_without_seasons": sum(not any(t["season"] for t in p["terms"]) for p in paths),
        "load_only_examples": 0, "year_only_blocks": sum(t["season"] is None for t in terms),
        "semester_blocks": sum(t["season"] is not None for t in terms),
        "example_slots": len(items), "slot_type": dict(Counter(r["kind"] for r in items)),
        "cs_label_comparison": comp["with_alternatives"],
        "eco_entrance_bundles": len(list(rules.eco_entrance())), "eco_core_bundles": len(list(rules.eco_core())),
    }
    return {"version": VERSION, "school_id": SCHOOL, "accessed": ACCESSED, "edition": a.EDITION,
            "mode": "public_index_line_projection", "source_bytes_sha256": None, "status": "real_partial",
            "menus": a.MENU, "directory_menus": a.ROOTS, "columns": list(COLUMNS),
            "fields_sha256": digest((folder / FIELDS).read_bytes().replace(b"\r\n", b"\n")),
            "directory_projection_sha256": digest(packed(directory).encode()), "summary": summary,
            "rules": {"computer_science": rules.CS, "economics": rules.ECO, "mae": MAE_RULES},
            "planned_cs_comparison": comp, "examples": paths}


def verify(folder=RELEASE):
    path = folder / "coverage.json"
    require(SEAL == digest(path.read_bytes().replace(b"\r\n", b"\n")), "manifest checksum")
    report = manifest(folder)
    require(report == read_json(path), "changed projection or rules")
    return report["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": "mixed_editions", "scenario_id": "princeton_programs_and_cs_plans",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "degree_clauses_templates_and_planned_labels_not_registrations",
           "artifact_path": "university/catalogs/pathways/princeton/coverage.json"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--from-index", type=Path)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--name")
    args = cli.parse_args()
    if args.from_index:
        if not args.out:
            cli.error("--out required")
        args.out.mkdir(parents=True, exist_ok=False)
        write_rows(args.out / FIELDS, list(a.rebuild(args.from_index)))
        write_json(args.out / "coverage.json", manifest(args.out))
    elif args.out:
        require(not args.out.exists(), "choose a new destination")
        write_json(args.out, manifest())
    elif args.name:
        for record in programs():
            if args.name.lower() in record["name"].lower():
                print(packed(record))
    else:
        print(packed(verify()))
