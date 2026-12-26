"""USC Thornton degree charts and paired requirement tables, by actual catalogue year."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from ...model import digest, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import candidates
from ...verify import require
from ..westwood.proof import seal
from . import source, grid, requirements, rules, checks

SCHOOL = "usc.edu"
UNIT = "USC Thornton School of Music"
RELEASE = Path(__file__).parent / "data"
VERSION = "usc-thornton-v1"
SEAL = "649898e75521d440ae1ce9ebf810ae2dbe5f061bca38a568f18f99114e766111"
METRICS = ("evidence", "named_list", "sample", "sample_with_year_code", "sample_with_four_year_codes")


def directory():
    return {q["name"]: q for q in candidates(SCHOOL) if q["identity"] == UNIT}


def metadata(folder=RELEASE):
    return read_json(folder / "sources.json")


def _link(data, plan):
    refs = data["items"]
    hits = [r for r in refs if r["filename"] == plan["file"]]
    found = {r["filename"] for h in hits for r in refs
             if h["table_line"] == r["table_line"] and r["kind"] == "requirements"}
    require(len(found) == 1, "one sheet per plan")
    key, = found
    ref = data["documents"][plan["file"]]
    require(ref["catalogue_year"] == data["documents"][key]["catalogue_year"], "unpaired catalogue years")
    return {"sheet_file": key, "catalogue_year": ref["catalogue_year"],
            "index_titles": [r["index_title"] for r in hits]}


def load_paths(folder=RELEASE, *, year=None):
    data = metadata(folder)
    refs = directory()
    for p in read_rows(folder / "plans.jsonl"):
        doc = data["documents"][p["file"]]
        if year and doc["catalogue_year"] != year:
            continue
        pid = refs[doc["name"]]
        yield {**p, **_link(data, p), "name": pid["name"], "program_id": pid["program_id"],
               "id": "usc-thornton-"+p["file"].removesuffix(".pdf").lower(), "unit_ids": pid["unit_ids"],
               "url": doc["url"], "title": doc["title"], "school_id": SCHOOL, "status": "catalogue_sample"}


def sheets(folder=RELEASE):
    refs = directory()
    data = metadata(folder)
    for row in read_rows(folder / "sheets.jsonl"):
        doc = data["documents"][row["file"]]
        p = refs[doc["name"]]
        yield {**row, "name": doc["name"], "title": doc["title"], "url": doc["url"],
               "catalogue_year": doc["catalogue_year"], "program_id": p["program_id"]}


def term_options(year, season, *, catalogue_year=None, program_id=None, folder=RELEASE):
    """year is 1 to 4. A catalogue cohort does not imply actual offerings in subsequent years."""
    for plan in load_paths(folder, year=catalogue_year):
        if program_id and plan["program_id"] != program_id:
            continue
        for term in plan["terms"]:
            if (term["year"], term["season"]) == (year, season):
                yield {k: plan[k] for k in ("id", "program_id", "name", "catalogue_year", "title",
                                           "url", "file", "sheet_file")} | term


def annotations(folder=RELEASE):
    return rules.reviewed(metadata(folder))


def audit(folder=RELEASE):
    return checks.audit(list(load_paths(folder)), list(sheets(folder)))


def support(folder=RELEASE):
    for path in load_paths(folder):
        checks.year_checks(path)
        for metric in METRICS:
            yield metric, path["program_id"], path["url"]
    for sheet in sheets(folder):
        yield "evidence", sheet["program_id"], sheet["url"]
        if len({r["label"] for r in sheet["semester_rows"] if r["kind"] == "course"}) >= 2:
            yield "named_list", sheet["program_id"], sheet["url"]


def programs(folder=RELEASE):
    links = defaultdict(lambda: defaultdict(set))
    for metric, pid, url in support(folder):
        links[pid][metric].add(url)
    for p in directory().values():
        if p["program_id"] in links:
            yield {**p, "support": {k: sorted(v) for k, v in links[p["program_id"]].items()}}


def _counts(plans, records):
    terms = [t for p in plans for t in p["terms"]]
    slots = [v for t in terms for v in t["items"]]
    rows = [r for s in records for r in s["semester_rows"]]
    return {"plans": len(plans), "sheets": len(records), "program_ids": len({p["program_id"] for p in plans}),
            "terms": len(terms), "slots": len(slots), "kind": dict(Counter(s["kind"] for s in slots)),
            "at_least_two_named_slots": sum(sum(i["kind"] in grid.NAMED for i in t["items"]) >= 2 for t in terms),
            "printed_unit_checks": sum(sum(i["units"][0] for i in t["items"] if i["units"]) == t["total"]
                                       for t in terms),
            "milestones_no_number": sum(i["units"] is None for i in slots),
            "individual_instruction": sum("individual_instruction" in i["flags"] for i in slots),
            "biennial_prescribed": sum(grid.BOLD_NOTE in i["flags"] for i in slots),
            "groups": sum(len(s["groups"]) for s in records), "semester_rows": len(rows),
            "prerequisite_rows": sum(bool(s["prerequisite_labels"]) for s in rows),
            "sheet_biennial_rows": sum("Biennial" in s["semester"] for s in rows)}


def manifest(folder):
    docs = metadata(folder)
    plans = list(load_paths(folder))
    tables = list(sheets(folder))
    pids = {p["program_id"] for p in plans}
    require({p["sheet_file"] for p in plans} == {t["file"] for t in tables}, "unpaired requirements")
    require({p["file"] for p in plans+tables} == docs["documents"].keys(), "PDF scope")
    require(len(plans)+len(tables) == len(docs["documents"]), "duplicate PDFs")
    require({t["program_id"] for t in tables} == pids, "unmatched degree IDs")
    verify_notes = annotations(folder)
    signal = audit(folder)
    require(signal == read_json(folder / "audit.json"), "cross checks")
    require(verify_notes == read_json(folder / "conditions.json"), "manual note drift")
    overall = _counts(plans, tables)
    by_year = {}
    for year in sorted({p["catalogue_year"] for p in plans}):
        by_year[str(year)] = _counts([p for p in plans if p["catalogue_year"] == year],
                                     [t for t in tables if t["catalogue_year"] == year])
    missing = sorted(p["name"] for p in directory().values() if p["program_id"] not in pids)
    summary = {"directory_ids": len(directory()), "matched_ids": len(pids),
               "index_tables": len({r["table_line"] for r in docs["items"]}),
               "index_links": len(docs["items"]), "distinct_pdfs": len(docs["documents"]),
               "overall": overall, "catalogue_year": by_year, "signals": signal["warning_types"],
               "manual_rules": sum(map(len, verify_notes.values()))}
    return {"version": VERSION, "school_id": SCHOOL, "reviewed": docs["reviewed"], "summary": summary,
            "missing": missing, "status": "paired_sample_and_partial_requirements",
            "directory_sha256": digest(packed(directory()).encode()),
            "files": {f: seal(folder / f) for f in
                      ("sources.json", "conditions.json", "plans.jsonl", "sheets.jsonl", "audit.json")}}


def publish(raw, folder, reviewed):
    require(not folder.exists(), "fresh directory required")
    date.fromisoformat(reviewed)
    docs, spans = source.sources(raw)
    notes = rules.reviewed(docs)
    paths, refs = [], []
    for code, doc in sorted(docs["documents"].items()):
        if doc["kind"] == "plan":
            paths.append(grid.plan(code, spans[code]))
        else:
            refs.append(requirements.extract(code, spans[code]))
    folder.mkdir(parents=True)
    write_json(folder / "sources.json", {"reviewed": reviewed, **docs})
    write_rows(folder / "plans.jsonl", paths)
    write_rows(folder / "sheets.jsonl", refs)
    write_json(folder / "conditions.json", notes)
    write_json(folder / "audit.json", audit(folder))
    write_json(folder / "coverage.json", manifest(folder))
    return seal(folder / "coverage.json")


def verify(folder=RELEASE):
    path = folder / "coverage.json"
    require(seal(path) == SEAL, "release digest")
    data = read_json(path)
    require(data == manifest(folder), "source or audit changed")
    return data["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": "2026-27_and_2025-26_organ", "scenario_id": "usc_thornton_music",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "chart_sheet_differences_and_unconfirmed_term_availability",
           "artifact_path": "university/catalogs/pathways/thornton/data/coverage.json"}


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
