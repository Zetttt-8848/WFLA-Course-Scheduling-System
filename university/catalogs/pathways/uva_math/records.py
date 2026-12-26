"""UVA Mathematics public undergraduate section evidence, guide and rule checks."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from pathlib import Path

from ...model import digest, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import candidates
from ...verify import require
from ..westwood.proof import seal
from . import scenario, source

SCHOOL = "virginia.edu"
VERSION = "uva-math-v1"
RELEASE = Path(__file__).parent / "data"
SEAL = "7d9b50b7a22b2f6e140255b3a8d04e5ba18c0891c4e6ea727f3e1162f211814e"


def directory():
    rows = [p for p in candidates(SCHOOL) if p["name"] == "Mathematics"]
    require(len(rows) == 1, "Mathematics directory")
    return rows[0]


def programs(folder=RELEASE):
    p = directory()
    yield {**p, "directory_url": p["url"], "url": source.URLS["policy"], "guide_url": source.URLS["guide"],
           "optional_distinguished_major": source.URLS["dmp"]}


def sources(folder=RELEASE):
    return read_json(folder / "sources.json")["items"]


def guide(folder=RELEASE):
    return read_json(folder / "guide.json")


def sections(term=None, *, folder=RELEASE):
    """Use (term, class_id); the ID is not unique across terms."""
    require(term is None or term in source.TERMS.values(), "unknown term")
    for row in read_rows(folder / "sections.jsonl"):
        if term is not None and term != row["term"]:
            continue
        yield {**row, "school_id": SCHOOL, "url": source.URLS[row["source"]],
               "snapshot_url": source.URLS["snapshot"] if row.get("snapshot_line") else None}


def meetings(term=None, *, folder=RELEASE):
    for row in sections(term, folder=folder):
        blocks = row.pop("meetings")
        for i, block in enumerate(blocks):
            yield {**row, "class_line": row["line"], "meeting": i+1, "source": row["url"], **block}


def support(folder=RELEASE):
    p = directory()
    yield "evidence", p["program_id"], source.URLS["policy"]
    yield "named_list", p["program_id"], source.URLS["dmp"]
    # The thesis sequence is a milestone, not a sample plan. Our DMP experiment is not a curriculum.


def rotation_check(rows, guide_data):
    """Full guide to label concordance. Year-specific markers denote plans, not guarantees."""
    checks = []
    for label in guide_data["courses"]:
        code = label["course"]
        known = label["rotation"]
        record = {k: label[k] for k in ("course", "topic", "notation", "rotation_line")}
        for term in source.TERMS.values():
            count = sum(r["course"] == code and r["term"] == term and r["component"] == "Lecture" for r in rows)
            if int(code[-4:]) >= 5000:
                state = "out_of_undergraduate_scope"
                count = None
            elif label["topic"]:
                state = "topic_identity_not_inferred"
            elif term in known or term.split("_")[1] in known:
                state = "listed" if count else "not_in_snapshot"
            else:
                state = "other_or_unspecified_window"
            record[term] = {"status": state, "lecture_sections": count}
        checks.append(record)
    return checks


def _summary(term, rows, catalog, evidence):
    roster = [r for r in rows if r["term"] == term]
    classes = {r["class_id"] for r in roster}
    require(len(classes) == len(roster), "duplicate class number in term")
    require(all(1000 <= int(r["course"][-4:]) < 5000 for r in roster), "level")
    require(all(r["meetings"] and r["capacity"] is not None for r in roster), "partial meeting")
    counts = Counter(r["component"] for r in roster)
    independent = evidence["independent_counts"][term]
    minutes = Counter(str(sum(b["minutes"]*len(b["days"]) for b in r["meetings"])) for r in roster
                      if r["component"] == "Lecture")
    return {"term": term, "coded_courses": len({r["course"] for r in roster}),
            "timed_sections": len(roster), "components": dict(counts),
            "other_independent_counts_only": independent,
            "within_subject_section_denominator": len(roster)+sum(independent.values()),
            "meeting_rows": sum(len(r["meetings"]) for r in roster),
            "single_date_rows": sum(b["single_date"] for r in roster for b in r["meetings"]),
            "lecture_week_minutes": dict(minutes),
            "guide_concordance": dict(Counter(g[term]["status"] for g in catalog))}


def manifest(folder):
    docs = read_json(folder / "sources.json")
    require({d["key"]: d["url"] for d in docs["items"]} == source.URLS, "source URLs")
    g = guide(folder)
    rows = list(sections(folder=folder))
    evidence = read_json(folder / "checks.json")
    catalog = rotation_check(rows, g)
    require(catalog == evidence["concordance"], "guide alignment")
    experiment = scenario.run(rows, g)
    require(experiment == read_json(folder / "dmp.json"), "experiment drift")
    course_rows = g["courses"]
    summary = {"linked_programs": 1, "sources": len(docs["items"]), "sample_plans": 0,
               "guide_labels": len(course_rows), "guide_distinct_numbers": len({r["course"] for r in course_rows}),
               "matrix_rows": sum(r["rule_line"] is not None for r in course_rows),
               "edge_kinds": dict(Counter(e["kind"] for r in course_rows for e in (r["edges"] or []))),
               "explicit_proof_flags": sum(bool(r["proof_background"]) for r in course_rows),
               "terms": [_summary(t, rows, catalog, evidence) for t in source.TERMS.values()],
               "dmp_conditional_outcomes": experiment["scenarios"]}
    return {"version": VERSION, "school_id": SCHOOL, "reviewed": docs["reviewed"], "summary": summary,
            "directory_sha256": digest(packed(directory()).encode()),
            "files": {n: seal(folder / n) for n in ("sources.json", "sections.jsonl", "guide.json",
                                                    "checks.json", "dmp.json")}}


def publish(raw, folder, reviewed):
    date.fromisoformat(reviewed)
    require(not folder.exists(), "fresh folder required")
    docs, rows, g, checks = source.extract(raw, reviewed)
    checks["concordance"] = rotation_check(rows, g)
    folder.mkdir(parents=True, exist_ok=False)
    write_json(folder / "sources.json", {"reviewed": reviewed, "items": docs})
    write_rows(folder / "sections.jsonl", rows)
    write_json(folder / "guide.json", g)
    write_json(folder / "checks.json", checks)
    write_json(folder / "dmp.json", scenario.run(rows, g))
    write_json(folder / "coverage.json", manifest(folder))
    return seal(folder / "coverage.json")


def verify(folder=RELEASE):
    path = folder / "coverage.json"
    require(seal(path) == SEAL, "release checksum")
    report = read_json(path)
    require(report == manifest(folder), "course or curriculum drift")
    return report["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": "fall_2026_and_spring_2027", "scenario_id": "uva_math_guide_sections",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "no_actual_demand_component_link_authority_or_available_seat_count",
           "artifact_path": "university/catalogs/pathways/uva_math/data/coverage.json"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--raw", type=Path, nargs="+")
    cli.add_argument("--out", type=Path)
    cli.add_argument("--reviewed")
    args = cli.parse_args()
    if args.raw or args.out or args.reviewed:
        require(all((args.raw, args.out, args.reviewed)), "require --raw --out --reviewed")
        print(publish(args.raw, args.out, args.reviewed))
    else:
        print(packed(verify()))
