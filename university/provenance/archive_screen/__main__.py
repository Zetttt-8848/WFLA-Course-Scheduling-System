"""Validate the project archive screen offline. Export only public observations."""

import argparse
import json
from pathlib import Path

from .report import markdown
from .review import build


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    x = build()
    if args.out:
        args.out.mkdir(exist_ok=True, parents=True)
        (args.out / "review.json").write_text(json.dumps(x, ensure_ascii=False, indent=2) + "\n",
                                              encoding="utf8", newline="\n")
        (args.out / "README.md").write_text(markdown(x), encoding="utf8", newline="\n")
    print(f'{x["school_count"]} campuses, {len(x["sources"])} study and method references.')
    print(x["source_digest"])


if __name__ == "__main__":
    main()
