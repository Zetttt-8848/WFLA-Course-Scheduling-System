"""Check both public listing passes and export the local comparison."""

import argparse
import json
from pathlib import Path

from .ledger import replay
from .report import markdown
from .review import build


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache", type=Path, help="Local --extended observations")
    p.add_argument("--first", type=Path, help="Optional earlier field set")
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    if args.first and not args.cache:
        p.error("--first requires --cache")
    if args.cache:
        replay(args.cache, args.first)
    x = build()
    if args.out:
        args.out.mkdir(exist_ok=True, parents=True)
        (args.out / "review.json").write_text(json.dumps(x, ensure_ascii=False, indent=2) + "\n",
                                              encoding="utf8", newline="\n")
        (args.out / "README.md").write_text(markdown(x), encoding="utf8", newline="\n")
    print(x["course_count"], x["listings"]["registration_numbers"], x["listings"]["meeting_rows"])
    print(x["source_digest"])


if __name__ == "__main__":
    main()
