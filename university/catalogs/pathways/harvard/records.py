"""Verify the Harvard College 2026–27 concentration and historical table crosswalk."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from pathlib import Path
import re

from . import policies, sources
from .sources import ACCESSED, BOOK, EDITION, SCHOOL, page_url
from ...model import digest, packed, read_json, read_rows, write_json
from ...verify import require

RELEASE = Path(__file__).parent
VERSION = "harvard-fields-2026-27-v1"
SEAL = "6232dc415e7b21df631127b98a1b550501a2c4666dff54778ad1090c6b1f0935"
ROLES = ("field", "field_plus_another", "another_plus_field")
YEARS = tuple(f"{y}-{y+1}" for y in range(2016, 2026))
RELATIONS = {"listed", "eligible", "optional", "permitted", "typical", "advised",
             "advised_by", "tutorial", "deadline"}
LABEL = re.compile(r"[A-Z][A-Z -]* (?:\d{1,4}[A-Z]{0,2}|MA|MB|A)")


def quantities(s):
    """Keep exact alternatives distinct from closed intervals."""
    if not s:
        return None
    require(re.fullmatch(r"[1-9]\d*(?:[|-][1-9]\d*)?", s), "invalid course or credit count")
    if "-" in s:
        low, high = map(int, s.split("-"))
        require(low < high, "invalid interval")
        return {"min": low, "max": high}
    options = [int(x) for x in s.split("|")]
    require(options == sorted(set(options)), "invalid alternatives")
    return {"values": options}


def route(row):
    page = int(row["page"])
    name = row["route"]
    require(name in {"basic", "honors", "honors_thesis", "honors_non_thesis", "thesis",
                     "joint", "joint_primary", "joint_allied", "ordinary", "non_honors",
                     "overview", "elective"}, "unknown route")
    notes = {
        90: "AB_overview_see_page_92", 92: "AB_heading_see_page_90",
        193: "compare_overview_to_track_breakdown", 184: "plus_thesis",
    }
    if (page, name) in {(213, "joint_primary"), (219, "joint_primary")}:
        notes[page] = "as_printed_do_not_convert_counts"
    courses, credits = quantities(row["courses"]), quantities(row["credits"])
    require(courses is not None, "missing route counts")
    return {"page": page, "url": page_url(page), "track": row["track"] or None,
            "route": name, "courses": courses, "credits": credits, "flag": notes.get(page)}


def group(row):
    page = int(row["page"])
    choices = [c.split("+") for c in row["options"].split("|")]
    require(len(set(map(tuple, choices))) == len(choices) and
            all(len(c) == len(set(c)) and all(LABEL.fullmatch(s) for s in c) for c in choices),
            "invalid alternatives")
    count = int(row["select"]) if row["select"] else None
    if row["relation"] == "eligible":
        require(count is None, "explicit subset")
    else:
        require(count is not None and 1 <= count <= len(choices), "invalid selection")
    years = [int(y) for y in row["years"].split("|")] if row["years"] else []
    require(years == sorted(set(years)) and set(years) <= {1, 2, 3, 4}, "year")
    require(row["scope"] and row["relation"] in RELATIONS, "unknown relation")
    if row["relation"] in {"deadline", "advised_by"}:
        require(len(years) == 1, "deadline year missing")
    require(row["season"] in {"", "first", "spring", "fall"} and row["terms"] in {"", "1", "2"}, "term")
    continuation = ((page, row["scope"]) in {(64, "Basic probability or advanced"),
                                             (170, "Basic broad fields partial list")})
    return {"page": page, "url": page_url(page), "scope": row["scope"], "relation": row["relation"],
            "continued_on": page_url(page + 1) if continuation else None,
            "years": years or None, "season": row["season"] or None,
            "terms": int(row["terms"]) if row["terms"] else None,
            "select": count, "options": choices}


def read_csv(path, parse):
    with path.open(encoding="utf8", newline="") as f:
        for row in csv.DictReader(f):
            require(None not in row and None not in row.values(), "invalid CSV")
            yield parse(row)


def series(ch):
    first, stats, rows = ch["first"], ch["statistics"], ch["series"]
    require(first <= stats <= ch["last"], "table locator")
    required_rows = 0 if first == 100 else 1 if first in (26, 81, 266) else 3
    require(len(rows) == required_rows, "table shape")
    for i, role in enumerate(ROLES):
        if i < len(rows):
            page, counts = rows[i]
            require(stats <= page <= ch["last"] and len(counts) == (8 if first == 113 else 10) and
                    all(type(n) is int and n >= 0 for n in counts), "count or period")
        else:
            page, counts = stats, []
        missing = "new_not_applicable" if first == 100 else "role_not_listed" if not counts else "before_start"
        pad = len(YEARS) - len(counts)
        yield {"role": role, "page": page, "url": page_url(page),
               "as_of": None if first == 100 else "2025-12",
               "counts": dict(zip(YEARS, [None] * pad + counts)),
               "missing_reason": missing if pad else None}


def programs(folder=RELEASE):
    """Return directory entries plus the one non-directory chapter under a null ID."""
    chapters = read_rows(folder / "tables.jsonl")
    require([c["first"] for c in chapters] == [5] + [c["last"] + 1 for c in chapters[:-1]] and
            chapters[-1]["last"] == 283, "chapter boundaries")
    directory = sources.link(chapters)
    by_page = {}
    output = []
    for ch in chapters:
        p = directory.get(ch["first"], {})
        row = {"school_id": SCHOOL, "term": EDITION, "accessed": ACCESSED,
               "program_id": p.get("program_id"), "unit_ids": p.get("unit_ids", []),
               "name": p.get("name"), "directory_degree": p.get("degree"), "directory_url": p.get("url"),
               "heading": ch["heading"], "first": ch["first"], "last": ch["last"], "url": page_url(ch["first"]),
               "link": ("supplemental_only" if not p else "mapped" if ch["heading"] != p["name"] else "same_title"),
               "mapping_urls": sources.CODING.get(p.get("name"), []), "series": list(series(ch)),
               "routes": [], "groups": [], "conditions": [], "joint": [], "mit": []}
        output.append(row)
        for page in range(ch["first"], ch["last"] + 1):
            by_page[page] = row
    for attr, name, parse in (("routes", "routes.csv", route), ("groups", "course_groups.csv", group)):
        for record in read_csv(folder / name, parse):
            by_page[record["page"]][attr].append(record)
    for key, mapping in (("joint", policies.JOINT), ("mit", policies.MIT_RULES), ("conditions", policies.CONDITIONS)):
        for page, rule in mapping.items():
            by_page[page][key].append({"page": page, "url": page_url(page), "rule": rule})
    for p in output:
        p["labels"] = sorted({s for g in p["groups"] for opt in g["options"] for s in opt})
        require(p["routes"] and len(p["labels"]) >= 2, "chapter evidence")
        for key in ("routes", "groups"):
            require(len({packed(r) for r in p[key]}) == len(p[key]), "duplicate")
    return output


def detail(key, folder=RELEASE):
    for p in programs(folder):
        prefix = {k: p[k] for k in ("school_id", "program_id", "term", "heading", "first", "accessed")}
        for record in p[key]:
            yield {**prefix, **record}


def rule_sets(folder=RELEASE):
    return detail("groups", folder)


def enrollment_series(folder=RELEASE):
    return detail("series", folder)


def totals(rows):
    """Separate column sums across all chapters, including supplemental only."""
    for year in YEARS:
        counts = {key: [] for key in ROLES}
        for p in rows:
            for s in p["series"]:
                n = s["counts"][year]
                if n is not None:
                    counts[s["role"]].append(n)
        sums = {key: sum(numbers) if numbers else None for key, numbers in counts.items()}
        delta = sums[ROLES[1]] - sums[ROLES[2]] if counts[ROLES[1]] and counts[ROLES[2]] else None
        yield {"year": year, "observed_rows": {k: len(v) for k, v in counts.items()}, "sums": sums,
               "first_plus_minus_second_plus": delta}


def summary(rows, options):
    groups = [g for p in rows for g in p["groups"]]
    routes = [r for p in rows for r in p["routes"]]
    series_rows = [s for p in rows for s in p["series"]]
    missing = Counter(r["missing_reason"] for r in series_rows for n in r["counts"].values() if n is None)
    return {"directory_ids": sum(p["program_id"] is not None for p in rows),
            "chapters": len(rows), "joins": dict(Counter(p["link"] for p in rows)),
            "routes": len(routes), "with_credits": sum(bool(r["credits"]) for r in routes),
            "joint_route_rows": sum(r["route"].startswith("joint") for r in routes),
            "groups": len(groups), "multi_option": sum(len(g["options"]) > 1 for g in groups),
            "group_relations": dict(Counter(g["relation"] for g in groups)),
            "groups_with_year_context": sum(bool(g["years"]) for g in groups),
            "ids_with_year_context": sum(bool(p["program_id"]) and any(g["years"] for g in p["groups"]) for p in rows),
            "distinct_printed_labels": len({s for p in rows for s in p["labels"]}),
            "listed_series": sum(any(n is not None for n in s["counts"].values()) for s in series_rows),
            "observed_numbers": len(YEARS) * len(series_rows) - sum(missing.values()), "missing": dict(missing),
            "mit_rule_ids": sum(bool(p["mit"]) for p in rows), "mit_codes": len(options),
            "matched_mit_ug_catalog": sum(bool(o["catalog_ug"]) for o in options),
            "matched_mit_ug_timings": sum(bool(o["fall_2026_ug"] and any(
                r["slots"] for r in o["fall_2026_ug"]["sections"])) for o in options)}


def manifest(folder=RELEASE):
    rows, options = programs(folder), list(policies.mit_options())
    return {"schema": VERSION, "school": SCHOOL, "title": sources.TITLE, "edition": EDITION,
            "accessed": ACCESSED, "source": BOOK, "mode": "public_web_index_reviewed_fields",
            "source_sha256": None, "status": "real_partial_reference_only",
            "input_sha256": {name: digest((folder / name).read_bytes().replace(b"\r\n", b"\n"))
                              for name in ("tables.jsonl", "routes.csv", "course_groups.csv")},
            "normalized_sha256": digest(packed([rows, options, policies.COLLEGE, policies.APPLICATION,
                                                policies.HOST]).encode("utf8")),
            "summary": summary(rows, options), "all_chapter_totals": list(totals(rows))}


def verify(folder=RELEASE):
    check = folder / "coverage.json"
    require(digest(check.read_bytes().replace(b"\r\n", b"\n")) == SEAL, "unexpected edition")
    result = manifest(folder)
    require(result == read_json(check), "evidence drift")
    return result["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": EDITION, "scenario_id": "harvard_fields",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "requirements_and_historical_aggregates_not_registration",
           "artifact_path": "university/catalogs/pathways/harvard/coverage.json"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--out", type=Path, help="rebuild manifest to a new file")
    mode.add_argument("--name", help="print matching concentration evidence as JSONL")
    mode.add_argument("--mit", action="store_true", help="print MIT crosswalk as JSONL")
    args = parser.parse_args()
    if args.out:
        require(not args.out.exists(), "new path required")
        write_json(args.out, manifest())
    elif args.name:
        for p in programs():
            if args.name.casefold() in p["heading"].casefold():
                print(packed(p))
    elif args.mit:
        for option in policies.mit_options():
            print(packed(option))
    else:
        print(packed(verify()))
