"""Offline inspection and optional replay of the Fall 2024 census."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

from .checks import reconcile
from .extract import extract, identities
from .gatech import validate as validate_gatech
from .mit import validate as validate_mit
from .schema import dictionary
from .source import HERE, check_cache, pins, read


TABLES = ("institutions.json", "controls.json", "field_counts.json", "rank_counts.json")


def canonical(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def integrity(data):
    inputs = ("crosswalk.json", "sources.json", "mit_enrollment.json", "gatech.json")
    payload = {**data, **{name: read(name) for name in inputs}}
    return {name: hashlib.sha256(canonical(value)).hexdigest() for name, value in payload.items()}


def assemble(data):
    mapping = read("crosswalk.json")
    identities(mapping)
    data = dict(data)
    data["reconciliation.json"] = reconcile(data, mapping)
    data["dictionary.json"] = dictionary()
    data["integrity.json"] = integrity(data)
    return data


def verify(root=HERE):
    pins()
    validate_mit(read("mit_enrollment.json"))
    validate_gatech(read("gatech.json"))
    data = assemble({name: read(name, root) for name in TABLES})
    for name in ("dictionary.json", "reconciliation.json", "integrity.json"):
        if canonical(read(name, root)) != canonical(data[name]):
            raise ValueError(f"离线核对不一致 {name}")
    return data


def write_snapshot(data, output):
    output.mkdir(parents=True, exist_ok=True)
    for name, rows in data.items():
        # One record per line on repetitive side tables keeps diffs manageable.
        if name in ("field_counts.json", "rank_counts.json"):
            body = "[\n" + ",\n".join("  " + json.dumps(r, ensure_ascii=False) for r in rows) + "\n]"
        else:
            body = json.dumps(rows, ensure_ascii=False, indent=2, allow_nan=False)
        (output / name).write_bytes((body + "\n").encode("utf-8"))


def summary(data):
    rows = data["reconciliation.json"]
    counts = data["field_counts.json"]
    return dict(
        institutions=len(rows), cip_cells=len(counts),
        cip_present=sum(r["fields_present"] for r in rows),
        cip_review=sum(len(r["fields_requiring_review"]) for r in rows),
        balances_checked=sum(r["complete_balances"] for r in rows),
        balances_incomplete=sum(len(r["incomplete_balances"]) for r in rows),
        response_review=[r["school_id"] for r in rows if r["response_review"]],
        scope_review=[r["school_id"] for r in rows if r["field_scope_alerts"]],
    )


def main():
    parser = argparse.ArgumentParser(description="IPEDS Fall 2024 统计复核")
    parser.add_argument("action", choices=("verify", "fetch", "replay", "rebuild"))
    parser.add_argument("--cache", type=Path, default=Path("tmp/census"))
    parser.add_argument("--output", type=Path, default=Path("tmp/census/rebuilt"))
    args = parser.parse_args()
    if args.action == "verify":
        data = verify()
    elif args.action == "fetch":
        changed = check_cache(args.cache, fetch=True)
        print(json.dumps(dict(files=len(pins()), repacked=changed)))
        return
    else:
        observations, changed = extract(args.cache)
        if changed:
            print("Repacked ZIP, original member verified: " + ", ".join(changed), file=sys.stderr)
        data = assemble(observations)
        if args.action == "rebuild":
            write_snapshot(data, args.output)
            verify(args.output)
        else:
            published = verify()
            for name in data:
                if canonical(data[name]) != canonical(published[name]):
                    raise ValueError(f"原始文件与发布快照不符 {name}")
    print(json.dumps(summary(data)))


if __name__ == "__main__":
    main()
