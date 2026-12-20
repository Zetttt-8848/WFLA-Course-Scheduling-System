"""Show official plan-grid occurrences as JSON Lines. Never infer enrollment."""
from __future__ import annotations

import argparse

from .records import TARGETS, candidates, read_school
from ..model import clean, packed


def occurrences(school, *, code=None, program_id=None):
    """Emit one match per cell. Preserve alternative codes and the row credit."""
    labels = {p["program_id"]: p for p in candidates(school)}
    match = clean(code).casefold() if code is not None else None
    for record in read_school(school):
        key = record["program_id"]
        if program_id is not None and key != program_id:
            continue
        for grid in record["plans"]:
            for period in grid["periods"]:
                for ri, col, credit, marker, codes, flags in period["cells"]:
                    if match is not None and all(x.casefold() != match for x in codes):
                        continue
                    yield {
                        "program_id": key, "program": labels[key]["name"], "degree": labels[key]["degree"],
                        "source": record["url"], "table": grid["table"], "row": ri, "column": col,
                        "section": grid["section"], "year": period["year"], "term": period["term"],
                        "credit": credit, "unit": grid["unit"], "relation": marker, "codes": codes,
                        "flags": flags, "subtotal_check": period["check"], "status": "observed_plan_cell",
                    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--school", required=True, choices=TARGETS)
    parser.add_argument("--program-id")
    parser.add_argument("--code")
    opts = parser.parse_args()
    if not opts.program_id and not opts.code:
        parser.error("specify a directory program ID or a complete course code")
    count = 0
    for row in occurrences(opts.school, code=opts.code, program_id=opts.program_id):
        print(packed(row))
        count += 1
    if not count:
        print(packed({"school_id": opts.school, "status": "no_observed_cell", "code": opts.code}))


if __name__ == "__main__":
    main()
