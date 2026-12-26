"""UCLA undergraduate degree trees and source-version reconciliation."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from pathlib import Path
import re

from ...model import digest, packed, read_json, write_json
from ...plans.collect import candidates
from ...verify import require
from . import proof, rules, source, tree
from .source import REVIEW, SCHOOL, TERM, VERSION

RELEASE = source.RELEASE / "data"
SEAL = "1071fc7b420181b003aeab0fdaefc3fa774ed246e03caa805bf64df4257aaa87"
NOT_ACTIVE_MATCH = {
    "0122": "discontinued_2026_fall_name_effective_conflict",
    "0207": "discontinued_2026_summer",
    "051D": "same_title_different_code",
    "0902": "catalog_only_theater",
    "0932": "catalog_only_world_arts_and_cultures",
}
UNMATCHED_OLD = {
    "0708": ("department_only_effective_conflict", rules.EEB),
    "0510": ("department_only_code_mismatch", rules.LING),
    "00J5": ("missing_separate_school_specific_program", None),
}


def directory():
    records = candidates(SCHOOL)
    require(len(records) == 143 and all(r["url"] == rules.REGISTRAR for r in records), "new directory")
    exact = {(r["code"], r["name"]): r for r in records}
    require(len(records) == len(exact), "ambiguous program key")
    return exact


def catalog(folder=RELEASE):
    """All 145 reviewed undergraduate catalog pages. Separate any conflict from the legacy denominator."""
    refs = directory()
    for row in proof.programs(folder):
        ref = refs.get((row["code"], row["title"]))
        require(bool(ref) != (row["code"] in NOT_ACTIVE_MATCH), "crosswalk needs review")
        yield {**row, "program_id": ref["program_id"] if ref else None, "unit_ids": ref["unit_ids"] if ref else [],
               "school_id": SCHOOL, "term": TERM, "relation": NOT_ACTIVE_MATCH.get(row["code"], "title_and_code"),
               "status": "published_catalog_only"}


def courses(program):
    """Positions refer to the tree in the supplied edition, not to a curriculum year or teaching quarter."""
    for section in program["root"]:
        for group in tree.walk([section]):
            for n, order, code, edition, path in group["labels"]:
                yield {"program_id": program["program_id"], "slug": program["slug"], "stage": section["label"],
                       "key": group["key"], "position": n, "order": order, "code": code, "version": edition,
                       "year": int(edition[:4]), "course_url": source.HOST + path, "source": program["url"]}


def _named(page):
    return len({c["code"] for c in courses(page) if c["stage"] not in
                {"Honors Program", "Computing Specialization"}}) >= 2


def programs(folder=RELEASE):
    """Original 143 ID view. Unresolved general-L&S Public Health BS does not inherit the other BS."""
    seen = set()
    refs = directory()
    for row in catalog(folder):
        if not row["program_id"]:
            continue
        pid = row["program_id"]
        old = refs[(row["code"], row["title"])]
        require(pid == old["program_id"] and pid not in seen, "ambiguous link")
        seen.add(pid)
        yield {**old, "page": row, "source": row["url"], "named": _named(row), "relation": row["relation"],
               "status": "reference_only"}
    for old in refs.values():
        if old["program_id"] in seen:
            continue
        relation, url = UNMATCHED_OLD[old["code"]]
        yield {**old, "page": None, "source": url, "named": old["code"] == "0708", "relation": relation,
               "status": "review_only" if url else "unresolved"}


def support(folder=RELEASE):
    for row in programs(folder):
        if row["source"]:
            yield "evidence", row["program_id"], row["source"]
            if row["named"]:
                yield "named_list", row["program_id"], row["source"]
        if row["code"] == "0708":
            yield "evidence", row["program_id"], rules.ANNOUNCE


def _audit(nodes, prefix=""):
    for n, node in enumerate(nodes, 1):
        require(node["key"] == prefix + str(n), "container path")
        require(node["label"] is None or node["label"] in tree.LABELS, "unreviewed heading")
        direct = node["labels"]
        for i, (loc, _, code, version, path) in enumerate(direct, 1):
            require(i == loc and tree.CODE.fullmatch(code) and path ==
                    f"/course/{version[:4]}/" + re.sub("[^A-Z0-9]", "", code), "reference identity")
        if item := node["instruction"]:
            op, amount = item
            require(op in {"pick", "all", "reported_units", "min_units", "series", "reported_courses"}
                    and amount > 0, "instruction")
            if op in {"pick", "all"}:
                require(not node["children"] and not node["set_based"] and not node["dynamic_sets"]
                        and amount <= len(direct) and (op == "pick" or amount == len(direct)), "not a flat group")
        _audit(node["children"], node["key"] + ".")


def manifest(folder=RELEASE):
    directory_rows = list(programs(folder))
    pages = list(catalog(folder))
    require(len(pages) == 145 and len(directory_rows) == 143, "release scope")
    for p in pages:
        _audit(p["root"])
    menu = read_json(folder / "index.json")
    required = {p["slug"] for p in pages if p["program_id"]}
    require(len(required) == 140 and len({p["program_id"] for p in pages if p["program_id"]}) == 140, "strict matches")
    groups = [g for p in pages for g in tree.walk(p["root"])]
    labels = [e for p in pages for e in courses(p)]
    code_years, page_years = defaultdict(set), defaultdict(set)
    for e in labels:
        code_years[e["code"]].add(e["year"])
        page_years[e["slug"]].add(e["year"])
    numbered = [g for g in groups if g["instruction"]]
    ready = [g for g in groups if tree.choice_count(g) is not None]
    by_slug = {p["slug"]: p for p in pages}
    cs, eco = [by_slug[r["slug"]] for r in (rules.CS, rules.ECON)]
    cs_blocks = list(rules.cs_choices(cs))
    eco_blocks = list(rules.econ_choices(eco))
    metrics = {
        "directory_ids": len(directory_rows), "catalog_urls": len(pages), "strict_matches": len(required),
        "sitemap_rows": menu["major_url_rows_in_part"], "sitemap_unique": menu["unique_major_slugs_in_part"],
        "degrees": dict(Counter(p["degree"] for p in pages)),
        "division": dict(Counter(p["org"][1] for p in pages)), "subunit_labels": len({p["org"][2] for p in pages}),
        "division_and_subunit": len({tuple(p["org"]) for p in pages}),
        "directory_evidence": sum(bool(r["source"]) for r in directory_rows),
        "directory_named": sum(r["named"] for r in directory_rows),
        "strict_named": sum(r["named"] and bool(r["page"]) for r in directory_rows),
        "unmatched_directory": [r["code"] for r in directory_rows if not r["page"]],
        "catalog_pages_with_tree": sum(bool(p["root"]) for p in pages),
        "catalog_pages_with_direct_labels": len(page_years),
        "catalog_named": sum(_named(p) for p in pages), "root_headings": dict(Counter(
            g["label"] for p in pages for g in p["root"])), "groups": len(groups),
        "policy_blocks": {k: dict(Counter(item["type"] for p in pages for item in p[k]))
                          for k in ("entry_to_the_major", "enrollment_rules")},
        "set_based_groups": sum(g["set_based"] for g in groups), "dynamic_set_count": sum(len(g["dynamic_sets"]) for g in groups),
        "recognized_instructions": len(numbered),
        "instruction_types": dict(Counter(g["instruction"][0] for g in numbered)),
        "expandable_local_groups": len(ready), "expandable_types": dict(Counter(g["instruction"][0] for g in ready)),
        "pages_with_local_options": sum(any(tree.choice_count(g) is not None for g in tree.walk(p["root"])) for p in pages),
        "direct_references": len(labels), "distinct_codes": len(code_years),
        "distinct_linked_urls": len({r["course_url"] for r in labels}),
        "reference_years": dict(Counter(str(r["year"]) for r in labels)),
        "reference_codes_in_multiple_editions": sum(len(years) > 1 for years in code_years.values()),
        "pages_with_past_references": sum(min(years) < 2026 for years in page_years.values()),
        "pages_with_only_past_references": sum(max(years) < 2026 for years in page_years.values()),
        "cs_partial_choices": len(cs_blocks),
        "cs_partial_choices_open_130_or_132": sum(bool(v["additional_at_least_one_of"]) for v in cs_blocks),
        "econ_partial_choices": len(eco_blocks), "eeb_lower_department_choices": sum(1 for _ in rules.biology_lower())}
    return {"version": VERSION, "school_id": SCHOOL, "term": TERM, "reviewed": REVIEW,
            "status": "real_partial_catalog_only", "public_rules": rules.PUBLIC_CHECKS, "label_columns": list(tree.FORMAT),
            "field_map": {"tree": "pageContent.curriculumStructure.container", "references": "relationship",
                          "org": ["parent_academic_org", "academic_org", "sub_academic_org"]},
            "files": {p.name: proof.seal(p) for p in proof.files(folder)},
            "crosswalk_sha256": digest(packed(directory_rows).encode()),
            "unmatched_old": {k: list(v) for k, v in UNMATCHED_OLD.items()}, "catalog_only": NOT_ACTIVE_MATCH,
            "reviewed_fragments": {"cs": rules.CS, "econ": rules.ECON, "eeb": rules.BIOLOGY}, "summary": metrics}


def verify(folder=RELEASE):
    path = folder / "coverage.json"
    require(proof.seal(path) == SEAL, "manifest checksum")
    published = read_json(path)
    require({p.name: proof.seal(p) for p in proof.files(folder)} == published["files"], "degree checksum")
    report = manifest(folder)
    require(report == published, "directory or rule changes")
    return report["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": TERM, "scenario_id": "westwood_degree_trees",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "catalog_versions_are_not_section_schedules_or_eligibility",
           "artifact_path": "university/catalogs/pathways/westwood/data/coverage.json"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--from-directory", type=Path, default=RELEASE)
    cli.add_argument("--name")
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    if args.out:
        require(not args.out.exists(), "choose new path")
        write_json(args.out, manifest(args.from_directory))
    elif args.name:
        for row in catalog(args.from_directory):
            if args.name.lower() in row["title"].lower():
                print(packed(row))
    else:
        print(packed(verify(args.from_directory)))
