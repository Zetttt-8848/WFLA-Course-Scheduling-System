"""Run offline checks or extract again from the five official PDF files."""

import argparse
import json
from pathlib import Path

from . import read
from .audit import verify


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("check", "replay"))
    p.add_argument("--cache", type=Path, help="Read <source>.pdf here instead of accessing the network")
    args = p.parse_args()
    if args.mode == "check" and args.cache is not None:
        p.error("--cache applies only to replay")
    result = verify()
    facts = read("facts.json")
    if args.mode == "replay":
        from .extract import collect
        data = collect(args.cache)
        if verify(data) != result or data != facts:
            raise ValueError("Replayed report differs from the reviewed snapshot")
    print(json.dumps({
        "mode": args.mode, "sources": len(read("sources.json")),
        "institutions": len(facts["missing"]), "reference_rows": len(result),
        "term_cells": sum(s["cells"] for s in facts["skills"]),
        "numeric": sum(s["numeric"] for s in facts["skills"]),
        "unreconciled_column_totals": sum(s["residual"] not in (None, 0) for s in facts["skills"]),
        "no_single_step_integer_match": sum(s.get("compatible_if_integer") == [] for s in facts["shares"]),
        "evidence": "real_partial", "pass_95": None,
    }))


if __name__ == "__main__":
    main()
