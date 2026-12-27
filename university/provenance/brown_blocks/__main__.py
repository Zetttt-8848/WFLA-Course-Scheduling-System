"""Recompute the development-only report without modifying the archived school policy."""

import argparse
import json
from pathlib import Path

from .report import markdown
from .review import build


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = build()
    text = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "review.json").write_text(text, encoding="utf8", newline="\n")
        (args.out / "README.md").write_text(markdown(result), encoding="utf8", newline="\n")
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
