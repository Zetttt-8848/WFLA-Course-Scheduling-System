"""Materialize the review without exposing or changing student-level schedules."""
from __future__ import annotations

import csv
import io
import json

from ....verify import require
from ...reach15 import fall
from .. import index
from . import audit, bound, figure, windows, legacy


def _csv(headers, records):
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(headers)
    for record in records:
        require(len(record) == len(headers), "CSV shape")
        # Signed integers are real measurements or arithmetic. Formula strings are not permitted.
        require(all(not isinstance(x,str) or not x.lstrip().startswith(("=","+","-","@"))
                    for x in record), "unsafe CSV string")
        writer.writerow(record)
    return out.getvalue()


def overview(lines):
    names = ("degree", "sample_year", "semester_position", "line", "units_min", "units_max", "has_choice",
             "printed_number", "metadata_number", "metadata_units", "title_matches", "school_link",
             "fall_section_numbers", "pair_screen_status")
    def row(r):
        item = r["course"] or {}
        return [r["degree"],r["year"],r["semester"],r["line"],r["minimum"],r["maximum"],r["choice"],
                item.get("printed",r.get("excluded_printed_number")),item.get("index_number"),item.get("index_units"),
                item.get("title_match"),
                index.HOST+item["path"] if item else None," | ".join(r["sections"]),r["status"]]
    return _csv(names,map(row,lines))


def sections(lines):
    _, archive = fall.archive()
    codes = sorted({r["code"] for r in lines if r["sections"]})
    return _csv(("printed_course","section","component","units","weekly_display","clearance_icon",
                 "room","travel_minutes","permission","available_seats"),
                ((code,r["section"],r["component"],r["units"],r["schedule"],r["clearance_icon"],
                  None,None,None,None) for code in codes for r in archive[code]["rows"]))


def files():
    study,lines = windows.review()
    cases = bound.cases(study["common_order_observations"])
    audit.verify(study,lines,cases)
    keys = tuple(cases[0])
    historical = legacy.probe(lines)
    names = tuple(historical[0])
    return {"review.json": json.dumps(study, ensure_ascii=False, indent=2, sort_keys=True)+"\n",
            "sample_lines.csv": overview(lines),
            "historical_sensitivity.csv": _csv(names, ([item[k] for k in names] for item in historical)),
            "fall_sections.csv": sections(lines),
            "conditions.csv": _csv(keys, ([item[key] for key in keys] for item in cases)),
            "changeovers.svg": figure.chart(study["common_order_observations"])}
