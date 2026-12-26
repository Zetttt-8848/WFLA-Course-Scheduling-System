"""Cross-edition weekly load proxies for UCLA course lists. No student or section estimates."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import re

from ...model import digest, packed, read_json, write_json, read_rows, write_rows
from ...verify import require
from ..westwood import records as west
from ..westwood.source import SCHOOL, REVIEW, TERM
from . import course, examples, proof, targets

VERSION = "westwood-load-v1"
RELEASE = Path(__file__).parent / "data"
SEAL = "6e260a96de58c2e0dc97965df5fd0a809b74284580c36d466e4934a7d19d281d"


def courses(folder=RELEASE):
    """2026-27 published undergraduate course pages keyed by the literal catalog code."""
    rows = list(proof.read(folder))
    result = {r["code"]: r for r in rows}
    require(len(rows) == len(result), "duplicate course")
    return result


def quarters(folder=RELEASE):
    """All source columns including empty columns, with an explicit reason per skipped item."""
    yield from examples.quarters(courses(folder))


def pairs(folder=RELEASE):
    """Pairs of unambiguous, comparable labels within one template and relative quarter only."""
    yield from examples.pairs(courses(folder))


def workload(codes, folder=RELEASE):
    """For independent checks. Unknown or repeated labels are errors and an empty list gives None."""
    lookup = courses(folder)
    return examples.workload([lookup[c] for c in codes])


def groups(folder=RELEASE):
    """A compact view of every template column with at least two comparable labels."""
    for q in quarters(folder):
        if len(q["eligible_codes"]) >= 2:
            yield {k: q[k] for k in ("template_id", "program_id", "family", "template_period", "url", "locator",
                   "year", "season", "season_origin", "source_load_check", "all_positions_aligned", "eligible_codes",
                   "weekly", "listed_subset_term")} | {
                "positions": [s["position"] for s in q["items"] if s["issue"] is None],
                "other_positions": len(q["items"]) - len(q["eligible_codes"])}


def course_links(folder=RELEASE):
    """Join by URL as well as exact version. A matching code alone never substitutes for a prior edition."""
    lookup = courses(folder)
    for p in west.catalog():
        for ref in west.courses(p):
            if ref["code"] not in lookup:
                continue
            page = lookup[ref["code"]]
            match = (ref["course_url"], ref["version"]) == (page["url"], page["version"])
            yield {**ref, "observed_version": page["version"], "observed_url": page["url"],
                   "match": "exact_version" if match else "label_only"}


def _summary(rows):
    count = lambda values: dict(Counter(values))
    names = [c["code"] for c in rows.values()]
    profile = {k: examples.workload([v]) for k, v in rows.items()}
    components = [a for c in rows.values() for a in c["activities"]]
    total = {k: v for k, v in profile.items() if v["reported_total_minutes"]}
    unknown = [c for c in names if not profile[c]["contact_minutes"]]
    rules = [r for c in rows.values() for r in c["relationships"]]
    return {"codes": len(rows), "version_counts": count(c["version"] for c in rows.values()),
            "level_counts": count(c["level"] for c in rows.values()),
            "fixed_units": sum(bool(c["units"]) and c["units"][0] == c["units"][1] for c in rows.values()),
            "formats": len(components), "format_counts": count(a["activity"] for a in components),
            "mode_counts": count(a["mode"] or "unknown" for a in components),
            "duration_bases": count(a["basis"] for a in components),
            "conditional": sum(a["conditional"] for a in components),
            "contact_known": len(rows) - len(unknown), "missing_contact": unknown,
            "outside_known": sum(bool(v["outside_minutes"]) for v in profile.values()),
            "reported_total_known": len(total),
            "total_not_equal_to_norm": [k for k, v in total.items()
                                        if v["normative_minutes"] and v["reported_total_minutes"] != v["normative_minutes"]],
            "relationship_courses": sum(bool(c["relationships"]) for c in rows.values()),
            "relationships": count(r["kind"] for r in rules),
            "relationship_label_bundles": sum(len(list(course.bundles(r["root"]))) for r in rules),
            "flags": count(k for row in rows.values() for k in row["text_flags"])}


def _columns(rows):
    cells = [s for q in rows for s in q["items"]]
    valid = [c for c in cells if c["issue"] is None]
    multi = [q for q in rows if len(q["eligible_codes"]) >= 2]
    paired = [q for q in multi if q["weekly"]["reported_total_minutes"]]
    return {"templates": len({q["template_id"] for q in rows}), "program_ids": len({q["program_id"] for q in rows}),
            "columns": len(rows), "positions": len(cells), "position_status": dict(Counter(
                s["issue"] or "comparable" for s in cells)), "comparable_positions": len(valid),
            "distinct_comparable_codes": len({s["code"] for s in valid}),
            "positions_with_confirmed_units": sum(s["unit_match"] is True for s in valid),
            "posting_flags_for_comparable": dict(Counter(s["posting_status"] for s in valid)),
            "columns_at_least_one": sum(bool(q["eligible_codes"]) for q in rows),
            "columns_at_least_two": len(multi), "ids_at_least_two": len({q["program_id"] for q in multi}),
            "multi_with_contact": sum(bool(q["weekly"]["contact_minutes"]) for q in multi),
            "multi_with_outside": sum(bool(q["weekly"]["outside_minutes"]) for q in multi),
            "multi_with_both": len(paired), "multi_with_all_listed": sum(bool(q["listed_subset_term"]) for q in multi),
            "multi_with_both_and_listed": sum(bool(q["listed_subset_term"]) for q in paired),
            "multi_all_positions": sum(q["all_positions_aligned"] for q in multi),
            "multi_all_positions_with_both": sum(q["all_positions_aligned"] for q in paired),
            "multi_all_positions_with_both_and_listed": sum(q["all_positions_aligned"] and bool(q["listed_subset_term"])
                                                          for q in paired)}


def manifest(folder=RELEASE):
    index = read_json(folder / "selection.json")
    selected = {r["code"]: r["reasons"] for r in index["selected"]}
    reasons = targets.candidates()
    require(set(reasons) == set(selected) | set(index["unmatched"]) and
            not set(selected).intersection(index["unmatched"]) and
            all(reasons[k] == v for k, v in selected.items()), "selection changed")
    require(set(targets.ALIASES.values()) == set(targets.SUBJECT_LINES), "subject verification missing")
    lookup = courses(folder)
    require(list(lookup) == sorted(selected), "course ordering changed")
    for c in lookup.values():
        require(re.fullmatch(r"[0-9a-f]{64}", c["source_sha256"]) and c["version"].startswith("2026.")
                and c["level"].startswith("Undergraduate "), "wrong course edition")
        for a in c["activities"]:
            lo, hi = a["min_minutes"], a["max_minutes"]
            require((lo is None and hi is None) or (0 <= lo <= hi <= 60 * 168 and (lo > 0 or a["conditional"])),
                    "unusable duration")
    refs = list(course_links(folder))
    rows = list(examples.quarters(lookup))
    pairs_by_status = list(examples.pairs(lookup))
    compact = list(groups(folder))
    require(read_rows(folder / "groups.jsonl") == compact, "changed example columns")
    summary = {"target_labels": len(reasons), "target_by_source": dict(Counter(
        k for kinds in reasons.values() for k in kinds)), "missing_targets": index["unmatched"],
        "catalog": _summary(lookup), "degree_links": dict(Counter(r["match"] for r in refs)),
        "degrees_with_exact_version": len({r["slug"] for r in refs if r["match"] == "exact_version"}),
        "columns": _columns(rows),
        "by_family": {kind: _columns([q for q in rows if q["family"] == kind]) for kind in
                      ("engineering", "transfer", "tassels")},
        "pairs": len(pairs_by_status), "distinct_unordered_pairs": len({tuple(sorted(p["codes"])) for p in pairs_by_status}),
        "pairs_both_listed": sum(p["both_listed"] for p in pairs_by_status),
        "pairs_listed_and_total": sum(p["both_listed"] and bool(p["weekly"]["reported_total_minutes"])
                                      for p in pairs_by_status)}
    return {"version": VERSION, "school_id": SCHOOL, "reviewed": REVIEW, "course_edition": TERM,
            "time_unit": "minutes_per_week", "status": "catalog_and_cross_edition_proxy_only",
            "focus_degree_slugs": sorted(targets.FOCUS), "aliases": targets.ALIASES, "policy": targets.POLICY,
            "course_fields": list(course.FIELDS), "relationship_refs": ["position", "order", "code", "version", "path"],
            "relationship_types": course.RELATIONS, "template_sha256": digest(packed(list(examples.templates())).encode()),
            "posting_sha256": digest(packed([p for p in targets.samueli() if p["role"] == "tentative"]).encode()),
            "degree_links_sha256": digest(packed(refs).encode()),
            "files": {f.name: proof.seal(f) for f in [*proof.files(folder), folder / "groups.jsonl"]}, "summary": summary}


def publish(folder):
    path = folder / "coverage.json"
    require(not path.exists() and not (folder / "groups.jsonl").exists(), "output exists")
    write_rows(folder / "groups.jsonl", list(groups(folder)))
    write_json(path, manifest(folder))
    return proof.seal(path)


def verify(folder=RELEASE):
    path = folder / "coverage.json"
    require(proof.seal(path) == SEAL, "coverage seal changed")
    expected = read_json(path)
    for name, sha in expected["files"].items():
        require(proof.seal(folder / name) == sha, "data seal changed")
    require(expected == manifest(folder), "course or template checks changed")
    return expected["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": TERM, "scenario_id": "westwood_course_load",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "nominal_hours_and_cross_edition_labels_do_not_identify_sections_or_work_per_day",
           "artifact_path": "university/catalogs/pathways/westwood_load/data/coverage.json"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--from-directory", default=RELEASE, type=Path)
    operation = cli.add_mutually_exclusive_group()
    operation.add_argument("--publish", action="store_true")
    operation.add_argument("--template")
    operation.add_argument("--code")
    args = cli.parse_args()
    if args.publish:
        print(publish(args.from_directory))
    elif args.template:
        for q in quarters(args.from_directory):
            if q["template_id"] == args.template:
                print(packed(q))
    elif args.code:
        print(packed(courses(args.from_directory)[args.code]))
    else:
        print(packed(verify(args.from_directory)))
