"""Program-level links, with 2026–27, historical and future additions held apart."""
from __future__ import annotations

import argparse
from copy import deepcopy
from pathlib import Path

from ...model import packed, read_json, write_json
from ...verify import require
from ..reach3.ledger import Ledger
from ..reach12 import coverage as baseline
from . import editions

prior = baseline.prior
SNAPSHOT = Path(__file__).with_name("coverage.json")
METRICS = baseline.METRICS
EVIDENCE, NAMED, SAMPLE, YEAR, FOUR = METRICS
GT, EMORY = baseline.GT, baseline.EMORY
VERSION = baseline.VERSION.removesuffix("-v12") + "-v13"
NEW = editions.MODULES
SOURCES = baseline.SOURCES + NEW


def additions(school, add, observed):
    modules = []
    for source in NEW:
        if school == source.SCHOOL:
            observed.update(METRICS)
            for metric, pid, url in source.support():
                add(metric, pid, url)
            modules.append(source.__package__.split(".")[-1])
    return modules


ledger = Ledger(baseline, NEW, VERSION, SNAPSHOT, additions)
school_rows, provenance, progress_rows = ledger.school_rows, ledger.provenance, ledger.progress_rows


def build():
    """Recompute counts, prove each delta independently and reject changes to the base population."""
    previous = read_json(baseline.SNAPSHOT)
    before = {s["school_id"]: s for s in previous["schools"]}
    require(len(before) == len(previous["schools"]), "duplicate school in prior snapshot")
    rows = editions.reconstruct()
    expected_claims = editions.claims(rows)
    require(expected_claims == {claim for source in NEW for claim in source.support()},
            "source references differ from independently reconstructed program and plan evidence")
    schools = []
    remaining = set(before)
    observed = set()
    for item in prior.reach.schools():
        k = item.school
        require(k in remaining, "unknown or duplicated school")
        remaining.remove(k)
        old = before[k]
        row, support = school_rows(item)
        require(all(row[field] == old[field] for field in ("primary", "expanded_unit", "directory_term")),
                "directory population changed")
        if k not in {source.SCHOOL for source in NEW}:
            require(row == old, "unrelated school changed")
        else:
            ids = {pid for pid, x in rows.items() if x["school_id"] == k}
            require(ids <= item.programs.keys() and all(item.programs[p]["name"] == rows[p]["name"] for p in ids),
                    "program identifier or school mismatch")
            if k == editions.pittsburgh.SCHOOL:
                missing = item.programs.keys() - support[EVIDENCE].keys()
                require({item.programs[p]["name"] for p in missing} == editions.exclusions().keys(),
                        "unresolved CMU names changed")
            for metric in METRICS:
                source_ids = ids & support[metric].keys()
                require(row["counts"][metric] == old["counts"][metric] + len(source_ids),
                        "duplicate or unaccounted addition")
                observed.update((metric, pid, url) for pid in source_ids for url in support[metric][pid])
        schools.append(row)
    require(not remaining and observed == expected_claims, "incomplete coverage reconstruction")
    summary = {}
    for metric in METRICS:
        counts = [s["counts"][metric] for s in schools if s["counts"][metric] is not None]
        summary[metric] = {"checked_schools": len(counts), "positive_schools": sum(v > 0 for v in counts),
                           "program_ids": sum(counts)}
    directory = deepcopy(previous["directory"])
    for key in ("no_link_in_scope", "evidence_without_sample"):
        directory[key] = sum(s["counts"][key] for s in schools)
    linked = summary[EVIDENCE]["program_ids"]
    require(linked + directory["no_link_in_scope"] == directory["primary"] and
            linked - summary[SAMPLE]["program_ids"] == directory["evidence_without_sample"],
            "directory denominator imbalance")
    return {"schema": VERSION, "directory": directory, "summary": summary, "schools": schools,
            "added_program_editions": editions.summary(rows)}


def verify(deep=False):
    if deep:
        baseline.verify(True)
        for module in NEW:
            module.verify()
    result = build()
    require(result == read_json(SNAPSHOT), "coverage snapshot changed")
    require(editions.TABLE.read_text(encoding="utf-8") == editions.table(editions.reconstruct()),
            "source-by-edition proof changed")
    return result


def query(school, *, title=None, metric=None, period=None, added_only=False):
    """Preserve unreviewed (None) vs no matching link ([]). Period filters cover additions only."""
    require(period is None or period in editions.PERIODS, "unknown evidence period")
    lookup = editions.index()
    excluded = editions.exclusions() if school == editions.pittsburgh.SCHOOL else {}
    for row in ledger.query(school, title=title, metric=metric):
        info = lookup.get(row["program_id"])
        if not info:
            if period is not None or added_only:
                continue
            reason = excluded.get(row["name"])
            yield {**row, "scope": "excluded" if reason else "legacy_unclassified",
                   "edition_sources": None, "exclusion": reason}
            continue
        refs = [r for r in info["references"] if row["metric"] in r["metrics"]]
        require(sorted(x["url"] for x in refs) == row["sources"], "metric-to-edition mismatch")
        if period is not None:
            refs = [r for r in refs if r["period"] == period]
            if not refs:
                continue
        yield {**row, "scope": info["scope"], "edition_sources": deepcopy(refs),
               "sources": sorted(x["url"] for x in refs), "exclusion": None}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    op = cli.add_mutually_exclusive_group()
    op.add_argument("--school")
    op.add_argument("--out", type=Path)
    op.add_argument("--evidence", type=Path)
    op.add_argument("--deep", action="store_true")
    cli.add_argument("--title")
    cli.add_argument("--metric", choices=METRICS)
    cli.add_argument("--period", choices=editions.PERIODS, help="filter only new references by period")
    cli.add_argument("--added-only", action="store_true")
    args = cli.parse_args()
    if not args.school and (args.title or args.metric or args.period or args.added_only):
        cli.error("filters require --school")
    if args.school:
        for item in query(args.school, title=args.title, metric=args.metric,
                          period=args.period, added_only=args.added_only):
            print(packed(item))
    elif args.out or args.evidence:
        require(not (args.out or args.evidence).exists(), "new output required")
        if args.out:
            write_json(args.out, build())
        else:
            args.evidence.write_bytes(editions.table(editions.reconstruct()).encode())
    else:
        result = verify(args.deep)
        print(packed({k: v for k, v in result.items() if k != "schools"}))


if __name__ == "__main__":
    main()
