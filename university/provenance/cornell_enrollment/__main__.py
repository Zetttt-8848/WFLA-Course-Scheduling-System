"""Validate the aggregate archive or explicitly re-derive it in memory."""

import argparse
import json
from pathlib import Path

from .report import markdown
from .review import build, reproduce


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--replay", action="store_true", help="Verify public CSV in memory, two independent passes")
    args = parser.parse_args()
    x = reproduce() if args.replay else build()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "report.json").write_text(json.dumps(x, indent=2, ensure_ascii=False) + "\n",
                                              encoding="utf8", newline="\n")
        (args.out / "README.md").write_text(markdown(x), encoding="utf8", newline="\n")
    print("Verified two in-memory source passes." if args.replay else "Verified aggregate snapshot offline.")
    print(x["snapshot_digest"])


if __name__ == "__main__":
    main()
