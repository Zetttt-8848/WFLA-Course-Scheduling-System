"""Replay the project observations and optionally compare the public school sources."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from ...verify import require
from ..reach15 import usc
from . import index, pressure, report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--online", choices=("program", "examples", "policies", "all"),
                     help="request selected public sources, never enabled by default")
    cli.add_argument("--out", type=Path, help="export the three reports to a new folder")
    args = cli.parse_args()
    artifacts = report.files()
    for path, data in artifacts.items():
        require((index.ROOT / path).read_text(encoding="utf-8") == data, f"report changed: {path}")
    if args.online:
        facts = index.verify()
        if args.online in ("program", "all"):
            current = usc.read_public_page(usc.URL, index.fetch_plan)
            require(current == facts, "program or course index changed")
            print("Public plan and course index match")
        if args.online in ("examples", "all"):
            index.recheck_examples(facts)
            print("All eight school URLs returned the same course index")
        if args.online in ("policies", "all"):
            pressure.confirm_policies()
            print("Two policy PDF digests and scheduling rule markers match")
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
        for name, data in artifacts.items():
            with (args.out / name).open("x", encoding="utf-8", newline="") as handle:
                handle.write(data)
    print(json.loads(artifacts["summary.json"])["counts"])


if __name__ == "__main__":
    main()
