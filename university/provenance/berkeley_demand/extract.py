"""Bounded parsers for a single public PDF. Keep source rows transient."""

from __future__ import annotations

from hashlib import sha256
from io import BytesIO
from itertools import pairwise
import re

URL = "https://academic-senate.berkeley.edu/sites/default/files/aepe_enrollmentcapacitymemo_july2025.pdf"
PDF_DIGEST = "dbfdaa0e080730a66c1aec0e91e951a74b04094e1b493c6b2168a21353ced365"
TERMS = ("2024-fall", "2025-spring")
AREAS = ("stem", "composition", "cultures", "language", "division", "appendix")
# (PDF page, table index, category, first-column border width, expected data rows).
BLOCKS = [
    (6, 0, "stem", 120, 23), (7, 0, "stem", 120, 14),
    (7, 1, "composition", 123, 12), (8, 0, "composition", 123, 9),
    (8, 1, "cultures", 128, 14), (9, 0, "cultures", 128, 5),
    (9, 1, "language", 127, 4),
    (9, 2, "division", 191, 1), (10, 0, "division", 191, 14),
    *[(i, 0, "appendix", 101, n) for i, n in enumerate((19, 23, 17, *([21] * 8), 18), 11)],
]
# Document points. The controls above are independent of these vertical cut lines.
MAIN = (34, 137, 219, 255, 291, 327, 366, 399, 435, 471, 507, 546, 581)
SUPPLEMENT = (34, 169, 204, 237, 273, 316, 360, 410, 444, 481, 521, 568)
DIVISIONS = (30, 226, 299, 400, 472, 568)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(data):
    require(len(data) == 761071 and sha256(data).hexdigest() == PDF_DIGEST,
            "This parser requires the reviewed 22-page July 2025 memo. Inspect revised editions separately.")


def extract(data):
    """Use the first column's vector rules and place word centers in their actual term."""
    validate(data)
    import pymupdf

    results = []
    with pymupdf.open(stream=data, filetype="pdf") as pdf:
        require(len(pdf) == 22, "Page count changed")
        for n, _, area, marker, count in BLOCKS:
            page = pdf[n - 1]
            borders = sorted((b.y0 + b.y1) / 2 for shape in page.get_drawings()
                             if (b := shape["rect"]).height < 1.2 and b.x0 < 45
                             and abs(b.width - marker) < .45)
            require(len(borders) >= count + 1, f"Missing horizontal rules on p. {n}")
            borders = borders[-(count + 1):]
            require(all(15 < b - a < 50 for a, b in pairwise(borders)), "Unexpected row geometry")
            x = {"appendix": MAIN, "division": DIVISIONS}.get(area, SUPPLEMENT)
            words = page.get_text("words")
            for j, (top, bottom) in enumerate(pairwise(borders), 1):
                cells = [" ".join(w[4] for w in words if top < (w[1] + w[3])/2 < bottom and
                                  left < (w[0] + w[2])/2 < right)
                         for left, right in pairwise(x)]
                results.append((area, n, j, *cells))
    return results


def alternate(data):
    """Independent optional table reconstruction via pdfplumber's line and cell detector."""
    validate(data)
    import pdfplumber

    results = []
    with pdfplumber.open(BytesIO(data)) as pdf:
        tables = {n: pdf.pages[n - 1].extract_tables() for n in range(6, 23)}
    for n, index, area, _, count in BLOCKS:
        table = tables[n][index]
        # Decorative separator columns and a split empty gutter in the first STEM table.
        if area == "division":
            ids = (0, 1, 2, 4, 5)
        elif area == "appendix":
            ids = tuple(range(12))
        elif n == 6:
            ids = (0, 1, 2, 3, 4, 6, 8, 9, 10, 11, 12)
        else:
            ids = (0, 1, 2, 3, 4, 5, 7, 8, 9, 10, 11)
        groups = []
        for row in table:
            if row[0]:
                groups.append([[] for _ in ids])
            if groups:
                for i, col in enumerate(ids):
                    if row[col]:
                        groups[-1][i].append(row[col])
        data_rows = groups[1:] if groups[0][0][0] in {"Courses", "Division"} else groups
        require(len(data_rows) == count, f"Alternate parser row count mismatch on page {n}")
        for j, cols in enumerate(data_rows, 1):
            cells = [" ".join(" ".join(c).split()) for c in cols]
            results.append((area, n, j, *cells))
    return results


def decode(records):
    """Keep absent term cells empty. All five numerical fields must travel together."""
    out = {name: [] for name in AREAS}
    for area, page, seq, *cells in records:
        require(all(isinstance(s, str) for s in cells), "Unexpected cell type")
        if area == "division":
            require(len(cells) == 5 and cells[0] and cells[1].isdecimal() and cells[3].isdecimal(),
                    "Invalid division controls")
            out[area].append(dict(division=cells[0], page=page, fall=int(cells[1]), spring=int(cells[3])))
            continue
        key = (area, page, seq)
        div = cells.pop(0) if area == "appendix" else None
        name = cells.pop(0)
        require(name and (div or area != "appendix") and len(cells) == 10, f"Invalid row at {key}")
        for term, values in zip(TERMS, (cells[:5], cells[5:]), strict=True):
            if not any(values):
                continue
            require(re.fullmatch(r"\d+ \d+ \d+% \d+ \d+", " ".join(values)),
                    f"Invalid term cells at {key} {term}")
            enrolled, limit, shown, wait, reject = [int(x.rstrip("%")) for x in values]
            require(limit > 0, f"Invalid limit at {key} {term}")
            out[area].append(dict(page=page, row=seq, term=term, division=div, course=name,
                                  enrolled=enrolled, limit=limit, shown_pct=shown, waitlisted=wait, rejected=reject))
    for area, items in out.items():
        keys = [(x["term"], x["course"]) if "course" in x else x["division"] for x in items]
        require(len(keys) == len(set(keys)), f"Duplicate term-course in {area}")
    return out
