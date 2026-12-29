"""Verify the public aggregates offline, or replay public WebSOC class columns."""
import argparse
from pathlib import Path

from ...campus.protocol import digest
from . import archive


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--directory", type=Path, help="Four local date folders, one per index")
    mode.add_argument("--fetch", action="store_true", help="Read 500 named public pages, one at a time")
    cli.add_argument("--out", type=Path, help="Save a fresh, aggregate-only replay for comparison")
    args = cli.parse_args()
    if not args.directory and not args.fetch and args.out:
        cli.error("--out requires an archive replay")
    if args.directory or args.fetch:
        result = archive.compare(args.directory, args.out)
    else:
        result = archive.load()
    print(archive.ID, digest(result))
    for item in result["archive"]:
        counts = item["total"]
        print(item["date"], "printed codes", counts["codes"], "UG-coded", counts["ug"],
              "Req < own Enr", counts["below"], "formal pass", result["pass_95"])


if __name__ == "__main__":
    main()
