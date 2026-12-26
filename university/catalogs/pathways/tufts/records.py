"""Verify or reproduce the Tufts directory-to-department crosswalk and partial advising facts."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date, datetime, timezone
from functools import lru_cache
from pathlib import Path
import re
from urllib.parse import urlsplit

from ...model import BASE, digest, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import candidates
from ...verify import require
from ..fetch import CACHE, fetch, file, load
from ..records import seal
from . import plans, profiles, rules
from .locators import LINKS, URLS
from .profiles import SCHOOL, listed, text

RELEASE = BASE / "pathways/tufts/data"
VERSION = "tufts-program-evidence-2026-12-v1"
SEAL = "5edbb42d30100e6720e907e900e9bba3bfecb9b3268f2e5fa5ee32bad6553c43"
NUMBERS = dict(enumerate("ten eleven twelve thirteen fourteen fifteen sixteen seventeen".split(), 10))


def owners():
    directory = {p["name"]: p for p in candidates(SCHOOL)}
    require(len(directory) == 83 and LINKS.keys() == directory.keys(), "new directory")
    mapped = {}
    for ref in plans.TABLES:
        single, = [directory[n] for n, locs in LINKS.items() if ref in locs]
        mapped[ref] = single
    return directory, mapped


def years(p):
    return {t["year"] for t in p["terms"] if any(i["labels"] for i in t["items"])}


def stats(progs, paths, groups):
    terms = [t for p in paths for t in p["terms"]]
    items = [i for t in terms for i in t["items"]]
    variants = [v for p in progs for v in p["variants"]]
    return {"directory": len(candidates(SCHOOL)), "program_ids": len({p["program_id"] for p in progs}),
            "source_urls": len(set(URLS.values())), "reference_keys": len(URLS),
            "registrar_rows": sum(r < 450 for r in URLS), "variant_links": len(variants),
            "course_count_ids": sum(any(v["course_count"] for v in p["variants"]) for p in progs),
            "shu_ids": sum(any(v["major_shu"] or v["degree_shu"] for v in p["variants"]) for p in progs),
            "named_ids": sum(any(listed(v) for v in p["variants"]) for p in progs),
            "labels_in_profiles": len({s for v in variants for s in v["labels"]}),
            "paths": len(paths), "sample_ids": len({p["program_id"] for p in paths}),
            "coded_ids": len({p["program_id"] for p in paths if years(p)}),
            "four_year_ids": len({p["program_id"] for p in paths if years(p) == {1, 2, 3, 4}}),
            "dated_year_and_semester": len(terms), "rows": len(items),
            "item_kinds": dict(Counter(i["kind"] for i in items)),
            "coded_rows": sum(bool(i["labels"]) for i in items),
            "sample_labels": len({s for i in items for s in i["labels"]}),
            "rule_fragments": len(groups), "environment_tracks": len(groups["environment"]["tracks"]),
            "environment_undated_examples": len(groups["environment"]["examples_no_dates"]),
            "modeled_programs": None, "tested_programs": None}


def verify_mentions(progs, get):
    for p in progs:
        for v in p["variants"]:
            n = v["course_count"]
            if n:
                section = profiles.restricted(text(get(v["ref"])), v["ref"], p["name"])
                expression = rf"\b(?:{n}|{NUMBERS.get(n, 'thirty-eight')})[\d() ]+(?:total )?(?:courses|classes)\b"
                require(re.search(expression, section, re.I), f"course count {p['name']}")
            for h in ("major_shu", "degree_shu"):
                if v[h]:
                    section = profiles.restricted(text(get(v["ref"])), v["ref"], p["name"])
                    require(re.search(rf"\b{v[h]}\b", section), f"SHU {p['name']}")


def build(cache, folder, refresh=False):
    require(not folder.exists(), "choose a new output directory")
    if refresh:
        fetch(URLS.values(), cache, parallel=2)
    prior = {s["ref"]: s for s in read_rows(RELEASE / "sources.jsonl")} if RELEASE.exists() else {}

    @lru_cache(maxsize=24)
    def page(u):
        return profiles.body(load(cache, u))

    def get(r):
        return page(URLS[r])

    registry = get(454).xpath(".//tr")
    sources = []
    for ref, u in URLS.items():
        path = file(cache, u)
        when = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).date().isoformat()
        s = {"ref": ref, "url": u, "sha256": digest(load(cache, u)),
             "accessed": prior[ref]["accessed"] if ref in prior else when}
        if ref < 450:
            cells = registry[ref - 1].xpath("./td")
            require(len(cells) >= 3, f"registrar row {ref}")
            s["registrar"] = {"ref": 454, "row": ref, "title": text(cells[0]), "type": text(cells[1])}
        require(not prior or s == prior.get(ref), f"source {ref} changed, review edition")
        sources.append(s)
    directory, single = owners()
    progs = [profiles.page(directory[n], get) for n in LINKS]
    verify_mentions(progs, get)
    paths = list(plans.build(get, single))
    groups = rules.build(get)
    folder.mkdir(parents=True)
    write_rows(folder / "sources.jsonl", sources)
    write_rows(folder / "programs.jsonl", progs)
    write_rows(folder / "paths.jsonl", paths)
    write_json(folder / "rules.json", groups)
    write_json(folder / "coverage.json", {"school_id": SCHOOL, "schema": VERSION, "edition": "mixed_and_undated",
              "summary": stats(progs, paths, groups), "files": seal(folder)})


def programs(folder=RELEASE):
    return read_rows(folder / "programs.jsonl")


def load_paths(folder=RELEASE):
    return read_rows(folder / "paths.jsonl")


def rule_groups(folder=RELEASE):
    return read_json(folder / "rules.json")


def term_options(year, season, *, program_id=None, folder=RELEASE):
    """Return official examples in the specified term. Preserve groups and context."""
    require(type(year) is int and year in range(1, 5) and season in plans.SEASONS, "bad term")
    if program_id is not None:
        require(any(p["program_id"] == program_id for p in candidates(SCHOOL)), "unknown program")
    for p in load_paths(folder):
        if program_id and p["program_id"] != program_id:
            continue
        for t in p["terms"]:
            if (t["year"], t["season"]) == (year, season):
                yield {**{k: v for k, v in p.items() if k != "terms"}, **t}


def validate_path(p):
    terms = p["terms"]
    require([(t["year"], t["season"]) for t in terms] ==
            [(y, s) for y in range(1, 5) for s in plans.SEASONS], "semester order")
    require(p["track"] == plans.TABLES[p["ref"]][p["table"] - 1], "table mismatch")
    for t in terms:
        require(t["items"] and [i["line"] for i in t["items"]] == list(range(1, 1 + len(t["items"]))), "line order")
        for i in t["items"]:
            require(all(re.fullmatch(r"(?:BIO|CHEM|MATH|PHYS) \d{1,3}", s) for s in i["labels"]), "course label")
            require(len(i["labels"]) == {"one": 2, "all": 2, "course": 1, "elective": 0,
                                         "upper_level": 0}[i["kind"]], "group size")


def verify(folder=RELEASE):
    require(digest((folder / "coverage.json").read_bytes().replace(b"\r\n", b"\n")) == SEAL, "new edition")
    report = read_json(folder / "coverage.json")
    require(report["files"] == seal(folder) and report["schema"] == VERSION, "file mismatch")
    sources = read_rows(folder / "sources.jsonl")
    require(len(sources) == len(URLS) and {s["ref"]: s["url"] for s in sources} == URLS, "sources")
    for s in sources:
        date.fromisoformat(s["accessed"])
        require(re.fullmatch("[a-f0-9]{64}", s["sha256"]) and
                urlsplit(s["url"]).hostname.endswith(".tufts.edu"), "source identity")
        if s["ref"] < 450:
            r = s["registrar"]
            require(r["row"] == s["ref"] and r["type"] and r["title"], "registry row")
    directory, single = owners()
    progs = programs(folder)
    require(len(progs) == len(LINKS) and {p["name"] for p in progs} == LINKS.keys(), "program list")
    for p in progs:
        require(all(p[k] == directory[p["name"]][k] for k in ("program_id", "school_id", "unit_ids")), "ID")
        require([v["ref"] for v in p["variants"]] == LINKS[p["name"]], "source list")
        for v in p["variants"]:
            require(v["url"] == URLS[v["ref"]] and all(re.fullmatch(r"[A-Z]+ \d{1,4}[A-Z]?", s)
                                                        for s in v["labels"]), "source variant")
    paths = load_paths(folder)
    require(len(paths) == len({p["id"] for p in paths}), "duplicate table")
    for p in paths:
        require(p["program_id"] == single[p["ref"]]["program_id"] and p["url"] == URLS[p["ref"]], "path owner")
        validate_path(p)
    groups = rule_groups(folder)
    require(all(set(g["refs"]) <= URLS.keys() for g in groups.values()), "rule references")
    for row in groups["environment"]["examples_no_dates"]:
        require(row["year"] is row["semester"] is None and len(row["items"]) == 5, "undated examples")
    result = stats(progs, paths, groups)
    require(result == report["summary"], "count drift")
    return result


def progress_rows():
    yield {"school_id": SCHOOL, "term": "mixed_editions", "scenario_id": "tufts_program_evidence",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "partial_department_and_bulletin_evidence_not_student_enrollment",
           "artifact_path": "university/catalogs/pathways/tufts/data/coverage.json"}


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
