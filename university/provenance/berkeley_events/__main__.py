"""Check public Berkeley transaction summaries and, optionally, the local or live HTML."""

import argparse
import json
from pathlib import Path

from .replay import replay
from .report import markdown
from .review import build


def main():
    p = argparse.ArgumentParser(description=__doc__)
    source = p.add_mutually_exclusive_group()
    source.add_argument("--fetch", action="store_true")
    source.add_argument("--papers", type=Path)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    x = build()
    if args.fetch or args.papers:
        replay(args.papers)
        print("Both conference papers match the frozen numeric fields.")
    if args.out:
        args.out.mkdir(exist_ok=True, parents=True)
        (args.out / "review.json").write_text(json.dumps(x, indent=2, ensure_ascii=False) + "\n",
                                              encoding="utf8", newline="\n")
        (args.out / "README.md").write_text(markdown(x), encoding="utf8", newline="\n")
    print("Transaction margins checked. Filter definitions still require clarification.")
    print(x["source_digest"])


if __name__ == "__main__":
    main()
