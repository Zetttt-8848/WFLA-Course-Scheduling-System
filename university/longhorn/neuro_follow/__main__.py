"""Compile or replay a single-advising-path study. Real acceptance is never inferred."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import os

from .release import ARCHIVE, load, outcomes
from .study import collect, run, source_files


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("check", "verify", "run", "collect"))
    p.add_argument("--folder", type=Path)
    p.add_argument("--archive", type=Path)
    p.add_argument("--revision")
    p.add_argument("--projection", default=os.getenv("WFLA_AUSTIN_PRINT"))
    p.add_argument("--notes", default=os.getenv("WFLA_AUSTIN_NOTES"))
    p.add_argument("--index", default=os.getenv("WFLA_AUSTIN_HB"))
    args = p.parse_args()
    paths = args.projection, args.notes, args.index
    if args.action in {"collect", "run"} and not args.folder:
        p.error("Use an exclusive checkpoint directory")
    if args.action == "run":
        if not args.revision:
            p.error("Supply the 40-character reviewed source revision")
        run(args.folder, paths, args.revision)
        return
    if args.action == "collect":
        if not args.archive or args.archive.resolve() == ARCHIVE.resolve():
            p.error("Supply a new local archive path")
        collect(args.folder, args.archive)
    selected = load(args.archive or ARCHIVE, source_files(paths) if args.action == "verify" else None)
    published = list(outcomes(selected))
    print("Panels", len(selected), "cases", len(published), "timely",
          sum(row["coverage"]["timely"] for row in published), "verified university-wide", None)
    print("Conditional threshold by policy",
          dict(Counter(r["coverage"]["method"] for r in published if r["coverage"]["threshold_met"])))


if __name__ == "__main__":
    main()
