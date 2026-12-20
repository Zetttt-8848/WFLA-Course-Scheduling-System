"""Public CDS I3 school-level intervals. MIT has its own annual-series module."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import ZipFile

from ..common import check, digest, get, source_record
from ..common import read as archived
from .audit import progress, read
from .class_size import BANDS, SCOPE, TYPES, controls

FILE = "sections.json"
OUTSIDE = {
    "uci.edu": ("https://sites.uci.edu/irap/files/2026/05/2025-26-CDS-PDF-Upload.pdf", 2025, 40),
    "harvard.edu": ("https://oira.harvard.edu/files/2026/07/CDS_2025-2026.pdf", 2025, 28),
    "uchicago.edu": ("https://data.uchicago.edu/files/2026/08/CDS_2025-2026_to_publish-1.pdf", 2025, 30),
    "virginia.edu": ("https://api.sites.provost.virginia.edu/assets/285/CDS_2024-2025_508.pdf", 2024, 34),
    "bc.edu": ("https://www.bc.edu/content/dam/bc1/offices/irp/ir/cds/Boston_College_CDS_2024-2025_Final.pdf", 2024, 25),
}
LOCATORS = {"nyu.edu": 31, "unc.edu": 33}
DUPLICATE_YEAR = {"caltech.edu", "cornell.edu", "tufts.edu", "uci.edu", "ucla.edu", "usc.edu", "wfu.edu"}
ENCODING = {"caltech.edu", "tufts.edu"}
ZERO_ONLY = {"dartmouth.edu", "rice.edu", "ucsd.edu", "nd.edu", "wfu.edu", "yale.edu"}
NO_SUB = {"columbia.edu", "upenn.edu"}


def specs():
    items = {}
    for group in ("cds", "cds_extension"):
        for r in archived("../" + group + "_sources.json"):
            check(r["edition"] == "2025–26", "Unexpected CDS edition")
            key = r["school_id"]
            ix = len(r["files"]) - 1
            file = r["files"][ix]
            delta = {"bu.edu": 0, "upenn.edu": 0, "umich.edu": 2, "northwestern.edu": 2}.get(key, 1)
            page = None if r["layout"] == "xlsx" else r["I1_page"] + delta
            items[key] = (file["url"], 2025, page, group, ix, file["sha256"])
    for row in archived("../review.json"):
        if row["school_id"] in LOCATORS and row["subject"] == "staff":
            key = row["school_id"]
            items[key] = (row["url"], 2025, LOCATORS[key], None, 0, None)
    for key, entry in OUTSIDE.items():
        items[key] = (*entry, None, 0, None)
    return dict(sorted(items.items()))


def excel(raw):
    import openpyxl
    with ZipFile(BytesIO(raw)) as archive:
        check(sum(x.file_size for x in archive.infolist()) < 64_000_000, "Workbook size")
    book = openpyxl.load_workbook(BytesIO(raw), read_only=True, data_only=True, keep_links=False)
    try:
        cells = {x.coordinate: x.value for line in book["CDS-I"].iter_rows(min_row=39, max_row=52, max_col=11)
                 for x in line if x.value is not None}
    finally:
        book.close()
    check("Fall 2025" in cells["B39"] and "Fall 2025" in cells["B43"], "CDS-I year")
    rows = {}
    for label, key, index in zip(("CLASS SECTIONS", "CLASS SUB-SECTIONS"), TYPES, (49, 52), strict=True):
        check(cells[f"B{index}"] == label and [cells[c + str(index-1)] for c in "DEFGHIJK"] == BANDS, key)
        numbers = [cells.get(c + str(index)) for c in "DEFGHIJK"]
        check(all(type(x) in (int, float) and x == int(x) for x in numbers), key)
        rows[key] = list(map(int, numbers))
    return rows


def page_rows(words, key):
    # Read by position. On some pages the PDF text stream lists the
    # second band header before the first or puts all counts at the end.
    anchors = sorted((w[1], w[0]) for w in words if w[4] == "2-9")
    check(len(anchors) == (1 if key in ("cmu.edu", "unc.edu") else 2), key)
    centers = []
    for y, left in anchors:
        line = [(w[0], w[4]) for w in sorted(words) if abs(w[1] - y) < 2 and w[0] >= left - 8]
        check([s for _, s in line] == BANDS, (key, line))
        centers.append([x for x, _ in line])
    values = {k: [None] * len(BANDS) for k in TYPES}
    for x, y, _, _, text, *_ in words:
        if not re.fullmatch(r"\d+(?:,\d{3})*", text):
            continue
        if not anchors[0][0] + 5 < y < anchors[-1][0] + 36 or x < anchors[0][1] - 8:
            continue
        if len(anchors) == 1:
            index = int(y - anchors[0][0] > 20)
        else:
            index = int(y > anchors[1][0])
        cols = centers[min(index, len(anchors) - 1)]
        j = min(range(len(cols)), key=lambda i: abs(x - cols[i]))
        check(abs(cols[j] - x) < 24 and values[TYPES[index]][j] is None, (key, text, x, y))
        values[TYPES[index]][j] = int(text.replace(",", ""))
    return values


def pdf(raw, key, year, page_number):
    import pymupdf
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        p = doc[page_number - 1]
        words = p.get_text("words")
        text = " ".join(p.get_text().split())
        scope = text
        if key in ("stanford.edu", "yale.edu"):
            scope += " " + " ".join(doc[page_number - 2].get_text().split())
    if key in ENCODING:
        # Both original reports use a subset font for part of the
        # heading. The date was also checked against the rendered page.
        check("Fall 202\x18" in text, key)
        scope = scope.replace("Fall 202\x18", "Fall 2025")
    check(f"Fall {year}" in scope, key + " Fall marker")
    if key in DUPLICATE_YEAR - ENCODING:
        check("Common Data Set 2024-2025" in text, key + " header")
    return page_rows(words, key)


def checked(key, rows):
    info = controls(rows)
    check(info["sections"]["complete_bands_and_total"], key)
    if key in NO_SUB or key in ZERO_ONLY:
        check(rows["subsections"] == [None] * 7 + [0 if key in ZERO_ONLY else None], key)
    else:
        check(info["subsections"]["complete_bands_and_total"], key)
    return info


def metadata(key, year, page):
    return {
        "school_id": key, "term": str(year) + "-fall",
        "locator": "CDS-I D49:K49 and D52:K52" if page is None else f"PDF p.{page}",
        "header_year_conflict": key in DUPLICATE_YEAR,
        "year_basis": "Fall prompt in I3, with adjacent page for split tables",
        "status": ("no_subsection_values" if key in NO_SUB else "subsection_total_zero_bands_blank"
                   if key in ZERO_ONLY else "complete"),
    }


def load_bytes(item, cache=None):
    key, (url, year, page, group, ix, expected) = item
    suffix = "pdf" if page else "xlsx"
    path = cache / group / f"{key}-{ix}.{suffix}" if cache and group else None
    raw = path.read_bytes() if path and path.is_file() else get(url, maximum=16_000_000)
    check(0 < len(raw) <= 16_000_000, key)
    if page and expected:
        check(sha256(raw).hexdigest() == expected, key + " archived PDF changed")
    return raw


def collect_one(item, raw):
    key, (url, year, page, *_other) = item
    values = pdf(raw, key, year, page) if page else excel(raw)
    details = {**metadata(key, year, page), "values": values}
    return key, {**details, "controls": checked(key, values), "source": source_record(url, raw, details)}


def collect(cache=None, only=None):
    entries = {}
    items = [(k, v) for k, v in specs().items() if not only or k in only]
    with ThreadPoolExecutor(max_workers=2) as pool:
        for i in range(0, len(items), 2):
            # Fetch two downloads at most. Parse on a single thread.
            batch = items[i:i + 2]
            for item, raw in zip(batch, pool.map(lambda x: load_bytes(x, cache), batch), strict=True):
                key, report = collect_one(item, raw)
                entries[key] = report
    data = {"scope": SCOPE, "reports": entries}
    validate(data, only)
    return data


def validate(data, only=None):
    source_map = specs()
    if only:
        source_map = {k: source_map[k] for k in only}
    check(data["scope"] == SCOPE and set(data["reports"]) == set(source_map), "CDS I3 school set")
    out = []
    for key, (url, year, page, _, _, expected) in source_map.items():
        item = data["reports"][key]
        details = {**metadata(key, year, page), "values": item["values"]}
        src = item["source"]
        check(all(item[k] == v for k, v in details.items()), key)
        check(src["url"] == url and src["selected_sha256"] == digest(details), key + " source")
        check(src["observed_sha256"] == expected or not page or not expected, key + " PDF version")
        stats = checked(key, item["values"])
        check(stats == item["controls"], key + " controls")
        out.append({"school_id": key, "term": details["term"],
                    "sections": stats["sections"]["reported_total"],
                    "subsections_complete": stats["subsections"]["complete_bands_and_total"],
                    "size_bands": 7, "header_year_conflict": details["header_year_conflict"]})
    return out


def progress_rows():
    for result in validate(read(FILE)):
        key = result.pop("school_id")
        yield from progress({"school_id": key}, [result], "cds_i3_enrolled_section_size", FILE,
                            "institutional_section_size_bands_without_subject_ids_or_capacity")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("check", "replay"))
    p.add_argument("--school", action="append", choices=sorted(specs()))
    p.add_argument("--cache", type=Path, help="Read existing cds/ and cds_extension/ caches before network")
    args = p.parse_args()
    old = read(FILE)
    validate(old)
    only = set(args.school or old["reports"])
    changes = []
    if args.mode == "replay":
        latest = collect(args.cache, only)
        for key in sorted(only):
            src = old["reports"][key]["source"]
            new = latest["reports"][key]["source"]
            check(new["selected_sha256"] == src["selected_sha256"], key + " changed values")
            if new["observed_sha256"] != src["observed_sha256"]:
                changes.append(key)
    counts = {k: sum(old["reports"][school]["status"] == k for school in only)
              for k in sorted({r["status"] for r in old["reports"].values()})}
    print(json.dumps({"mode": args.mode, "schools": len(only), "coverage": counts,
                      "changed_raw_same_selected": changes}, ensure_ascii=True))


if __name__ == "__main__":
    main()
