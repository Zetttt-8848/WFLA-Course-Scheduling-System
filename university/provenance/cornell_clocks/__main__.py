"""Validate the current Fall 2026 roster or both terms with a redacted local FA19 cache."""

import argparse
import json
from pathlib import Path

from .report import markdown
from .review import replay


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--historical-cache", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    report = replay(args.historical_cache)
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "review.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                              encoding="utf8", newline="\n")
        (args.out / "README.md").write_text(markdown(report), encoding="utf8", newline="\n")
    print("Verified both rosters." if args.historical_cache else "Verified 2019 aggregates and 2026 roster.")
    print(report["aggregate_digest"])


if __name__ == "__main__":
    main()
