"""Position-aware PDF parsing. No page prose or coordinate dump is part of the release."""

from __future__ import annotations

import re

from ...model import clean
from ...verify import require

SEASONS = ("Fall", "Spring")
HEADERS = ("FRESHMAN", "SOPHOMORE", "JUNIOR", "SENIOR")


def cx(r):
    return (r[0] + r[2]) / 2


def cy(r):
    return (r[1] + r[3]) / 2


def visible(page, drawings):
    """Ignore text fully covered by a later opaque panel, e.g. old titles behind replacements."""
    for span in page.get_texttrace():
        if span["type"] == 3:
            continue
        a, b, c, d = span["bbox"]
        v = "".join(chr(t[0]) for t in span["chars"])
        if not v.strip():
            continue
        if any(x["rect"].x0 <= a and x["rect"].y0 <= b and x["rect"].x1 >= c and x["rect"].y1 >= d
               and x["seqno"] > span["seqno"] and x.get("fill_opacity") == 1.0 for x in drawings):
            continue
        yield (a, b, c, d, v)


def join(lines):
    parts = []
    for r in lines:
        parts.append(r[4])
    return clean(" ".join(parts))


def read_grid(page):
    require((round(page.rect.width), round(page.rect.height)) == (960, 540), "new chart format")
    drawings = page.get_drawings()
    spans = list(visible(page, drawings))
    titles = sorted([x for x in spans if 90 < cy(x) < 130 and x[4].strip() in HEADERS], key=cx)
    terms = sorted([x for x in spans if 130 < cy(x) < 163 and x[4].strip() in ("FALL", "SPRING")], key=cx)
    require([x[4].strip() for x in titles] == list(HEADERS), "year headers")
    require([x[4].strip() for x in terms] == ["FALL", "SPRING"] * 4, "season headers")
    x = [cx(t) for t in terms]
    require(all(abs(cx(t) - (x[2*k]+x[2*k+1])/2) < 14 for k, t in enumerate(titles)), "year spans")
    cells = [d["rect"] for d in drawings if d["type"] == "fs" and
             100 < d["rect"].width < 120 and 20 < d["rect"].height < 90 and 164 < cy(d["rect"]) < 485]
    grid = [sorted([r for r in cells if abs(cx(r)-z) < 10], key=cy) for z in x]
    require(sum(map(len, grid)) == len(cells) and all(3 <= len(col) <= 6 for col in grid), "cell boundaries")
    positioned = [[[] for r in col] for col in grid]
    for line in spans:
        i = min(range(8), key=lambda k: abs(cx(line)-x[k]))
        if not grid[i][0].y0 <= cy(line) <= grid[i][-1].y1:
            continue
        j = min(range(len(grid[i])), key=lambda k: abs(cy(grid[i][k])-cy(line)))
        z = grid[i][j]
        require(z.x0 - 5 <= cx(line) <= z.x1 + 5 and z.y0 - 5 <= cy(line) <= z.y1 + 5, "line outside cell")
        positioned[i][j].append(line)
    return [[join(lines) for lines in col] for col in positioned], join([s for s in spans if cy(s) < 90])


def metadata(page):
    s = clean(page.get_text())
    editions = sorted(set(re.findall(r"(20\d\d[-–]20\d\d) USC CATALOGUE", s)))
    updated = sorted(set(re.findall(r"UPDATED ([A-Z]+ 20\d\d)", s)))
    units = sorted(set(int(n) for n in re.findall(r"(\d{3}) UNITS", s)))
    return editions, updated, units
