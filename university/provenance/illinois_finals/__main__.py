"""Replay the UIUC fall 2026 comparison and six fixed course choices."""

import argparse
import json
from pathlib import Path

from .report import build, markdown


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    x = build()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "review.json").write_text(json.dumps(x, ensure_ascii=False, indent=2) + "\n",
                                              encoding="utf8", newline="\n")
        (args.out / "README.md").write_text(markdown(x), encoding="utf8", newline="\n")
    j = x["evidence"]["joined"]
    print(sum(j["class_rows"].values()), sum(j["printed_rows"].values()), len(j["primary_by_lecture"]))


if __name__ == "__main__":
    main()
