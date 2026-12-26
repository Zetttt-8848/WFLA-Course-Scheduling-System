"""Michigan SMTD 2026–27 undergraduate guidance. Offline data by default."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from pathlib import Path

from ...model import digest, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import candidates
from ...verify import require
from ..westwood.proof import seal
from . import audit, parse, policy, source

RELEASE = Path(__file__).parent / "data"
SCHOOL = "umich.edu"
VERSION = "umich-smtd-26-v1"
SEAL = "18f92dd45899f79d66585255210c6d7c8c11e9889deae22ecebbb8d630b2b834"


def directory():
    rows = [p for p in candidates(SCHOOL) if p["unit_ids"] == [policy.SMTD] or
            (p["unit_ids"] == [policy.STAMPS] and p["name"] == policy.INTERARTS)]
    items = {r["name"] if r["unit_ids"] == [policy.SMTD] else "stamps": r for r in rows}
    require(len(items) == len(rows) and set(items) == set(policy.DIRECT.values()) |
            {policy.INTERARTS, "stamps"}, "directory alignment")
    return items


def programs(folder=RELEASE):
    links = read_json(source.CATALOG)
    for name, row in directory().items():
        keys = [k for k, label in policy.DIRECT.items() if label == name]
        urls = [links[k]["site"] for k in keys] or [policy.interarts()["url"]]
        yield {**row, "directory_url": row["url"], "url": urls[0], "keys": keys}


def assign(p, inventory):
    k = p["id"]
    if k in policy.DIRECT:
        anchor, scope = [inventory[policy.DIRECT[k]]["program_id"]], "directory_single"
    elif k in policy.DUAL:
        anchor = [inventory[policy.DIRECT[policy.DUAL[k]]]["program_id"], inventory["Music Education"]["program_id"]]
        scope = "directory_dual"
    else:
        anchor, scope = [], policy.ADDITIONAL[k]
    return {**p, "school_id": SCHOOL, "unit_ids": [policy.SMTD], "program_ids": anchor,
            "program_id": anchor[0] if len(anchor) == 1 else None, "scope": scope}


def load_paths(folder=RELEASE):
    yield from read_rows(folder / "plans.jsonl")


def policies(folder=RELEASE):
    return read_json(folder / "rules.json")


def checks(folder=RELEASE):
    return read_json(folder / "checks.json")


def term_options(year, season, *, folder=RELEASE, key=None):
    """Explicit in-grid labels only. Preserve conditions and lines needing additional information."""
    require(year in range(1, 6) and season in {"fall", "winter"}, "year and term")
    for plan in load_paths(folder):
        if key is not None and plan["id"] != key:
            continue
        for t in plan["terms"]:
            if (year, season) != (t["year"], t["season"]):
                continue
            for case in audit.cases(plan):
                for row in audit.per_term(t, case):
                    yield {"id": plan["id"], "url": plan["url"], "program_ids": plan["program_ids"],
                           "year": year, "season": season, "term_line": t["line"], "case": case, **row}


def support(folder=RELEASE):
    for p in load_paths(folder):
        if p["scope"] != "directory_single":
            continue
        years = {t["year"] for t in p["terms"] if any(x["codes"] for x in t["items"])}
        metrics = ["evidence", "named_list", "sample"]
        if years:
            metrics.append("sample_with_year_code")
        if years == {1, 2, 3, 4}:
            metrics.append("sample_with_four_year_codes")
        for metric in metrics:
            yield metric, p["program_id"], p["url"]
    data = directory()
    for name in (policy.INTERARTS, "stamps"):
        for metric in ("evidence", "named_list"):
            yield metric, data[name]["program_id"], policy.interarts()["url"]


def rules():
    directory_rows = directory()
    joint = {**policy.interarts(), "program_ids": [directory_rows[k]["program_id"] for k in (policy.INTERARTS, "stamps")]}
    return {**policy.policies(), "interarts": joint, "missing": policy.ABSENT}


def manifest(folder):
    meta = read_json(folder / "sources.json")
    date.fromisoformat(meta["reviewed"])
    links = read_json(source.CATALOG)
    docs = list(load_paths(folder))
    keys = {p["id"] for p in docs}
    inventory = directory()
    require(len(docs) == len(keys) == len(links)-len(policy.ABSENT), "plan denominator")
    require(keys == set(policy.DIRECT) | set(policy.DUAL) | set(policy.ADDITIONAL) ==
            {k for k, info in links.items() if info.get("doc")}, "plan mapping")
    require(set(links)-keys == set(policy.ABSENT), "missing source")
    require(all(assign(p, inventory) == p and links[p["id"]]["site"] == p["url"] for p in docs), "source anchors")
    require(meta["sources"] == {p["id"]: p["normalized_text_sha256"] for p in docs}, "document set")
    require(policies(folder) == rules(), "policy drift")
    tests = checks(folder)
    require(tests == [audit.audit(p) for p in docs], "credit or option check changed")
    terms = [t for p in docs for t in p["terms"]]
    slots = [s for t in terms for s in t["items"]]
    references = [r for p in docs for r in p["references"]]
    claims = list(support(folder))
    stats = {"index_titles": len(links), "index_links": sum(bool(v["site"]) for v in links.values()),
             "documents": len(docs), "distinct_texts": len(set(meta["sources"].values())),
             "by_duration": dict(Counter(str(len(p["terms"])) for p in docs)),
             "single_listed": len(policy.DIRECT), "dual": len(policy.DUAL), "separate_advising": len(policy.ADDITIONAL),
             "shared_interarts_ids": 2, "terms": len(terms), "slots": len(slots),
             "by_kind": dict(Counter(x["kind"] for x in slots)),
             "slots_with_course_labels": sum(bool(s["codes"]) for s in slots),
             "course_label_mentions": sum(len(x["codes"]) for x in slots),
             "distinct_course_labels": len({c for x in slots for c in x["codes"]}),
             "term_required_slots": sum(bool(x.get("term_required")) for x in slots),
             "pre_grid_reference_rows": len(references), "teaching_paths": sum(bool(c["teacher"]) for c in tests),
             "pre_grid_substitution_paths": sum(any("substitution" in r for r in p["rules"]) for p in docs),
             "illustrated_row_sum_vs_header": dict(Counter(v["relation"] for rec in tests for v in rec["terms"])),
             "conditional_credit_cases": sum(len(c["scenarios"]) for c in tests),
             "cases_below_min_at_max": sum(s["below_degree_min_even_at_max"] for c in tests for s in c["scenarios"]),
             "directory": {k: len({pid for metric, pid, url in claims if k == metric}) for k in sorted({q[0] for q in claims})}}
    return {"version": VERSION, "school_id": SCHOOL, "reviewed": meta["reviewed"], "summary": stats,
            "directory_digest": digest(packed(inventory).encode()), "index_projection_sha256": seal(source.CATALOG),
            "files": {n: seal(folder/n) for n in ("sources.json", "plans.jsonl", "rules.json", "checks.json")}}


def publish(raw, folder, reviewed):
    date.fromisoformat(reviewed)
    require(not folder.exists(), "new output directory required")
    inv = directory()
    plans = [assign(p, inv) for p in parse.extract_all(raw)]
    tests = [audit.audit(p) for p in plans]
    folder.mkdir(parents=True, exist_ok=False)
    write_rows(folder/"plans.jsonl", plans)
    write_json(folder/"rules.json", rules())
    write_json(folder/"checks.json", tests)
    write_json(folder/"sources.json", {"reviewed": reviewed, "index": source.INDEX, "edition": "2026-27",
               "access": "public_university_links_anonymous_exports", "formatting_check": "t234.docx",
               "sources": {p["id"]: p["normalized_text_sha256"] for p in plans}})
    write_json(folder/"coverage.json", manifest(folder))
    return seal(folder/"coverage.json")


def verify(folder=RELEASE):
    path = folder/"coverage.json"
    require(seal(path) == SEAL, "release checksum")
    report = read_json(path)
    require(report == manifest(folder), "release drift")
    return report["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": "entry_fall_2026_plus_undated_interarts",
           "scenario_id": "smtd_advising", "run_id": VERSION, "evidence_type": "real_partial",
           "status": "reference_only", "coverage": read_json(RELEASE/"coverage.json")["summary"],
           "blocker": "advising_only_program_and_credit_exceptions_no_registration_or_section_evidence",
           "artifact_path": "university/catalogs/pathways/smtd/data/coverage.json"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--raw", type=Path)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--reviewed")
    args = cli.parse_args()
    if args.raw or args.out or args.reviewed:
        require(all((args.raw, args.out, args.reviewed)), "need --raw --out --reviewed")
        print(publish(args.raw, args.out, args.reviewed))
    else:
        print(packed(verify()))
