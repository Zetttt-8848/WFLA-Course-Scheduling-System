"""Join UC Berkeley's advising maps and a dated sample of public undergraduate degree pages."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from pathlib import Path
import re

from ...model import BASE, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import candidates
from ...verify import require
from ..fetch import CACHE, fetch, file, load
from ..records import provenance, read_pages, seal, write_shards
from .degree import checksum, overview, plans, requirements
from .maps import (CATALOG, DECLARED, IDS, INDEX, PERIOD, SCHOOL, catalog_index,
                   matches, parse_map)

RELEASE = BASE / "pathways/discovery/data"


def crosswalk(programs, maps, degrees):
    links = []
    for p in programs:
        pid = p["program_id"]
        links.append({"program_id": pid, "unit_ids": p["unit_ids"],
                      "maps": [m["at"] for m in maps if pid in m["program_ids"]],
                      "catalog_context": [d["code"] for d in degrees if pid in d["program_ids"]]})
    return links


def describe(origin, guides, programs, links, files):
    sections = [s for m in guides for s in m["timelines"]]
    stages = [p for s in sections for p in s["periods"]]
    obs = [o for p in stages for o in p["study_rows"]]
    blocks = [b for d in programs for b in d["requirements"]["blocks"]]
    rules = [r for b in blocks for r in b["rules"]]
    plans_ = [t for d in programs for t in d.get("plan", {}).get("tables", [])]
    periods = [p for g in plans_ for p in g["periods"]]
    cells = [c for p in periods for c in p["cells"]]
    by_at = {m["at"]: m for m in guides}
    return {"schema": "berkeley-maps-1", "school_id": SCHOOL, "origin": origin,
            "method": "public_html", "edition": None, "entry_cohort": None, "term": None,
            "fields": "map h2/h3/h4, academic li, catalog h1 & program type, section.req-block, req-rule, study table",
            "directory_entries": len(links), "map_pages": len(guides),
            "map_statuses": dict(Counter(m["status"] for m in guides)),
            "map_matches": dict(Counter(m["join"] for m in guides)),
            "entries_with_map_link": sum(bool(lk["maps"]) for lk in links),
            "entries_with_timeline": sum(any(by_at[i]["timelines"] for i in lk["maps"]) for lk in links),
            "timeline_types": dict(Counter(s["role"] for s in sections)),
            "timeline_labels": dict(Counter(p["label"] for p in stages)),
            "study_rows": len(obs), "map_mentions": sum(len(o[1]) for o in obs),
            "catalog_scope": "selected_links_only", "degree_urls": len(programs),
            "degree_types": dict(Counter(d["degree"] for d in programs)),
            "entries_with_catalog_context": sum(bool(lk["catalog_context"]) for lk in links),
            "requirement_pages": len(programs), "blocks": len(blocks), "rule_positions": len(rules),
            "rule_types": dict(Counter(r[2][0] if r[2] else "no_condition" for r in rules)),
            "empty_dynamic_course_containers": sum(r[3] for r in rules),
            "plan_pages": sum("plan" in d for d in programs),
            "plan_tables": len(plans_), "plan_periods": len(periods), "plan_cells": len(cells),
            "plan_mentions": sum(len(c[3]) for c in cells),
            "table_checks": dict(Counter(g["check"] for g in plans_)), "files": files}


def build(cache, output, refresh, replay):
    require(not output.exists() or not any(output.iterdir()), "choose a new output directory")
    old = {}
    if replay:
        pages = [read_json(RELEASE / "coverage.json")["origin"], *read_pages(RELEASE, "maps")]
        for d in read_pages(RELEASE, "degrees"):
            pages.extend([d, d["requirements"]])
            if "plan" in d:
                pages.append(d["plan"])
        old = {p["url"]: p for p in pages}

    def stamp(u):
        return provenance(u, load(cache, u), file(cache, u), old.get(u))

    if refresh:
        fetch([INDEX], cache)
    index = catalog_index(load(cache, INDEX))
    if refresh:
        fetch(index, cache)
    programs = candidates(SCHOOL)
    guides = []
    for u, spec in index.items():
        mode, ids = matches(spec["label"], programs)
        guides.append({**stamp(u), **spec, "join": mode, "program_ids": ids, **parse_map(load(cache, u))})
    require({c for m in guides for c in m["catalog_links"]} == set(IDS), "catalog selection no longer linked")
    if refresh:
        fetch([CATALOG + code for code in IDS], cache)
    degrees = []
    for code in IDS:
        u = CATALOG + code
        info = overview(load(cache, u), code)
        mode, ids = matches(info["label"], programs)
        degrees.append({**stamp(u), **info, "join": mode, "program_ids": ids})
    if refresh:
        fetch([u for d in degrees for u in d["links"].values()], cache)
    for d in degrees:
        u = d["links"]["Requirements"]
        d["requirements"] = {**stamp(u), "blocks": requirements(load(cache, u))}
        if t := d["links"].get("Plan of Study"):
            d["plan"] = {**stamp(t), "tables": plans(load(cache, t), d["code"])}
    links = crosswalk(programs, guides, degrees)
    output.mkdir(exist_ok=True, parents=True)
    write_rows(output / "links.jsonl", links)
    write_shards(output, "maps", guides)
    write_shards(output, "degrees", degrees)
    report = describe(stamp(INDEX), guides, degrees, links, seal(output))
    write_json(output / "coverage.json", report)
    if replay:
        require(report == read_json(RELEASE / "coverage.json"), "Berkeley snapshot changed")


def validate_source(item, prefix):
    require(item["url"].startswith(prefix) and re.fullmatch(r"[a-f0-9]{64}", item["sha256"]), "unknown source")
    date.fromisoformat(item["accessed"])


def verify(folder=RELEASE):
    report = read_json(folder / "coverage.json")
    origin = report["origin"]
    validate_source(origin, INDEX)
    guides = read_pages(folder, "maps")
    degrees = read_pages(folder, "degrees")
    programs = candidates(SCHOOL)
    require([g["at"] for g in guides] == list(range(1, len(guides)+1)), "map order")
    require(len({g["url"] for g in guides}) == len(guides), "duplicate guide")
    require({c for m in guides for c in m["catalog_links"]} == set(IDS), "unlinked degree")
    require([r["code"] for r in degrees] == IDS, "selection changed")
    for obj in guides + degrees:
        require(matches(obj["label"], programs) == (obj["join"], obj["program_ids"]), "incorrect program link")
    for m in guides:
        validate_source(m, INDEX + "/")
        require(bool(m["timelines"]) == (m["status"] == "timeline"), "timeline state")
        for section in m["timelines"]:
            require(section["role"] in DECLARED.values(), "timeline role")
            for p in section["periods"]:
                require(PERIOD.fullmatch(p["label"]) and p["heading"] > 0, "invalid stage")
                require(all(n > 0 for n, _, _ in p["study_rows"]), "unstable node")
    for d in degrees:
        validate_source(d, CATALOG)
        require(d["url"] == CATALOG + d["code"], "degree ID")
        for field, key in (("Requirements", "requirements"), ("Plan of Study", "plan")):
            require((field in d["links"]) == (key in d), "tab coverage")
            if key in d:
                validate_source(d[key], d["url"] + "/")
                require(d[key]["url"] == d["links"][field], "tab URL")
        for i, block in enumerate(d["requirements"]["blocks"], 1):
            require(block["block"] == i and block["title"], "policy block")
            for j, (num, title, selector, empty, flags) in enumerate(block["rules"], 1):
                require(num == j and empty >= 0, "rule location")
                if selector and selector[0].startswith("min_"):
                    require(type(selector[1]) is int and selector[1] >= 0, "requirement minimum")
        for i, g in enumerate(d.get("plan", {}).get("tables", []), 1):
            require(g["table"] == i and g["periods"], "study table")
            require(checksum(g["total"], [b["subtotal"] for b in g["periods"]]) == g["check"], "total")
            positions = [(c[0], c[1]) for b in g["periods"] for c in b["cells"]]
            require(len(positions) == len(set(positions)), "duplicated plan cell")
    links = read_rows(folder / "links.jsonl")
    require(crosswalk(programs, guides, degrees) == links, "crosswalk")
    require(report == describe(origin, guides, degrees, links, seal(folder)), "bad totals")
    return {k: v for k, v in report.items() if isinstance(v, int) or k in
            {"map_statuses", "rule_types", "table_checks", "timeline_types"}}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cache", type=Path, default=CACHE)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--fetch", action="store_true")
    cli.add_argument("--replay", action="store_true")
    args = cli.parse_args()
    if args.out:
        build(args.cache, args.out, args.fetch, args.replay)
    elif args.fetch or args.replay:
        cli.error("--out required")
    print(packed(verify(args.out or RELEASE)))


if __name__ == "__main__":
    main()
