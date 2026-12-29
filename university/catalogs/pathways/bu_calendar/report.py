"""Deterministic exports for the Boston University undergraduate addendum."""
from __future__ import annotations

import csv
from io import StringIO
import json

from ...verify import require
from . import audit, review, snapshot, source, windows


def _csv(rows):
    output = StringIO(newline="")
    writer = csv.DictWriter(output,fieldnames=tuple(rows[0]),lineterminator="\n")
    writer.writeheader()
    for row in rows:
        require(all(not v.lstrip().startswith(("=","+","-","@")) for v in row.values() if type(v) is str),
                "Unexpected spreadsheet formula marker")
        writer.writerow(row)
    return output.getvalue()


def files():
    facts = snapshot.read()
    totals, programs, positions, options = review.review(facts)
    credits, totals["independent_review"] = audit.inspect(facts,programs,positions)
    notes = list(windows.calendar(facts))
    totals["calendar_annotations"] = len(notes)
    totals["calendar_annotation_programs"] = len({r["path"] for r in notes})
    return {"degree_credits.csv":_csv(credits),"calendar_notes.csv":_csv(notes),
            "coverage.json":json.dumps(totals,sort_keys=True,indent=2)+"\n",
            "programs.csv":_csv(programs),"positions.csv":_csv(positions),"research_options.csv":_csv(options)}


def verify():
    data = files()
    for name,contents in data.items():
        require((source.ROOT/name).read_text("utf8") == contents, f"Stale BU report {name}")
    return json.loads(data["coverage.json"])
