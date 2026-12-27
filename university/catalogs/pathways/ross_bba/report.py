"""Small deterministic exports without student information or individual identifiers."""
from __future__ import annotations

import csv
from io import StringIO
import json

from ...verify import require
from . import audit, changes, evidence, figure, plans, scope, winter


def _csv(rows):
    stream = StringIO(newline="")
    w = csv.DictWriter(stream,fieldnames=tuple(rows[0]),lineterminator="\n")
    w.writeheader()
    for row in rows:
        require(all(not v.lstrip().startswith(("=","+","-","@")) for v in row.values() if type(v) is str),
                "Unsafe export field")
        w.writerow(row)
    return stream.getvalue()


def files():
    data = evidence.load()
    editions, contrast, rows = plans.review(data)
    audit.audit_plans(editions,contrast,rows)
    change_summary, changes_by_start = changes.review(data.pairs)
    audit.audit_changes(data,change_summary,changes_by_start,changes.classify)
    src = data.sources
    review = dict(school_id=src["school_id"], program_id=src["program_id"], checked=src["checked"],
                  source_method=src["acquisition"]["method"], academic_year="2026-27",
                  program_scope="Ross BBA, direct entry with separate admission-route notes",
                  version_comparison=editions, overview_comparison=contrast, registration_context=scope.registration(data),
                  calendar=winter.notes(), winter_2027=change_summary,
                  winter_status="published_registration_guidance", eligibility=None, section_capacity=None,
                  actual_enrollment=None, faculty_assignment=None, travel=None, student_load=None,
                  whole_campus_feasibility=None, K=None, N=None, hard_violations=None, pass_95=None)
    return {"review.json": json.dumps(review,ensure_ascii=False,indent=2,sort_keys=True) + "\n",
            "year_check.csv":_csv(rows), "change_bounds.csv":_csv(changes_by_start),
            "pairs.svg":figure.chart(data.pairs), "teaching_dates.csv":_csv(winter.templates()),
            "special_finals.csv":_csv(winter.special(data))}


def verify():
    artifacts = files()
    for name,content in artifacts.items():
        require((evidence.ROOT / name).read_text("utf-8") == content, f"Stale Ross report {name}")
    return json.loads(artifacts["review.json"])
