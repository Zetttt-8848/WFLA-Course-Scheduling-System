"""Fifteenth directory supplement. Reproduce the USC delta or replay all admission IDs."""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path

from ...model import packed, read_json
from ...verify import require
from ..reach3.ledger import Ledger
from ..reach14 import coverage as baseline
from . import audit, chart, college, decisions as editions, fall, ordinal, reports, usc

prior = baseline.prior
SNAPSHOT = usc.ROOT / "coverage.json"
VERSION = "program-reach-41-v15"
METRICS = baseline.METRICS
EVIDENCE, NAMED, SAMPLE, YEAR, FOUR = METRICS
GT, EMORY = baseline.GT, baseline.EMORY
NEW = (editions,)
SOURCES = baseline.SOURCES + NEW


def additions(school, add, observed):
    claims = list(editions.support(school))
    for metric, pid, url in claims:
        add(metric, pid, url)
    return ["reach15"] if claims else []


ledger = Ledger(baseline, NEW, VERSION, SNAPSHOT, additions)
school_rows, progress_rows, provenance = ledger.school_rows, ledger.progress_rows, ledger.provenance


def build():
    """Change only counts directly established by the rechecked program."""
    before = read_json(baseline.SNAPSHOT)
    rows = editions.verify()
    claims = audit.recount()
    require(claims == set(editions.support()), "independent claim reconstruction differs")
    result = deepcopy(before)
    result["schema"] = VERSION
    result["added_program_editions"] = editions.summary(rows)
    result["ordinal_semesters"] = ordinal.summary(ordinal.verify())
    result["fall_display"] = fall.summary(fall.matches()[1])
    item, = [row for row in result["schools"] if row["school_id"] == "usc.edu"]
    require(item["counts"]["no_link_in_scope"] == 1, "USC remainder differs")
    supplement, = editions.progress_rows()
    item["layers"].append("reach15")
    item["supplements"].append(dict(period=supplement["term"], artifact=supplement["artifact_path"]))
    for metric in METRICS:
        delta = len({pid for m, pid, url in claims if m == metric})
        item["counts"][metric] += delta
        result["summary"][metric]["program_ids"] += delta
    item["counts"]["no_link_in_scope"] = item["primary"] - item["counts"][EVIDENCE]
    item["counts"]["evidence_without_sample"] = item["counts"][EVIDENCE] - item["counts"][SAMPLE]
    for name in ("no_link_in_scope", "evidence_without_sample"):
        result["directory"][name] = sum(row["counts"][name] for row in result["schools"])
    audit.reconcile(before, result)
    return result


def replay(data):
    """Rejoin every original ID. Count claims only within the v14 remainder."""
    targets = {row["school_id"]: row for row in data["schools"]}
    checked, pending, actual = set(), set(), set()
    reviewed = editions.index()
    for school in prior.reach.schools():
        require(school.school in targets, "changed or duplicate school")
        expected = targets.pop(school.school)
        row, evidence = school_rows(school)
        require(row == expected and not checked.intersection(school.programs), "source ledger changed")
        checked.update(school.programs)
        pending.update(school.programs.keys() - evidence[EVIDENCE].keys())
        for m in METRICS:
            for pid in reviewed.keys() & evidence[m].keys():
                actual.update((m, pid, url) for url in evidence[m][pid])
    require(not targets and len(checked) == data["directory"]["primary"] and
            actual == audit.recount() and pending == reviewed.keys() - {usc.PID},
            "denominator, source or unresolved IDs changed")
    return {"admissions_ids": len(checked), "open_ids": len(pending), "new_claims": len(actual)}


def query(school, *, title=None, metric=None, period=None, added_only=False, reviewed_only=False):
    """Filter the current ledger by the edition of each metric's own evidence."""
    require(period is None or period in editions.PERIODS, "unknown source period")
    recent = editions.index()
    old = baseline.editions.index()
    earlier = baseline.baseline.editions.index()
    for row in ledger.query(school, title=title, metric=metric):
        pid = row["program_id"]
        if (added_only and pid != usc.PID) or (reviewed_only and pid not in recent):
            continue
        info = recent.get(pid) or old.get(pid) or earlier.get(pid)
        if info is None:
            if period is None:
                yield {**row, "scope": "legacy_unclassified", "edition_sources": None,
                       "review": None, "exclusion": None}
            continue
        refs = [r for r in info["references"] if row["metric"] in r["metrics"]]
        require(sorted(r["url"] for r in refs) == (row["sources"] or []), "source scope mismatch")
        if period is not None:
            refs = [r for r in refs if r["period"] == period]
            if not refs:
                continue
        classified = row["sources"] is not None
        review = None
        if pid in recent or pid in old:
            review = {k: deepcopy(info[k]) for k in ("finding", "status", "periods", "overlap")}
        yield {**row, "scope": info["scope"], "review": review,
               "exclusion": info["finding"] if review and not info["references"] else None,
               "sources": sorted(r["url"] for r in refs) if classified else None,
               "edition_sources": deepcopy(refs) if classified else None}


def artifacts(data):
    rows, facts, school = editions.index(), usc.verify(), ordinal.verify()
    stamp, matched = fall.matches()
    return {SNAPSHOT: json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            reports.TABLE: reports.table(rows, facts), reports.OPEN: reports.remaining(rows),
            reports.PLANS: reports.anchors(facts), chart.FIGURE: chart.svg(facts),
            ordinal.CSV: college.csv(school), ordinal.TABLE: college.table(school),
            fall.CSV: fall.csv(matched), fall.TABLE: fall.table(stamp, matched)}


def verify(deep=False, *, full=False):
    if deep:
        baseline.verify(True)
    data = build()
    for path, text in artifacts(data).items():
        require(path.read_text(encoding="utf-8") == text, "changed published file " + path.name)
    if full or deep:
        replay(data)
    return data


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    actions = cli.add_mutually_exclusive_group()
    actions.add_argument("--school")
    actions.add_argument("--bundle", type=Path, help="write the nine derived files in a new directory")
    actions.add_argument("--full", action="store_true", help="verify the complete ID ledger")
    actions.add_argument("--deep", action="store_true", help="also verify prior releases")
    cli.add_argument("--title")
    cli.add_argument("--metric", choices=METRICS)
    cli.add_argument("--period", choices=editions.PERIODS)
    cli.add_argument("--added-only", action="store_true", help="only newly credited entries")
    cli.add_argument("--reviewed-only", action="store_true", help="all ten prior gaps, including exclusions")
    args = cli.parse_args()
    if args.school:
        for row in query(args.school, title=args.title, metric=args.metric, period=args.period,
                         added_only=args.added_only, reviewed_only=args.reviewed_only):
            print(packed(row))
        return
    if args.title or args.metric or args.period or args.added_only or args.reviewed_only:
        cli.error("evidence filters require --school")
    if args.bundle:
        material = artifacts(build())
        args.bundle.mkdir()
        for path, text in material.items():
            baseline.write_new(args.bundle / path.name, text)
        return
    data = verify(deep=args.deep, full=args.full)
    print(packed({k: v for k, v in data.items() if k != "schools"}))


if __name__ == "__main__":
    main()
