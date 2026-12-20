"""Synthetic stress test. Never authenticates an institutional pass."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

from .model import SCENARIOS, manifest
from .runner import batch, checked, replay, run, write


def show(value):
    print(json.dumps(value, ensure_ascii=True, allow_nan=False), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="op", required=True)
    for op in ("inspect", "run"):
        p = commands.add_parser(op)
        p.add_argument("school_id")
        p.add_argument("scenario", choices=SCENARIOS)
        if op == "run":
            p.add_argument("--out", required=True)
            p.add_argument("--revision")
    check = commands.add_parser("replay")
    check.add_argument("path")
    check.add_argument("--export", help="New folder for regenerated roster, witness and group audit")
    for op in ("batch", "verify-all", "publish"):
        p = commands.add_parser(op)
        p.add_argument("--split", choices=["development", "transfer"])
        p.add_argument("--out", required=True, help="Root of the batch results")
        if op == "batch":
            p.add_argument("--revision")
            p.add_argument("--resume", action="store_true")
        if op == "publish":
            p.add_argument("--dest", required=True, help="New compact archive root")
    args = parser.parse_args()
    if args.op == "inspect":
        show(manifest(checked(args.school_id, args.scenario)))
    elif args.op == "replay":
        if args.export:
            dest = Path(args.export)
            detail = replay(args.path, details=True)
            dest.mkdir(parents=True, exist_ok=False)
            for key, value in detail.items():
                write(dest / (key + ".json"), value)
            show(detail["summary"])
        else:
            show(replay(args.path))
    elif args.op == "run":
        show(run(args.school_id, args.scenario, args.out, revision=args.revision))
    else:
        counters = Counter()
        for row in batch(args.out, op=args.op, split=args.split, revision=getattr(args, "revision", None),
                         dest=getattr(args, "dest", None), resume=getattr(args, "resume", False)):
            show({k: row[k] for k in ("school_id", "scenario_id", "status", "N", "K",
                                       "hard_violations", "groups_below", "runtime_s")})
            counters[row["status"]] += 1
        show({"units": sum(counters.values()), "status_counts": dict(counters)})


if __name__ == "__main__":
    main()
