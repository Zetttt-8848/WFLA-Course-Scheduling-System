"""Verify protected mobility certificates or collect one local replication."""

from __future__ import annotations

from pathlib import Path
import argparse
import os

from ..study import source_files
from .release import ARCHIVE, load, rows
from .study import run, collect


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("check", "run", "collect", "verify"))
    p.add_argument("--archive", type=Path)
    p.add_argument("--folder", type=Path)
    p.add_argument("--revision")
    p.add_argument("--projection", default=os.getenv("WFLA_AUSTIN_PRINT"))
    p.add_argument("--notes", default=os.getenv("WFLA_AUSTIN_NOTES"))
    p.add_argument("--index", default=os.getenv("WFLA_AUSTIN_HB"))
    args = p.parse_args()
    paths = args.projection, args.notes, args.index
    if args.action in ("run", "collect") and not args.folder:
        p.error("Supply the private checkpoint folder")
    if args.action == "run":
        if not args.revision:
            p.error("Supply the frozen source revision")
        run(args.folder, paths, args.revision)
        return
    if args.action == "collect":
        if not args.archive or args.archive.resolve() == ARCHIVE.resolve() or args.archive.exists():
            p.error("Supply a new local archive")
        collect(args.folder, args.archive)
    panels = load(args.archive or ARCHIVE, source_files(paths) if args.action == "verify" else None)
    data = [r["coverage"] for panel in panels for r in rows(panel)]
    print("Panels", len(panels), "cases", len(data), "timely", sum(r["timely"] for r in data),
          "added", sum(r["additional"] for r in data), "upper", sum(r["upper_additional"] for r in data),
          "closed", sum(r["closed"] for r in data), "institutional result", None)


if __name__ == "__main__":
    main()
