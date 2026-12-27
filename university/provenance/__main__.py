"""Build and verify archived public information about access to scheduling inputs."""

import argparse
import json
from pathlib import Path

from ..campus.protocol import digest
from .registry import build
from .reports import check_index, export


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--refresh", action="store_true", help="Regenerate the tracked public table")
    mode.add_argument("--check", action="store_true", help="Check the tracked public table (default)")
    parser.add_argument("--out", type=Path, help="Write aggregate workbook, progress and source detail")
    args = parser.parse_args()
    report = build()
    check_index(report, refresh=args.refresh)
    if args.out is not None:
        export(report, args.out)
    print(json.dumps({"digest": digest(report), **report["totals"]}, sort_keys=True))


if __name__ == "__main__":
    main()
