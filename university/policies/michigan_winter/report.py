"""Reproduce the public review using local facts. Never request live registration data."""
from __future__ import annotations

import csv
from io import StringIO
import json

from ...catalogs.verify import require
from . import audit, calendar, screen


def _csv(rows):
    out = StringIO(newline="")
    writer = csv.DictWriter(out,fieldnames=tuple(rows[0]),lineterminator="\n")
    writer.writeheader()
    for item in rows:
        require(all(not v.lstrip().startswith(("+","-","=","@")) for v in item.values() if type(v) is str),
                "Unexpected spreadsheet formula prefix")
        writer.writerow(item)
    return out.getvalue()


def files():
    rows = list(calendar.sections())
    data, exams, examples, pairs = screen.analyze(rows)
    audit.verify(data,exams,examples,pairs)
    return {"review.json":json.dumps(data,indent=2,sort_keys=True)+"\n",
            "exam_candidates.csv":_csv(exams), "exam_only.csv":_csv(examples)}


def verify():
    artifacts = files()
    for name, text in artifacts.items():
        require((calendar.ROOT/name).read_text("utf-8") == text, f"Stale Winter 2027 file {name}")
    return json.loads(artifacts["review.json"])
