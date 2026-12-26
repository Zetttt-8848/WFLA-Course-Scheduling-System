"""Release and replay of public USC Annenberg and Cinematic Arts production plans."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from pathlib import Path

from ...model import digest, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import candidates
from ...verify import require
from ..westwood.proof import seal
from . import grid, rules, source


RELEASE = Path(__file__).parent / "data"
SCHOOL = "usc.edu"
VERSION = "usc-media-plans-v1"
SEAL = "b336b6f714f0c68e42cd4a360d13e9ce8d5247a285e74f510415928ade3aeb53"


def directory():
    data = {p["name"]: p for p in candidates(SCHOOL)}
    return {k: data[name] for k, name in source.PROGRAMS.items()}


def programs(folder=RELEASE):
    for k, item in directory().items():
        keys = [n for n in sorted(source.URLS) if source.family(n) == k]
        yield {**item, "directory_url": item["url"], "keys": keys,
               "url": source.URLS[next(n for n in keys if n in source.CURRENT or n in grid.SCA)]}


def sources(folder=RELEASE):
    return read_json(folder / "sources.json")


def load_paths(folder=RELEASE):
    yield from read_rows(folder / "plans.jsonl")


def audits(folder=RELEASE):
    return read_json(folder / "checks.json")


def term_options(year, season, *, latest=True, folder=RELEASE):
    """Named choices only, excluding open, unresolved, or unlabeled-season slots."""
    require(year in (1, 2, 3, 4) and season in ("fall", "spring"), "grade and season")
    for plan in load_paths(folder):
        if latest and plan["key"] not in source.CURRENT:
            continue
        for t in plan["terms"]:
            if (t["year"], t["season"]) != (year, season):
                continue
            for selected in rules.term_options(plan, t["ordinal"]):
                yield {"id": plan["id"], "program_id": plan["program_id"], "year": year, "season": season,
                       "ordinal": t["ordinal"], "codes": selected, "url": plan["url"]}


def support(folder=RELEASE):
    for p in load_paths(folder):
        if p["key"] not in source.CURRENT | grid.SCA:
            continue
        years = {t["year"] for t in p["terms"] if t["year"] and any(
            i["kind"] in {"course", "one_of", "shared_choice"} for i in t["items"])}
        metrics = ["evidence", "named_list", "sample"]
        if years:
            metrics.append("sample_with_year_code")
        if years == {1, 2, 3, 4}:
            metrics.append("sample_with_four_year_codes")
        for metric in metrics:
            yield metric, p["program_id"], p["url"]


def normalized(docs):
    require({x["key"]: x["url"] for x in docs["items"]} == source.URLS, "source scope drift")
    required = set(source.URLS)
    require(required == set(grid.GRIDS) == set(source.EDITION), "edition coverage")
    index = directory()
    for k in sorted(required):
        p = index[source.family(k)]
        cohort, revision = source.EDITION[k]
        terms = list(grid.terms(k))
        require(len(terms) == (4 if k.endswith("2") or k == "ba" else 8), "grid width")
        links = [x["cohort"] for x in docs["links"] if x["key"] == k]
        require(bool(links) == (k not in source.DIRECT), "source association")
        yield {
            "id": "usc-media-"+k, "school_id": SCHOOL, "program_id": p["program_id"],
            "name": p["name"], "unit_ids": p["unit_ids"], "key": k, "url": source.URLS[k],
            "menu_cohorts": links, "printed_cohort": cohort, "revision": revision,
            "status": "latest_menu_link" if k in source.CURRENT else
                      "older_menu_link" if links else "separate_public_example",
            "historical_name": "PREL" if k in {"pra15", "praold"} else None,
            "terms": terms, "policy": rules.policy(k),
        }


def manifest(folder):
    docs = sources(folder)
    expected = list(normalized(docs))
    plans = list(load_paths(folder))
    require(plans == expected, "unexpected normalized path")
    checks = audits(folder)
    require(checks == [rules.audit(p) for p in plans], "rule checks drift")
    terms = [t for p in plans for t in p["terms"]]
    cells = [i for t in terms for i in t["items"]]
    current = [p for p in plans if p["key"] in source.CURRENT]
    stats = {
        "advising_links": len(docs["links"]),
        "linked_pdfs": len(set(r["key"] for r in docs["links"])),
        "distinct_pdfs": len({v["sha256"] for v in docs["items"]}),
        "plans": len(plans), "latest_menu_plans": len(current),
        "latest_menu_columns": sum(len(p["terms"]) for p in current),
        "current_directory_ids": len(set(p["program_id"] for p in plans)),
        "positions": len(terms), "season_labeled": sum(t["season"] is not None for t in terms),
        "slots_including_blank": len(cells), "kinds": dict(Counter(c["kind"] for c in cells)),
        "units_present": sum(c["units"] is not None for c in cells),
        "checks": dict(Counter(t["unit_comparison"] for t in terms)),
        "timing": dict(Counter(t["status"] for audit in checks for t in audit["timing"])),
        "mentions_checked": sum(p["checked_code_mentions"] for p in docs["items"]),
        "linked_ids": {m: len({pid for metric, pid, _ in support(folder) if metric == m}) for m in
                       ("evidence", "named_list", "sample", "sample_with_year_code", "sample_with_four_year_codes")},
    }
    return {"school_id": SCHOOL, "version": VERSION, "reviewed": docs["reviewed"], "summary": stats,
            "directory_digest": digest(packed(directory()).encode()),
            "files": {f: seal(folder / f) for f in ("sources.json", "plans.jsonl", "checks.json")}}


def publish(raw, folder, reviewed):
    date.fromisoformat(reviewed)
    require(not folder.exists(), "new output folder required")
    docs = {"reviewed": reviewed, **source.sources(raw)}
    if RELEASE.is_dir():
        prior = sources()
        require(docs["items"] == prior["items"] and docs["links"] == prior["links"],
                "review changed PDF or menu before using the manually checked slot map")
    plans = list(normalized(docs))
    folder.mkdir(parents=True, exist_ok=False)
    write_json(folder / "sources.json", docs)
    write_rows(folder / "plans.jsonl", plans)
    write_json(folder / "checks.json", [rules.audit(p) for p in plans])
    write_json(folder / "coverage.json", manifest(folder))
    return seal(folder / "coverage.json")


def verify(folder=RELEASE):
    path = folder / "coverage.json"
    require(seal(path) == SEAL, "release checksum")
    proof = read_json(path)
    require(proof == manifest(folder), "release drift")
    return proof["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": "mixed_2013_to_2026_examples", "scenario_id": "usc_media_sequences",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "mixed_cohorts_and_prerequisite_discrepancies_no_demand_evidence",
           "artifact_path": "university/catalogs/pathways/usc_media/data/coverage.json"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--raw", type=Path)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--reviewed")
    cli.add_argument("--fetch", action="store_true")
    args = cli.parse_args()
    if args.raw or args.out or args.reviewed or args.fetch:
        require(all((args.raw, args.out, args.reviewed)), "need --raw --out --reviewed")
        if args.fetch:
            source.acquire(args.raw)
        print(publish(args.raw, args.out, args.reviewed))
    else:
        print(packed(verify()))
