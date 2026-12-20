"""Build and check public course-condition inventories and exact program-table joins."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date, datetime
from pathlib import Path
import re

from .collect import ROOT, INDEX, listing, location, path
from .records import partition, read_school, verify_files
from .subjects import REVIEW, parse_subjects
from .tables import CODE
from ...model import BASE, digest, packed, read_json, write_json
from ...verify import require

RELEASE = BASE / "requirements/leaf/courses"
VERSION = "course-fields-1"


def date_at(f):
    return datetime.fromtimestamp(f.stat().st_mtime).date().isoformat()


def named(school):
    return {code for p in read_school(school) for t in p["tables"]
            for r in t["rows"] if r[1] == "code" for code in r[3]}


def page_record(school, folder, url, old):
    rec = {"url": url, "status": "not_observed", "sha256": None, "accessed": None,
           "observed": None, "subjects": [], "issues": {}}
    f = location(folder, url)
    if old and old["status"] == "not_observed":
        return rec
    if not f.is_file():
        require(not old, "missing source for historical replay")
        return rec
    raw = f.read_bytes()
    rows, issues, count = parse_subjects(raw, school)
    rec.update(sha256=digest(raw), accessed=old["accessed"] if old else date_at(f),
               subjects=rows, issues=issues, observed=count,
               status="different_edition" if count is None else "course_blocks" if count else "no_course_blocks")
    return rec


def summarize(school, pages, index, files):
    records = [r for p in pages for r in p["subjects"]]
    ids = Counter(r["id"] for r in records)
    fields = [rule for r in records for rule in r.get("conditions", ())]
    printed = named(school)
    joined = printed.intersection(ids)
    issues = Counter()
    for p in pages:
        issues.update(p["issues"])
    return {
        "school_id": school, "schema": VERSION, "edition": "2026–27", "effective_term": None,
        "scope": "undergraduate_course_index" if school == "ufl.edu" else "mixed_catalog_course_index",
        "method": "public_html", "index": index, "field": "div.courseblock / labeled metadata",
        "index_links": len(pages), "pages_read": sum(p["status"] != "not_observed" for p in pages),
        "page_status": dict(Counter(p["status"] for p in pages)),
        "observed_blocks": sum(p["observed"] for p in pages if p["observed"] is not None),
        "parsed_blocks": len(records), "distinct_labels": len(ids),
        "repeated_labels": sum(n > 1 for n in ids.values()),
        "program_labels": len(printed), "program_matches": len(joined),
        "unique_program_matches": sum(ids[k] == 1 for k in joined),
        "condition_fields": len(fields), "kinds": dict(Counter(f["kind"] for f in fields)),
        "explicit_none": sum(f["expr"] == "@none" for f in fields),
        "parsed_link_expressions": dict(Counter(f["kind"] for f in fields if f["expr"] not in (REVIEW, "@none"))),
        "for_review": sum(f["expr"] == REVIEW for f in fields),
        "with_grade_mention": sum("minimum_grade_mention" in f for f in fields),
        "with_minimum_standing": sum("minimum_standing" in f for f in fields),
        "with_explicit_credit_exclusion": sum("excluded_if_credited" in f for f in fields),
        "with_credits": sum(r["credits"] is not None for r in records),
        "with_last_taught": sum("last_taught" in r for r in records),
        "with_same": sum(bool(r.get("same")) for r in records),
        "with_overlap": sum(bool(r.get("overlap")) for r in records),
        "issues": dict(issues), "files": files,
    }


def build_one(school, root, out, replay):
    folder = path(root, school, True)
    url = INDEX[school]
    f = location(folder, url)
    raw = f.read_bytes()
    links = listing(school, raw)
    previous = {}
    index = {"url": url, "accessed": date_at(f), "sha256": digest(raw)}
    if replay:
        saved = next(c for c in read_json(RELEASE / "coverage.json") if c["school_id"] == school)
        index["accessed"] = saved["index"]["accessed"]
        require(saved["index"] == index, "index differs from snapshot")
        previous = {p["url"]: p for p in read_school(school, RELEASE)}
        require(list(previous) == links, "unexpected subject URLs")
    rows = [page_record(school, folder, u, previous.get(u)) for u in links]
    return summarize(school, rows, index, partition(out, school, rows))


def check_expr(tree):
    if isinstance(tree, str):
        require(tree in {REVIEW, "@none"} or CODE.fullmatch(tree), "invalid atom")
    else:
        require(isinstance(tree, list) and len(tree) > 2 and tree[0] in ("any", "all"), "invalid grouping")
        for child in tree[1:]:
            check_expr(child)


def verify(folder=RELEASE):
    coverage = read_json(folder / "coverage.json")
    require([x["school_id"] for x in coverage] == sorted(INDEX), "missing campus")
    for summary in coverage:
        school = summary["school_id"]
        verify_files(summary, folder)
        require(summary["index"]["url"] == INDEX[school], "mismatched index")
        date.fromisoformat(summary["index"]["accessed"])
        pages = list(read_school(school, folder))
        require([p["url"] for p in pages] == sorted({p["url"] for p in pages}), "duplicate or unordered pages")
        for p in pages:
            require(p["url"].startswith(INDEX[school]), "wrong course index")
            if p["status"] == "not_observed":
                require(not p["subjects"] and not p["sha256"] and not p["accessed"] and p["observed"] is None,
                        "phantom courses")
                continue
            require(re.fullmatch("[0-9a-f]{64}", p["sha256"]), "source fingerprint")
            date.fromisoformat(p["accessed"])
            if p["observed"] is None:
                require(p["status"] == "different_edition" and not p["subjects"], "unsupported edition")
                continue
            require(p["observed"] == len(p["subjects"]) + p["issues"].get("unreadable_id", 0),
                    "missing subject block")
            seq = [r["block"] for r in p["subjects"]]
            require(seq == sorted(set(seq)) and all(1 <= n <= p["observed"] for n in seq), "invalid ordinal")
            for r in p["subjects"]:
                require(CODE.fullmatch(r["id"]), "invalid ID")
                for expr in r.get("conditions", []):
                    require(expr["kind"] in {"prereq", "coreq", "pre_or_co", "restriction", "requisite"},
                            "unknown condition type")
                    check_expr(expr["expr"])
                    require(all(CODE.fullmatch(c) for c in expr.get("mentions", [])), "invalid mention")
                require("last_taught" not in r or school == "wisc.edu", "unsupported term field")
        require(summarize(school, pages, summary["index"], summary["files"]) == summary, "incorrect course counts")
    result = {key: sum(s[key] for s in coverage) for key in (
        "index_links", "pages_read", "observed_blocks", "parsed_blocks", "distinct_labels",
        "program_labels", "program_matches", "condition_fields", "explicit_none", "for_review")}
    result["parsed_link_expressions"] = sum(sum(s["parsed_link_expressions"].values()) for s in coverage)
    return result


def query(school, label, folder=RELEASE):
    require(school in INDEX and CODE.fullmatch(label), "invalid school or subject")
    return [{"source": p["url"], "metadata": r} for p in read_school(school, folder)
            for r in p["subjects"] if r["id"] == label]


def main():
    option = argparse.ArgumentParser(description=__doc__)
    option.add_argument("--cache", type=Path, default=ROOT)
    option.add_argument("--out", type=Path)
    option.add_argument("--replay", action="store_true")
    option.add_argument("--subject", nargs=2, metavar=("SCHOOL", "LABEL"))
    args = option.parse_args()
    if args.out:
        require(not args.out.exists() or not any(args.out.iterdir()), "output folder must be empty")
        args.out.mkdir(parents=True, exist_ok=True)
        summary = []
        for k in sorted(INDEX):
            data = build_one(k, args.cache, args.out, args.replay)
            print(k, data["pages_read"], "/", data["index_links"], "pages", flush=True)
            summary.append(data)
        write_json(args.out / "coverage.json", summary)
        if args.replay:
            require(summary == read_json(RELEASE / "coverage.json"), "different fingerprints or catalog fields")
    elif args.replay:
        option.error("--replay needs --out")
    folder = args.out or RELEASE
    metrics = verify(folder)
    print(packed(query(*args.subject, folder=folder) if args.subject else metrics))


if __name__ == "__main__":
    main()
