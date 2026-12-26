"""Rebuild or verify a Cornell undergraduate catalog projection. No registration data."""
from __future__ import annotations

import argparse
from collections import Counter
from decimal import Decimal
from pathlib import Path

from . import parse, earth, extra, proof
from .parse import SCHOOL, VERSION, REVIEW
from ...model import packed, digest, write_json, read_json
from ...verify import require

RELEASE = Path(__file__).with_name("data")
SEAL = "a95458f3d46767a0310dc9d70e8bb52a90960f9d00fc2e5b110cb9c7cc6d6597"


def menus(rows):
    """Keep only a directly following, uninterrupted run. Never imply a complete or interchangeable set."""
    for i, r in enumerate(rows):
        if r["kind"] != "choice":
            continue
        options = []
        previous = r["line"]
        for k in range(i + 1, len(rows)):
            candidate = rows[k]
            if (candidate["line"] != previous + 1 or not candidate["codes"]
                    or candidate["section"] != r["section"] or candidate["kind"] == "embedded"):
                break
            previous += 1
            options.append({key: candidate[key] for key in ("line", "kind", "codes", "cu", "markers")})
        yield {"line": r["line"], "printed_quantity": r["count"], "cu": r["cu"], "following": options,
               "status": "visible_prefix_requires_review"}


def pages(folder=RELEASE):
    refs = proof.directory()
    seen = set()
    for v in proof.load(folder):
        u = v["via"]
        require(u in refs and u != proof.OMITTED and u not in seen, "catalog scope")
        seen.add(u)
        ref = refs[u]
        require(proof.valid(v, ref), "title, degree or URL mismatch")
        result = parse.parse(v["fields"])
        classes = result["classifications"]
        require(len(classes) <= 1, "ambiguous taxonomy")
        codes = sorted({c for r in result["rules"] if r["kind"] != "embedded" for c in r["codes"]})
        for p in result["plans"]:
            terms = p["terms"]
            require(len({(t["year"], t["season"]) for t in terms}) == len(terms), "ambiguous term")
            require(p["balance"] == "exact", "printed total mismatch")
            p["id"] = v["url"] + "#grid-" + str(p["line"])
            p["item_level_check"] = all(t["balance"] == "exact" for t in terms)
            p["scope"] = "major_example"
            if u == parse.ROOT + "architecture-barch/":
                p.update({"scope": "five_year_program", "academic_credits": 154, "nonacademic_pe": 2})
                pe = [item for t in terms for item in t["items"] if "nonacademic" in item["markers"]]
                require(len(pe) == 2 and sum(Decimal(q["cu"]) for q in pe) == p["nonacademic_pe"]
                        and Decimal(p["cu"]) == p["academic_credits"] + p["nonacademic_pe"],
                        "academic versus non-academic hours")
        yield {"school_id": SCHOOL, "program_id": ref["program_id"], "unit_ids": ref["unit_ids"],
               "title": v["title"], "degree": ref["degree"], "directory": u, "url": v["url"],
               "profile": v["profile"], "accessed": REVIEW, "cohort": None, "index_edition": parse.INDEX_EDITION,
               "labels": codes, "named": len(codes) >= 2, "menus": list(menus(result["rules"])), **result}


def programs(folder=RELEASE):
    """Includes the original graduate row for reconciliation only. No addition to undergraduate evidence."""
    directory = proof.directory()
    extras = {d["directory"]: d for d in extra.details()}
    require(extras.keys() <= directory.keys(), "manual program scope")
    sections = {v["directory"]: v for v in pages(folder)}
    for u, ref in directory.items():
        page = sections.get(u)
        out = {k: ref[k] for k in ("school_id", "name", "degree", "unit_ids", "program_id")}
        out.update(directory=u, source=None, named_source=None, extra=None, scope="unresolved")
        if u == proof.OMITTED:
            require(ref["degree"] == "BANA-MS", "graduate status")
            out.update(scope="graduate_excluded", extra=extra.GRADUATE)
        elif page:
            out.update(scope="catalog", source=page["url"], named_source=page["url"] if page["named"] else None,
                       extra=extras.get(u))
            if u.endswith("/italian-ba/"):
                out["named_source"] = extras[u]["url"]
        if ref["program_id"] in {earth.ENGINEERING, earth.AGRICULTURE}:
            require(ref["degree"] in {"ECSAG-BS", "ECSEN-BS"}, "Earth B.S. scope")
            out.update(scope="catalog_and_department" if page else "department",
                       source=out["source"] or earth.URL, named_source=out["named_source"] or earth.URL,
                       extra={"url": earth.URL, "term": None, "overview_only": True})
        yield out


def load_paths(folder=RELEASE):
    """Only explicit school examples with a printed total and complete relative term labels."""
    for page in pages(folder):
        for path in page["plans"]:
            yield {k: page[k] for k in ("school_id", "program_id", "unit_ids", "title", "url", "accessed",
                                        "index_edition", "cohort", "profile")} | path


def term_options(year, season, *, program_id=None, item_level_check=False, folder=RELEASE):
    require(type(year) is int and 1 <= year <= 6 and season in {"fall", "spring", "winter", "summer"}, "term")
    if program_id is not None:
        require(program_id in {d["program_id"] for d in proof.directory().values()}, "program ID")
    for p in load_paths(folder):
        if program_id is not None and program_id != p["program_id"]:
            continue
        if item_level_check and not p["item_level_check"]:
            continue
        for term in p["terms"]:
            if (year, season) == (term["year"], term["season"]):
                yield {k: p[k] for k in ("id", "program_id", "title", "url", "profile", "scope",
                                         "item_level_check", "cohort", "index_edition")} | term


def support(folder=RELEASE):
    for row in programs(folder):
        if row["source"]:
            yield "evidence", row["program_id"], row["source"]
        if row["named_source"]:
            yield "named_list", row["program_id"], row["named_source"]
        if row["scope"] == "catalog_and_department":
            yield "named_list", row["program_id"], earth.URL
    for p in load_paths(folder):
        yield "sample", p["program_id"], p["url"]
        if p["years_with_codes"]:
            yield "sample_with_year_code", p["program_id"], p["url"]
        if {1, 2, 3, 4} <= set(p["years_with_codes"]):
            yield "sample_with_four_year_codes", p["program_id"], p["url"]


def manifest(folder=RELEASE):
    members = list(programs(folder))
    pages_read = list(pages(folder))
    paths = list(load_paths(folder))
    terms = [t for p in paths for t in p["terms"]]
    menu = [m for v in pages_read for m in v["menus"]]
    fields = [r for v in pages_read for r in v["rules"]]
    earth_tracks = list(earth.tracks())
    metadata = [row for row in members if row["scope"] == "graduate_excluded"]
    metrics = {}
    for key, pid, url in support(folder):
        require(url.startswith("https://"), "source")
        metrics.setdefault(key, set()).add(pid)
    require(metrics["sample_with_four_year_codes"] <= metrics["sample_with_year_code"] <= metrics["sample"]
            <= metrics["evidence"] and metrics["named_list"] <= metrics["evidence"], "coverage")
    summary = {
        "primary": len(members), "excluded_graduate": len(metadata), "undergraduate_scope": len(members)-len(metadata),
        "ids": {k: len(s) for k, s in metrics.items()}, "program_scopes": dict(Counter(p["scope"] for p in members)),
        "program_pages": len(pages_read), "source_hosts": dict(Counter(v["url"].split("/")[2] for v in pages_read)),
        "pages_with_taxonomy": sum(bool(p["classifications"]) for p in pages_read),
        "rule_rows": len(fields), "coded_rule_rows": sum(bool(r["codes"]) for r in fields),
        "visible_table_codes": len({c for page in pages_read for c in page["labels"]}),
        "quantified_selections": len(menu), "followed_by_codes": sum(bool(m["following"]) for m in menu),
        "catalog_samples": len(paths), "sample_terms": len(terms),
        "sample_balances": dict(Counter(t["balance"] for t in terms)),
        "sample_years": {p["title"]: p["years_with_codes"] for p in paths},
        "earth_concentrations": len(earth_tracks),
        "earth_concentration_cells": sum(len(t["menu"]) for t in earth_tracks),
        "earth_cells_held": sum(len(t["held"]) for t in earth_tracks),
        "earth_screened_subsets": {
            t["name"]: sum(1 for _ in earth.menu_options(t["name"])) for t in earth_tracks},
    }
    return {"schema": VERSION, "school_id": SCHOOL, "accessed": REVIEW,
            "index_edition": parse.INDEX_EDITION, "program_cohort": None,
            "roots": [parse.ROOT.removesuffix("programs/"), parse.ALT.removesuffix("programs/")],
            "status": "real_partial_reference_only", "source_mode": "public_catalog_index_and_department",
            "originals_sha256": None, "profiles": {str(k): v for k, v in proof.QUERIES.items()},
            "files": proof.seals(folder) | {"earth.json": digest(earth.FILE.read_bytes().replace(b"\r\n", b"\n"))},
            "normalized_sha256": digest(packed([members, pages_read, earth_tracks]).encode()),
            "summary": summary, "excluded": metadata, "earth": {"common": earth.OVERVIEW, "directions": earth_tracks},
            "supplements": list(extra.details()), "no_named_list": [r["program_id"] for r in members
                                                                    if r["source"] and not r["named_source"]]}


def verify(folder=RELEASE):
    snapshot = folder / "coverage.json"
    require(digest(snapshot.read_bytes().replace(b"\r\n", b"\n")) == SEAL, "manifest checksum")
    expected = read_json(snapshot)
    require(proof.seals(folder).items() <= expected["files"].items(), "table fields")
    report = manifest(folder)
    require(report == expected, "changed program evidence")
    return report["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": "2026-27_index_mixed_or_undated_programs",
           "scenario_id": "cornell_curriculum_projection", "run_id": VERSION,
           "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "scope_limited_examples_and_unconfirmed_cohorts",
           "artifact_path": "university/catalogs/pathways/cornell/data/coverage.json"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--from-index", type=Path)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--name")
    args = cli.parse_args()
    if args.from_index:
        if not args.out:
            cli.error("--out required")
        proof.save(args.out, proof.rebuild(args.from_index))
        write_json(args.out / "coverage.json", manifest(args.out))
    elif args.out:
        require(not args.out.exists(), "choose a new path")
        write_json(args.out, manifest())
    elif args.name:
        for item in pages():
            if args.name.casefold() in item["title"].casefold():
                print(packed(item))
    else:
        print(packed(verify()))
