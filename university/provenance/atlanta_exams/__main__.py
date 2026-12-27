"""Reproduce Georgia Tech's observed calendar comparison and separate synthetic portfolios."""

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
    c = x["evidence"]["coverage"]
    print(c["total"], c["candidate_crns"], x["pair_counts"]["same_slot_first_meetings_disjoint"])
    print(x["evidence"]["matrix_digest"])


if __name__ == "__main__":
    main()
