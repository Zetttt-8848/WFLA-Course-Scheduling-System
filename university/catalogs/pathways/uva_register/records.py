"""University of Virginia public timetable evidence for selected engineering and science groups."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from pathlib import Path

from ...model import packed, read_json, read_rows, write_json, write_rows
from ...verify import require
from ..westwood.proof import seal
from . import source


RELEASE = Path(__file__).parent / "data"
SCHOOL = "virginia.edu"
VERSION = "uva-register-v1"
SEAL = "74186a8157dd9008f2f426ce086e2daebd5d6c0632e0eecde5894286b095053b"


def sources(folder=RELEASE):
    return read_json(folder / "sources.json")["items"]


def sections(term=None, *, folder=RELEASE):
    """The identity is (term, class_id). A course can have more than one component."""
    require(term is None or term in source.TERMS.values(), "unknown term")
    for tid, season in source.TERMS.items():
        if term is not None and term != season:
            continue
        for r in read_rows(folder / f"{season}.jsonl"):
            require(r["term"] == season and r["source"].startswith(tid+"-"), "term drift")
            yield {**r, "school_id": SCHOOL, "url": source.URLS[r["source"]]}


def meetings(term=None, *, folder=RELEASE):
    for row in sections(term, folder=folder):
        blocks = row.pop("meetings")
        for i, block in enumerate(blocks):
            yield {**row, "class_line": row["line"], "meeting": i+1, "source": row["url"], **block}


def _stats(rows, docs):
    others = [r for doc in docs for r in doc["other_components"]]
    classes = {r["class_id"] for r in rows}
    require(len(classes) == len(rows), "non-unique class ID")
    for r in rows:
        code = r["course"].split()
        require(code[0] in source.GROUPS[r["source"].split("-")[1]] and 1000 <= int(code[-1]) < 5000,
                "subject or level")
        require(r["component"] in source.COMPONENTS and r["units"] >= 0 and r["capacity"] >= 0 and
                r["meetings"], "bad component, units, capacity or missing meeting")
        for b in r["meetings"]:
            first, last = date.fromisoformat(b["first"]), date.fromisoformat(b["last"])
            require(first <= last and (first == last) == b["single_date"] and
                    first.year == last.year == int(r["term"][:4]) and b["date_line"] < b["line"],
                    "meeting date audit")
            if first == last:
                require(b["days"] == "MTWRFSU"[first.weekday()], "weekday audit")
            mins = [60*int(s[:2])+int(s[3:]) for s in (b["start"], b["end"])]
            require(0 <= mins[0] < mins[1] < 1440 and mins[1]-mins[0] == b["minutes"], "minute audit")
    visible = {r["course"] for r in rows}
    all_codes = visible | {r["course"] for r in others}
    blocks = [b for r in rows for b in r["meetings"]]
    return {
        "undergraduate_labels": len(all_codes),
        "labels_with_clock": len(visible),
        "class_rows_in_scope": len(rows)+sum(x["count"] for x in others),
        "untimed_other_count_only": sum(x["count"] for x in others if x["reason"] == "no_clock"),
        "independent_count_only": sum(x["count"] for x in others if x["reason"] == "independent"),
        "timed_sections": len(rows), "timed_components": dict(Counter(r["component"] for r in rows)),
        "zero_units": sum(r["units"] == 0 for r in rows),
        "zero_capacity": sum(r["capacity"] == 0 for r in rows),
        "combined_capacity_printed": sum(r["combined_capacity"] is not None for r in rows),
        "multiple_clocks": sum(len(r["meetings"]) > 1 for r in rows),
        "meeting_rows": len(blocks),
        "single_date_rows": sum(b["single_date"] for b in blocks),
    }


def manifest(folder):
    docs = read_json(folder / "sources.json")
    pages = docs["items"]
    require(len(pages) == len(source.URLS) and {d["key"]: d["url"] for d in pages} == source.URLS, "page list")
    by_page = {}
    by_term = {}
    terms = {}
    for term in source.TERMS.values():
        roster = list(sections(term, folder=folder))
        subset = [x for x in pages if x["term"] == term]
        terms[term] = {r["course"] for r in roster}
        by_term[term] = _stats(roster, subset)
        for page in subset:
            group = [r for r in roster if r["source"] == page["key"]]
            by_page[page["key"]] = _stats(group, [page])
        require(sum(by_page[p["key"]]["timed_sections"] for p in subset) == len(roster), "partition")
        require(sum(by_page[p["key"]]["class_rows_in_scope"] for p in subset) == by_term[term]["class_rows_in_scope"],
                "scope denominator")
    summary = {"terms": by_term, "timed_labels_in_both": len(set.intersection(*terms.values())),
               "distinct_timed_labels": len(set.union(*terms.values()))}
    files = ["sources.json"]+[term+".jsonl" for term in source.TERMS.values()]
    return {"school_id": SCHOOL, "version": VERSION, "reviewed": docs["reviewed"], "summary": summary,
            "pages": by_page, "files": {name: seal(folder / name) for name in files}}


def publish(raw, folder, reviewed):
    date.fromisoformat(reviewed)
    require(not folder.exists(), "use a new output directory")
    pages = []
    rows = {term: [] for term in source.TERMS.values()}
    for group, meta in source.load(raw):
        rows[meta["term"]].extend(group)
        pages.append(meta)
    folder.mkdir(parents=True, exist_ok=False)
    for term, roster in rows.items():
        write_rows(folder / f"{term}.jsonl", roster)
    write_json(folder / "sources.json", {"reviewed": reviewed, "access": "public_indexed_field_projection",
               "level": {"url": source.LEVEL, "lines": [9, 11, 12, 13, 14], "included": [1000, 4999]},
               "items": pages})
    write_json(folder / "coverage.json", manifest(folder))
    return seal(folder / "coverage.json")


def verify(folder=RELEASE):
    path = folder / "coverage.json"
    require(seal(path) == SEAL, "release checksum")
    report = read_json(path)
    require(report == manifest(folder), "section evidence changed")
    return report["summary"]


def progress_rows():
    for term, stats in read_json(RELEASE / "coverage.json")["summary"]["terms"].items():
        yield {"school_id": SCHOOL, "term": term, "scenario_id": "uva_engineering_science_sections",
               "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
               "coverage": stats, "blocker": "unknown_section_links_actual_access_and_remaining_seats",
               "artifact_path": "university/catalogs/pathways/uva_register/data/coverage.json"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--raw", type=Path)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--reviewed")
    args = cli.parse_args()
    if args.raw or args.out or args.reviewed:
        require(all((args.raw, args.out, args.reviewed)), "require --raw --out --reviewed")
        print(publish(args.raw, args.out, args.reviewed))
    else:
        print(packed(verify()))
