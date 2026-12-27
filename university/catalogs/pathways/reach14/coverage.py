"""Fourteenth immutable undergraduate-program evidence release. No student outcomes."""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path

from ...model import packed, read_json
from ...verify import require
from ..reach3.ledger import Ledger
from ..reach13 import coverage as baseline
from . import audit, cohort, decisions as editions, reports

prior = baseline.prior
SNAPSHOT = cohort.ROOT / "coverage.json"
VERSION = "program-reach-41-v14"
METRICS = baseline.METRICS
EVIDENCE, NAMED, SAMPLE, YEAR, FOUR = METRICS
GT, EMORY = baseline.GT, baseline.EMORY
NEW = (editions,)
SOURCES = baseline.SOURCES + NEW


def additions(school, add, observed):
    active = False
    for metric, pid, url in editions.support(school):
        add(metric, pid, url)
        active = True
    return ["reach14"] if active else []


ledger = Ledger(baseline, NEW, VERSION, SNAPSHOT, additions)
school_rows, progress_rows, provenance = ledger.school_rows, ledger.progress_rows, ledger.provenance


def build():
    """Compute the public snapshot from the frozen counts and audited ID-level differences."""
    old = read_json(baseline.SNAPSHOT)
    require(old["schema"] == baseline.VERSION == "program-reach-41-v13", "unexpected prior version")
    rows = editions.verify()
    independent = audit.recount()
    require(independent == editions.claims(rows), "independent source reconstruction differs")
    groups = {school: {pid: r for pid, r in rows.items() if r["school_id"] == school}
              for school in cohort.GAPS}
    new = deepcopy(old)
    new["schema"] = VERSION
    for school in new["schools"]:
        key = school["school_id"]
        counts = school["counts"]
        added = editions.summary(groups.get(key, {}))["added"]
        require(counts["no_link_in_scope"] == len(groups.get(key, {})), "wrong prior school gap")
        if not added[EVIDENCE]:
            continue
        for metric, increment in added.items():
            if increment:
                require(counts[metric] is not None, "previously unreviewed measure")
                counts[metric] += increment
        counts["no_link_in_scope"] -= added[EVIDENCE]
        counts["evidence_without_sample"] += added[EVIDENCE] - added[SAMPLE]
        school["layers"].append("reach14")
        school["supplements"].append({"period": "mixed_editions", "artifact": editions.ARTIFACT})
    for k in ("no_link_in_scope", "evidence_without_sample"):
        new["directory"][k] = sum(s["counts"][k] for s in new["schools"])
    for m in METRICS:
        counts = [s["counts"][m] for s in new["schools"] if s["counts"][m] is not None]
        new["summary"][m] = {"checked_schools": len(counts), "positive_schools": sum(x > 0 for x in counts),
                             "program_ids": sum(counts)}
    new["added_program_editions"] = editions.summary(rows)
    audit.reconcile(old, new, independent)
    return new


def replay(data):
    """Reconstruct v13's full ID complement, then compare every v14 ledger claim to raw decisions."""
    cohort.verify()
    expected = {s["school_id"]: s for s in data["schools"]}
    unlinked = set(editions.index())
    seen, actual, open_ids = set(), set(), set()
    for school in prior.reach.schools():
        key = school.school
        require(key in expected and key not in seen, "unexpected replay school")
        seen.add(key)
        row, support = school_rows(school)
        require(row == expected[key], "full ledger disagrees with delta " + key)
        open_ids.update(school.programs.keys() - support[EVIDENCE].keys())
        for metric in METRICS:
            actual.update((metric, pid, url) for pid in unlinked & support[metric].keys()
                          for url in support[metric][pid])
    require(seen == expected.keys() and actual == audit.recount(), "ledger claim mismatch")
    require(open_ids == {pid for pid, r in editions.index().items() if not r["references"]},
            "full unresolved population differs")
    return len(actual)


def artifacts(data):
    rows = editions.index()
    return {SNAPSHOT: json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            reports.TABLE: reports.table(rows), reports.OPEN: reports.remaining(rows),
            reports.PLANS: reports.anchors(rows)}


def verify(deep=False, *, full=False):
    if deep:
        baseline.verify(True)
    data = build()
    for path, rendered in artifacts(data).items():
        require(path.read_text(encoding="utf-8") == rendered, "release artifact changed " + path.name)
    if full or deep:
        replay(data)
    return data


def query(school, *, title=None, metric=None, period=None, added_only=False, reviewed_only=False):
    """Filter sources by their own metric and edition. Unknown v1–v12 periods stay unclassified."""
    require(period is None or period in editions.PERIODS, "unknown evidence period")
    new, old = editions.index(), baseline.editions.index()
    for row in ledger.query(school, title=title, metric=metric):
        pid = row["program_id"]
        record = new.get(pid)
        added = bool(record and record["references"])
        if (added_only and not added) or (reviewed_only and not record):
            continue
        info = record or old.get(pid)
        reason = record["finding"] if record and not added else None
        if info is None:
            if period is None:
                yield {**row, "scope": "legacy_unclassified", "edition_sources": None,
                       "exclusion": None, "review": None}
            continue
        refs = [s for s in info["references"] if row["metric"] in s["metrics"]]
        if row["sources"] is not None:
            require(sorted(x["url"] for x in refs) == row["sources"], "source provenance differs")
        else:
            require(not refs, "unreviewed measure has evidence")
        if period is not None:
            refs = [s for s in refs if s["period"] == period]
            if not refs:
                continue
        evidence = None if row["sources"] is None else deepcopy(refs)
        sources = None if evidence is None else sorted(x["url"] for x in refs)
        review = None
        if record is not None:
            review = {k: deepcopy(record[k]) for k in ("finding", "status", "overlap", "periods")}
        yield {**row, "scope": info["scope"], "edition_sources": evidence, "sources": sources,
               "exclusion": reason, "review": review}


def write_new(path, contents):
    with Path(path).open("x", encoding="utf-8", newline="") as stream:
        stream.write(contents)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    op = cli.add_mutually_exclusive_group()
    op.add_argument("--school")
    op.add_argument("--out", type=Path, help="write the snapshot to a new file")
    op.add_argument("--evidence", type=Path, help="write the public evidence table to a new file")
    op.add_argument("--remaining", type=Path, help="write the unresolved CSV to a new file")
    op.add_argument("--anchors", type=Path, help="write the year/term/course CSV to a new file")
    op.add_argument("--bundle", type=Path, help="write all four derived files to a new directory")
    op.add_argument("--full", action="store_true", help="reconstruct all 4,332 ID joins and v13 complement")
    op.add_argument("--deep", action="store_true", help="also verify older releases recursively")
    cli.add_argument("--title")
    cli.add_argument("--metric", choices=METRICS)
    cli.add_argument("--period", choices=editions.PERIODS, help="select explicitly classified sources")
    cli.add_argument("--reviewed-only", action="store_true", help="show the v13 gaps, including unresolved IDs")
    cli.add_argument("--added-only", action="store_true", help="show only v14 credited IDs")
    args = cli.parse_args()
    if args.school:
        for row in query(args.school, title=args.title, metric=args.metric, period=args.period,
                         added_only=args.added_only, reviewed_only=args.reviewed_only):
            print(packed(row))
        return
    if args.title or args.metric or args.period or args.added_only or args.reviewed_only:
        cli.error("filters require --school")
    targets = {SNAPSHOT: args.out, reports.TABLE: args.evidence,
               reports.OPEN: args.remaining, reports.PLANS: args.anchors}
    if args.bundle or any(targets.values()):
        files = artifacts(build())
        if args.bundle:
            args.bundle.mkdir()
            for path, body in files.items():
                write_new(args.bundle / path.name, body)
        else:
            for path, target in targets.items():
                if target:
                    write_new(target, files[path])
        return
    data = verify(deep=args.deep, full=args.full)
    print(packed({k: v for k, v in data.items() if k != "schools"}))


if __name__ == "__main__":
    main()
