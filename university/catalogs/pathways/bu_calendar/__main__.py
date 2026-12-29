"""Verify the normalized public tables and optionally re-read authorized local snapshots."""
import argparse
import json
from pathlib import Path

from . import audit, report, snapshot


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path)
    cli.add_argument("--cache",type=Path,help="Optional local pathways cache with all matching source hashes")
    args = cli.parse_args()
    if args.cache is not None:
        snapshot.verify(args.cache)
        audit.reread(args.cache)
    if args.out is not None:
        tables = report.files()
        args.out.mkdir(exist_ok=True,parents=True)
        for filename,value in tables.items():
            (args.out / filename).write_text(value,encoding="utf-8",newline="\n")
    else:
        print(json.dumps(report.verify(),indent=2,sort_keys=True))


if __name__ == "__main__":
    main()
