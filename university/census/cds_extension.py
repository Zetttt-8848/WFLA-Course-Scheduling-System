"""Five additional public CDS reports with independent B1 layout checks."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import cds
from .detail import check, lines
from .source import read


def penn(b, staff):
    # B1 here counts degree-seeking students in traditional programs only.
    cells = cds.selection(b, "^B1 Total degree-seeking ")
    check(len(cells) == 4, "Penn FT/PT")
    full, part = sum(cells[:2]), sum(cells[2:])
    ug, = cds.selection(b, "^B1 Total of all undergraduate degree-seeking students")
    grad, = cds.selection(b, "^B1 Total of all graduate degree-seeking students")
    total, = cds.selection(b, "^B1 GRAND TOTAL ALL STUDENTS")
    count = cds.selection(staff, r"^I1 a\) Total number of instructional faculty")
    check(len(count) == 3 and any("degree-seeking students enrolled in traditional" in s for s in b),
          "Penn scope")
    _, degree, overall = cds.selection(b, "^B2 TOTAL ")
    check(degree == ug and overall >= degree, "Penn B2")
    return [full, part, ug, grad, total, *count], dict(b2_degree_seeking=degree, b2_undergraduates=overall)


def counts(raw, ref):
    layout = ref["layout"]
    if layout == "xlsx":
        values, signature = cds.workbook(raw)
        check(signature == ref["files"][0]["cells_sha256"], "Wisconsin")
        return values, {}
    import pymupdf
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        check("2025-2026" in lines(doc, 1)[0], ref["school_id"])
        b = lines(doc, ref["B1_attendance_page"])
        i = lines(doc, ref["I1_page"])
        if layout == "penn":
            return penn(b, i)
        if layout == "split":
            b += lines(doc, ref["B1_totals_page"])[:3]
            layout = "pair"
        elif layout == "austin":
            # UT's PDF font reads initial T as 7 in this one row.
            b = [s.replace("7otal Undergraduate Students", "Total Undergraduate Students") for s in b]
            layout = "across"
        return cds.parse_rows(layout, b, b, i), {}


def verify(rows, sources):
    cds.validate(rows, sources)
    ids = {r["school_id"] for r in rows}
    check(ids.isdisjoint(r["school_id"] for r in read("cds.json")), "CDS duplicate school")
    for row in rows:
        if row["school_id"] == "upenn.edu":
            check(row["b2_degree_seeking"] == row["undergraduates"] == 9989 and
                  row["b2_undergraduates"] == 11236, "Penn B2 and B1")
        elif set(row) != {"school_id", "edition", *cds.COLUMNS}:
            raise ValueError(row["school_id"])


def extract(cache, sources):
    cache.mkdir(parents=True, exist_ok=True)
    rows = []
    # Sequential downloads avoid repeated requests to the same file host.
    for ref in sources:
        raw, = cds.inputs(cache, ref)
        values, extra = counts(raw, ref)
        rows.append(dict(school_id=ref["school_id"], edition=ref["edition"],
                         **dict(zip(cds.COLUMNS, values, strict=True)), **extra))
    verify(rows, sources)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("verify", "replay", "export"))
    parser.add_argument("--cache", type=Path, default=Path("tmp/census/cds_extension"))
    args = parser.parse_args()
    sources = read("cds_extension_sources.json")
    if args.mode == "verify":
        verify(read("cds_extension.json"), sources)
    else:
        rows = extract(args.cache, sources)
        if args.mode == "replay":
            check(rows == read("cds_extension.json"), "CDS replay")
        else:
            Path(__file__).with_suffix(".json").write_text(
                json.dumps(rows, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(f"OK: {len(sources)} additional CDS reports")


if __name__ == "__main__":
    main()
