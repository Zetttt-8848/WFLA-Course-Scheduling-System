"""Inspect or reproduce the UT conservative interruption study. One local trial per panel."""

from __future__ import annotations

import argparse
from collections import Counter
import os
from pathlib import Path

from ..study import source_files
from .release import ARCHIVE, load, rows
from .study import collect, run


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
    if args.action in ("run", "collect") and not args.folder:
        p.error("Supply an exclusive checkpoint directory")
    if args.action == "run":
        if not args.revision:
            p.error("Supply the full reviewed source commit")
        run(args.folder, paths, args.revision)
        return
    if args.action == "collect":
        if not args.archive or args.archive.resolve() == ARCHIVE.resolve() or args.archive.exists():
            p.error("Supply a new local archive path")
        collect(args.folder, args.archive)
    panels = load(args.archive or ARCHIVE, source_files(paths) if args.action == "verify" else None)
    all_rows = [r for panel in panels for r in rows(panel)]
    print("Panels", len(panels), "cases", len(all_rows), "timely",
          sum(r["coverage"]["timely"] for r in all_rows), "verified university-wide", None)
    print("Conditional threshold by policy",
          dict(Counter(r["coverage"]["method"] for r in all_rows if r["coverage"]["threshold_met"])))


if __name__ == "__main__":
    main()
