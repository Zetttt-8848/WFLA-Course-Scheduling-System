"""Optional read-only cross-check against a lawfully obtained local Fields PDF."""
from __future__ import annotations

import argparse
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import re

from .records import RELEASE, YEARS
from ...model import packed, read_rows
from ...verify import require

YEAR = re.compile(r"\bAY\s+(20\d{2})\s*[-–—]\s*(20\d{2})\b", re.I)


def inspect_table(ch, pages):
    """Return discrepancies, never silently reconcile digits, omitted rows, or order."""
    first = ch["first"]
    table = "\n".join(pages[p] for p in range(ch["statistics"], ch["last"] + 1))
    start = re.search(r"Number\s+of\s+Concentrators\b", table, re.I)
    if not start:
        return ["missing_table_heading"]
    table = table[start.end():]
    complaints = []
    if first != 100 and not re.search(r"December\s+2025", table, re.I):
        complaints.append("reference_date")
    expected = YEARS[2:] if first == 113 else YEARS
    if tuple(f"{a}-{b}" for a, b in YEAR.findall(table)) != expected:
        complaints.append("header_order")
    tail = YEAR.sub(" ", table)
    if first == 100:
        if len(re.findall(r"\bN/A\b", tail, re.I)) != 30:
            complaints.append("new_concentration_missing")
        return complaints
    # Read all series on a page in order. If the extraction interleaves
    # columns or attaches page numbers, request manual review.
    expected_by_page = defaultdict(list)
    for page, row in ch["series"]:
        expected_by_page[page].extend(row)
    for page, values in expected_by_page.items():
        raw = pages[page]
        if page == ch["statistics"]:
            raw = re.split(r"Number\s+of\s+Concentrators\b", raw, flags=re.I)[-1]
        nums = [int(n) for n in re.findall(r"(?<!\S)(\d+)(?!\S)", YEAR.sub(" ", raw))]
        possible = [i for i in range(len(nums) - len(values) + 1) if nums[i:i+len(values)] == values]
        if len(possible) != 1:
            complaints.append(f"page_{page}_expected_one_matching_sequence")
    return complaints


def check(path):
    import pymupdf

    rows = read_rows(RELEASE / "tables.jsonl")
    issues = {}
    with pymupdf.open(path) as document:
        require(document.is_pdf and len(document) == 400, "expected 400-page Fields PDF")
        for ch in rows:
            attempts = []
            for sort in (False, True):
                pages = {p: document[p].get_text("text", sort=sort)
                         for p in range(ch["statistics"], ch["last"] + 1)}
                problems = inspect_table(ch, pages)
                if not problems:
                    break
                attempts.append(problems)
            else:
                issues[ch["first"]] = attempts
    h = sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return {"local_sha256": h.hexdigest(), "matched_tables": len(rows) - len(issues),
            "review_by_chapter_start": issues, "certifies_original_pdf": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    result = check(parser.parse_args().pdf)
    print(packed(result))
    raise SystemExit(1 if result["review_by_chapter_start"] else 0)
