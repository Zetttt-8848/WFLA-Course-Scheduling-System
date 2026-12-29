"""Public proof checking and authorized local replication for Austin residual-service bounds."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from ..study import source_files
from . import TIERS
from .release import ARCHIVE, load, rows
from .study import collect, run


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("run", "collect", "check", "verify"))
    p.add_argument("--folder", type=Path)
    p.add_argument("--archive", type=Path)
    p.add_argument("--revision")
    p.add_argument("--projection", default=os.getenv("WFLA_AUSTIN_PRINT"))
    p.add_argument("--notes", default=os.getenv("WFLA_AUSTIN_NOTES"))
    p.add_argument("--index", default=os.getenv("WFLA_AUSTIN_HB"))
    args = p.parse_args()
    paths = args.projection, args.notes, args.index
    if args.action in {"run", "collect"} and not args.folder:
        p.error("Supply a new private checkpoint directory")
    if args.action == "run":
        if not args.revision:
            p.error("Supply the full reviewed code commit")
        run(args.folder, paths, args.revision)
        return
    if args.action == "collect":
        if not args.archive or args.archive.exists() or args.archive.resolve() == ARCHIVE.resolve():
            p.error("Select a new local output archive")
        collect(args.folder, args.archive)
    panels = load(args.archive or ARCHIVE, source_files(paths) if args.action == "verify" else None)
    records = [entry for panel in panels for entry in rows(panel)]
    for tier in TIERS:
        info = [r["coverage"] for r in records if r["coverage"]["method"] == tier]
        print(tier, "cells", len(info), "additional", sum(v["additional"] for v in info),
              "upper", sum(v["upper_extra"] for v in info), "proved", sum(v["proven"] for v in info),
              "timely", sum(v["timely"] for v in info))
    print("Institution-wide result unknown")


if __name__ == "__main__":
    main()
