"""Recalculate the public review and its conditional intervals."""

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
    text = json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "summary.json").write_text(text, encoding="utf8", newline="\n")
        (args.out / "README.md").write_text(markdown(result), encoding="utf8", newline="\n")
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
