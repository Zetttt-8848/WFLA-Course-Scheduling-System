"""Web-read Johns Hopkins CDS I3 history. No claimed local PDF or fictitious raw digest."""
from __future__ import annotations

import argparse
from pathlib import Path
import re

from ..common import check, digest
from .audit import progress, read
from .class_size import BANDS, TYPES, controls

FILE = "jhu_i3.json"
ROOT = "https://oira.jhu.edu/wp-content/uploads/"
DOCS = {
    "2022": ("CDS_2022-2023-3.19.24.pdf", 26),
    "2023": ("CDS_2023-2024_JHU_20250401.pdf", 27),
    "2024": ("CDS_2024-2025_JHU.pdf", 29),
    "2025": ("2025-2026-CDS-Johns-Hopkins-University-v2.pdf", 34),
}
COUNTS = [476, 734, 135, 75, 31, 59, 41, 1551]
META = {
    "school_id": "jhu.edu", "bands": BANDS, "method": "Published PDF text read on web, I3",
    "coverage": "Historical reference only. COVID-related moves to online teaching included per Fall 2022 instructions.",
    "missing": "Seven blank cells with printed zero in Total do not establish zero sections.",
}


def source(year, rows):
    name, page = DOCS[year]
    return {"url": ROOT + name, "pdf_page": page, "accessed_utc": "2026-12-20",
            "observed_sha256": None, "selected_sha256": digest(rows)}


def from_rows(lines):
    values = {}
    for k, printed in zip(TYPES, lines, strict=True):
        n = [int(v.replace(",", "")) for v in printed]
        if n == [0]:
            n = [None] * 7 + [0]
        check(len(n) == 8, "I3 length")
        values[k] = n
    controls(values)
    return values


def web_transcription():
    missing = [["0"], ["0"]]
    labels = {"2022": ["476 734 135 75 31 59 41 1551".split(), ["0"]],
              "2023": missing, "2024": missing, "2025": missing}
    facts = {k: from_rows(v) for k, v in labels.items()}
    return {**META, "sources": {k: source(k, row) for k, row in facts.items()}, "facts": facts,
            "controls": {k: controls(row) for k, row in facts.items()}}


def validate(data):
    check(all(data[k] == v for k, v in META.items()), "JHU metadata")
    check(set(data["facts"]) == set(data["controls"]) == set(data["sources"]) == set(DOCS), "JHU snapshots")
    for y, row in data["facts"].items():
        check(data["sources"][y] == source(y, row) and controls(row) == data["controls"][y], y)
        check(row["subsections"] == [None] * 7 + [0] and
              row["sections"] == (COUNTS if y == "2022" else [None] * 7 + [0]), y)
    check(data == web_transcription(), "JHU transcription")
    return [{"term": "2022-fall", "sections": COUNTS[-1], "size_bands": 7, "subsections_complete": False,
             "subsequent_falls_unconfirmed": 3, "manual_web_read": True}]


def verify_text(text, year):
    """Optional independent re-entry from a public PDF's selected I3 page text."""
    body = " ".join(text.replace("\x02", " ").split())
    check("Fall " + year in body and "Undergraduate Class Size" in body, "I3 scope")
    pieces = body.split(" ".join(BANDS))
    check(len(pieces) == 3, "Count rows")
    lines = []
    for part in pieces[1:]:
        match = re.match(r" ((?:\d+(?:,\d{3})* ){1,7}\d+(?:,\d{3})*|0)(?: |$)", part)
        check(match, "I3 text order or missing values")
        lines.append(match.group(1).split())
    check(from_rows(lines) == read(FILE)["facts"][year], year)


def progress_rows():
    data = read(FILE)
    yield from progress(data, validate(data), "jhu_cds_i3_historical_size", FILE,
                        "2022_only_recent_bands_blank_no_current_counts_or_capacity")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("check", "compare"))
    p.add_argument("--year", choices=DOCS)
    p.add_argument("--text", type=Path, help="Local UTF-8 text of the specified I3 page")
    args = p.parse_args()
    summary = validate(read(FILE))
    if args.mode == "compare":
        if not (args.year and args.text):
            p.error("compare requires --year and --text")
        verify_text(args.text.read_text("utf8"), args.year)
    print(args.mode, summary)


if __name__ == "__main__":
    main()
