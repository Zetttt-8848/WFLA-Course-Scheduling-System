"""Latest visible non-empty I3 main section distribution in the four reviewed batches."""
from __future__ import annotations

from collections import Counter
import json

from ..common import check
from ..common import read as archived
from . import brown, jhu_i3, mit_classes, sections
from .audit import read
from .class_size import analyze


def snapshots():
    for module in (sections, mit_classes, brown, jhu_i3):
        d = read(module.FILE)
        module.validate(d)
        if module is sections:
            for key, report in d["reports"].items():
                yield key, report["term"][:4], report["values"], report["source"], report["header_year_conflict"], module.FILE
        elif module is brown:
            row = {"sections": d["facts"]["bands"], "subsections": [None] * 8}
            yield d["school_id"], "2025", row, d["sources"]["bands"], False, module.FILE
        else:
            for year, row in d["facts"].items():
                counts = row["values"] if module is mit_classes else row
                yield d["school_id"], year, counts, d["sources"][year], False, module.FILE


def latest():
    selected = {}
    for school, year, rows, src, conflict, file in snapshots():
        info = analyze(rows["sections"])
        if not info["complete_bands_and_total"] or not info["reported_total"]:
            continue
        if school in selected and int(year) <= selected[school]["fall_year"]:
            continue
        sub = analyze(rows["subsections"])
        selected[school] = {
            "school_id": school, "fall_year": int(year),
            "section_counts": rows["sections"][:-1], "sections": info["reported_total"],
            "subsection_counts": rows["subsections"][:-1],
            "confirmed_subsections": sub["reported_total"] if sub["complete_bands_and_total"] else None,
            "header_year_conflict": conflict, "manual_web_read": src["observed_sha256"] is None,
            "source_url": src["url"], "source_file": file,
        }
    check(set(selected) == {r["school_id"] for r in archived("../crosswalk.json")}, "I3 target set")
    return [selected[k] for k in sorted(selected)]


def summary():
    rows = latest()
    return {"schools": len(rows), "by_fall": dict(sorted(Counter(r["fall_year"] for r in rows).items())),
            "complete_subsection_rows": sum(r["confirmed_subsections"] is not None for r in rows),
            "header_year_conflicts": sum(r["header_year_conflict"] for r in rows),
            "manual_web_reads": sum(r["manual_web_read"] for r in rows)}


if __name__ == "__main__":
    print(json.dumps(summary(), ensure_ascii=True))
