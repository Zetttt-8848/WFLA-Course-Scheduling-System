"""Recheck nine IDs against official sources. All cumulative counts mix editions."""
from __future__ import annotations

import argparse
from copy import deepcopy
import csv
import io
import json
from pathlib import Path

from ...model import packed, read_json
from ...verify import require
from ..reach3.ledger import Ledger
from ..reach15 import coverage as baseline
from . import audit, records

ROOT = records.ROOT
SNAPSHOT = ROOT / "coverage.json"
VERSION = "program-reach-41-v16"
METRICS = baseline.METRICS
EVIDENCE, NAMED, SAMPLE, YEAR, FOUR = METRICS
prior = baseline.prior
SOURCES = baseline.SOURCES + (records,)


def additions(school, add, observed):
    for metric, pid, url in records.support(school):
        add(metric, pid, url)
    return ["recovery"] if any(x["school_id"] == school for x in records.progress_rows()) else []


ledger = Ledger(baseline, (records,), VERSION, SNAPSHOT, additions)
school_rows, progress_rows, provenance = ledger.school_rows, ledger.progress_rows, ledger.provenance


def build():
    items = records.verify()
    _, refs = records.read()
    claims = audit.recount(items, refs)
    require(claims == set(records.support()), "independent credit mismatch")
    before = read_json(baseline.SNAPSHOT)
    result = {k: deepcopy(before[k]) for k in ("directory", "summary", "schools")}
    result.update(schema=VERSION, added_program_editions=records.summary(items))
    reviews = {x["school_id"]: x for x in records.progress_rows()}
    for row in result["schools"]:
        school = row["school_id"]
        if school not in reviews:
            continue
        review = reviews[school]
        row["layers"].append("recovery")
        row["supplements"].append({"period": review["term"], "artifact": review["artifact_path"]})
        counts = row["counts"]
        for metric, amount in review["coverage"]["added"].items():
            if amount:
                counts[metric] += amount
                result["summary"][metric]["program_ids"] += amount
        counts["no_link_in_scope"] = row["primary"] - counts[EVIDENCE]
        counts["evidence_without_sample"] = counts[EVIDENCE] - (counts[SAMPLE] or 0)
    for metric in ("no_link_in_scope", "evidence_without_sample"):
        result["directory"][metric] = sum(r["counts"][metric] for r in result["schools"])
    audit.reconcile(before, result, claims)
    return result


def replay(data):
    """Rebuild the complete ID ledger through all previous releases."""
    expected = {s["school_id"]: s for s in data["schools"]}
    seen, pending, observed = set(), set(), set()
    items, refs = records.read()
    for school in prior.reach.schools():
        row, support = school_rows(school)
        require(expected.pop(school.school) == row and not seen.intersection(school.programs),
                "full school or ID mismatch")
        seen.update(school.programs)
        pending.update(school.programs.keys() - support[EVIDENCE].keys())
        for m in METRICS:
            for pid in items.keys() & support[m].keys():
                observed.update((m, pid, url) for url in support[m][pid])
    require(not expected and len(seen) == 4332 and observed == audit.recount(items, refs) and
            pending == {pid for pid, r in items.items() if not r["primary"]}, "ID replay mismatch")
    return {"admissions_ids": len(seen), "open_ids": len(pending), "new_claims": len(observed)}


def query(school, *, title=None, metric=None, period=None, added_only=False, reviewed_only=False):
    """Keep earlier edition flags. A current-only lookup will never return a historical match."""
    require(period is None or period in baseline.editions.PERIODS, "unknown source period")
    items, refs = records.read()
    school_row, = [s for s in read_json(SNAPSHOT)["schools"] if s["school_id"] == school]
    for row in baseline.query(school, title=title, metric=metric):
        pid = row["program_id"]
        if pid not in items:
            if reviewed_only or added_only:
                continue
            if period:
                prior_refs = [r for r in (row["edition_sources"] or []) if r["period"] == period]
                if not prior_refs:
                    continue
                row.update(edition_sources=prior_refs, sources=sorted(r["url"] for r in prior_refs))
        else:
            entry = items[pid]
            if added_only and not entry["primary"]:
                continue
            available = row["metric"] in records.metrics(entry)
            status = entry["decision"]
            if period and (not available or status != period):
                continue
            sources = []
            if available:
                ref = refs[entry["primary"]]
                sources.append({**ref, "period": status, "metrics": list(records.metrics(entry))})
            row.update(scope=status, review={"status": status, "finding": entry["finding"],
                       "periods": [status] if entry["primary"] else []},
                       sources=[r["url"] for r in sources] if row["sources"] is not None else None,
                       edition_sources=sources, exclusion=None if entry["primary"] else entry["finding"])
        yield {**row, "layers": school_row["layers"], "supplements": school_row["supplements"]}


def csv_text(headers, rows):
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(headers)
    writer.writerows(rows)
    return out.getvalue()


def artifacts(data):
    gaps, programs = records.directory()
    items, refs = records.read()
    review, remaining, terms = [], [], []
    for pid, gap in gaps.items():
        entry = items[pid]
        key = entry["primary"]
        src = refs.get(key, {})
        values = [gap["school_id"], pid, gap["name"], entry["decision"], entry["finding"], gap["directory_url"]]
        if not key:
            remaining.append(values)
        review.append(values + [programs[pid]["degree"], src.get("edition"), src.get("url"),
                                " | ".join(refs[v]["url"] for v in entry["checks"])])
        if key:
            plan = entry["plan"]
            for i, value in enumerate(plan["terms"]):
                code = value if plan["kind"] == "sample" else None
                units = value if plan["kind"] == "load_only" else None
                terms.append([pid, entry["decision"], src["edition"], plan["first_year"] + i // 2,
                              ("fall", "spring")[i % 2], plan["kind"], code, units, src["url"]])
    head = ["school_id", "program_id", "name", "status", "reason", "directory_url"]
    return {SNAPSHOT: json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            ROOT / "review.csv": csv_text(head + ["directory_degree", "edition", "credit_url", "checks"], review),
            ROOT / "remaining.csv": csv_text(head, remaining),
            ROOT / "terms.csv": csv_text(["program_id", "period", "edition", "year", "term", "kind",
                                          "selected_code", "load_cu", "url"], terms)}


def verify(deep=False, *, full=False):
    if deep:
        baseline.verify(True)
    data = build()
    for path, value in artifacts(data).items():
        require(path.read_text(encoding="utf-8") == value, "changed release " + path.name)
    if full or deep:
        replay(data)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--raw", type=Path)
    parser.add_argument("--bundle", type=Path)
    parser.add_argument("--school")
    parser.add_argument("--period", choices=baseline.editions.PERIODS)
    parser.add_argument("--metric", choices=METRICS)
    parser.add_argument("--title")
    parser.add_argument("--reviewed-only", action="store_true")
    parser.add_argument("--added-only", action="store_true")
    args = parser.parse_args()
    if args.school:
        for row in query(args.school, title=args.title, period=args.period, metric=args.metric,
                         reviewed_only=args.reviewed_only, added_only=args.added_only):
            print(packed(row))
        return
    if args.period or args.metric or args.title or args.reviewed_only or args.added_only:
        parser.error("filters require --school")
    data = build() if args.bundle else verify()
    if args.full:
        print(packed(replay(data)))
    if args.raw:
        from . import raw
        print(packed(raw.verify(args.raw)))
    if args.bundle:
        args.bundle.mkdir()
        for path, value in artifacts(data).items():
            with (args.bundle / path.name).open("x", encoding="utf-8", newline="") as handle:
                handle.write(value)
    print(packed({k: v for k, v in data.items() if k != "schools"}))


if __name__ == "__main__":
    main()
