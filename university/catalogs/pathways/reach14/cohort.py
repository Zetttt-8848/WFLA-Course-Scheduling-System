"""Rebuild the full unresolved cohort from the frozen release, before considering new links."""
from __future__ import annotations

import argparse
import csv
import io
from collections import Counter
from pathlib import Path

from ...model import packed, program_key, read_json
from ...verify import require
from ..reach13 import coverage as baseline

ROOT = Path(__file__).parent
FILE = ROOT / "cohort.csv"
FIELDS = ("school_id", "program_id", "name", "degree", "kind", "campus", "code",
          "identity", "directory_term", "source_id", "url")
GAPS = {"berkeley.edu": 2, "cmu.edu": 5, "cornell.edu": 1, "emory.edu": 26,
        "gatech.edu": 1, "georgetown.edu": 2, "illinois.edu": 12, "uci.edu": 1,
        "ucla.edu": 1, "ucsd.edu": 1, "umich.edu": 21, "upenn.edu": 1,
        "usc.edu": 38, "utexas.edu": 3}


def reconstruct():
    """Subtract evidence-bearing IDs from each school's original, unaltered program set."""
    old = read_json(baseline.SNAPSHOT)
    before = {row["school_id"]: row for row in old["schools"]}
    require(len(before) == 41 == len(old["schools"]), "v13 school set")
    rows = []
    seen = set()
    denominator = 0
    for school in baseline.prior.reach.schools():
        record, support = baseline.school_rows(school)
        require(school.school not in seen and before[school.school] == record, "v13 ledger changed")
        seen.add(school.school)
        denominator += len(school.programs)
        linked = support[baseline.EVIDENCE]
        require(linked.keys() <= school.programs.keys() and all(linked.values()), "v13 invalid join")
        for pid in school.programs.keys() - linked.keys():
            program = school.programs[pid]
            require(program["program_id"] == program_key(program) == pid, "v13 identifier mismatch")
            require(school.school == program["school_id"], "v13 school mismatch")
            rows.append({field: record["directory_term"] if field == "directory_term" else program[field]
                         for field in FIELDS})
    require(seen == before.keys() and denominator == old["directory"]["primary"] == 4332,
            "v13 denominator changed")
    require(len({r["program_id"] for r in rows}) == len(rows) == old["directory"]["no_link_in_scope"] == 115,
            "v13 gap changed")
    require(Counter(r["school_id"] for r in rows) == GAPS, "v13 gap moved between schools")
    return sorted(rows, key=lambda row: row["program_id"])


def render(rows):
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        require(not any(str(cell).lstrip().startswith(("=", "+", "-", "@")) for cell in row.values()),
                "unsafe spreadsheet value")
        writer.writerow(row)
    return out.getvalue()


def verify():
    rows = reconstruct()
    require(FILE.read_text(encoding="utf-8") == render(rows), "unresolved cohort changed")
    return rows


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, help="recreate the CSV in a new file")
    args = cli.parse_args()
    if args.out:
        with args.out.open("x", newline="", encoding="utf-8") as target:
            target.write(render(reconstruct()))
    else:
        print(packed({"schools": len(GAPS), "unlinked_v13": len(verify()), "breakdown": GAPS}))


if __name__ == "__main__":
    main()
