"""Recover visible USC handbook cells from paper coordinates on one reviewed PDF."""
from __future__ import annotations

import re

from ...model import clean
from ...verify import require
from .panels import GRID_PAGES, layout

NUM = re.compile(r"\d(?:[-.]\d)?")
TOKEN = re.compile(r"\b([A-Z]{2,5})\s*(\d{3}[A-Za-z]{0,3})\b")
YEAR = {"FIRST YEAR": 1, "SECOND YEAR": 2, "THIRD YEAR": 3, "FOURTH YEAR": 4}


def middle(span):
    x, _, right, _ = span["bbox"]
    return (x + right) / 2


def texts(page):
    return [s for block in page.get_text("dict")["blocks"] for line in block.get("lines", [])
            for s in line["spans"] if s["text"].strip()]


def positions(page, spans):
    # Text in the PDF content stream can have been painted over in a revision.
    # Keep the visible text only. Pages with diagrams have two flat color fills.
    import pymupdf
    panels = [v for v in page.get_drawings() if v.get("fill") and v["rect"].width > 30
              and v["rect"].height > 24]
    covered = set()
    for span in page.get_texttrace():
        for v in panels:
            if v["seqno"] <= span["seqno"] or not v["rect"].intersects(pymupdf.Rect(span["bbox"])):
                continue
            for _, _, pt, _ in span["chars"]:
                if v["rect"].contains(pymupdf.Point(pt)):
                    covered.add(tuple(round(q, 1) for q in pt))
    visible = [s for s in spans if tuple(round(q, 1) for q in s["origin"]) not in covered]
    return visible, panels


def headings(n, spans):
    data = sorted([(middle(s), s["origin"][1], s["text"].strip().lower())
                   for s in spans if s["text"].strip() in ("FALL", "SPRING")],
                  key=lambda v: (round(v[1] / 8), v[0]))
    if n == 28:
        # Spring is printed over a pair of second-year boxes. Two adjacent
        # boxes have no explicit header. Keep these in their own block.
        require(data[6][2] == "spring" and abs(data[6][1] - 442) < 2, "BMEL header")
        data[6:7] = [(x, 442, "spring" if x < 185 else None) for x in (88, 150, 218, 280)]
        # Finish Mechanical (left, lower) before Molecular-Cellular (right, higher).
        data = data[:10] + data[14:] + data[10:14]
    expected = [season for _, _, periods, _ in layout(n) for _, season in periods]
    require(expected == [season for _, _, season in data], "semester headings")
    years = [YEAR[s["text"].strip()] for s in spans if s["text"].strip() in YEAR]
    required = [year for _, _, periods, _ in layout(n) for year, season in periods if season == "fall"]
    if n == 28:
        required.append(2)
    require(sorted(years) == sorted(required), "year headings")
    return data


def visible_cells(page, n, spans):
    import pymupdf
    words, fills = positions(page, spans)
    assigned = set()
    for col, (x, y, _) in enumerate(headings(n, spans), 1):
        for row in range(1, 7):
            midpoint = y + 3 + 38.65 * (row - 0.5)
            covers = [v for v in fills if v["rect"].contains(pymupdf.Point(x, midpoint))]
            if not covers or covers[-1]["fill"][2] > 0.5:
                break
            color = "cardinal" if covers[-1]["fill"][0] < 0.9 else "gold"
            group = [s for s in words if (s["color"] == 0xffffff) == (color == "cardinal")
                     and abs(middle(s) - x) < 30.9 and -17 < s["origin"][1] - midpoint < 21.6]
            group.sort(key=lambda s: (round(s["origin"][1]), middle(s)))
            for span in group:
                require(id(span) not in assigned, "shared text across cells")
                assigned.add(id(span))
            yield (n, col, row), color, group
    for s in words:
        if s["color"] == 0xffffff and 37 < middle(s) < 580 and s["origin"][1] < 730 and s["size"] < 10:
            require(id(s) in assigned, "unplaced text")


def split(addr, spans):
    primary, secondary, numbers = [], [], []
    for s in spans:
        value = s["text"].strip()
        size = s["size"]
        if size < 6.15 and NUM.fullmatch(value):
            numbers.append(value)
        elif size >= 7.4 or (size >= 6.25 and "Italic" not in s["font"] and s["font"] != "National-Regular"):
            primary.append(value)
        elif value == "OR" or addr in {(27, 2, 5), (27, 6, 4), (28, 5, 2)}:
            primary.append(value)
        else:
            secondary.append(value)
    require(len(numbers) == (0 if addr == (42, 16, 2) else 1), "unit cell")
    title, notes = clean(" ".join(primary)), clean(" ".join(secondary))
    if addr == (33, 4, 5):
        require((title, notes) == ("ARCH 214", "AG"), "architecture suffix")
        title, notes = "ARCH 214AG", ""
    if addr == (44, 13, 2):
        require((title, notes) == ("EE 364 MATH 407", "MATH 225 or 245 or MATH 226"), "CECS choice")
        title, notes = "EE 364 or MATH 407", "MATH 225 or 245 MATH 226"
    if addr in {(30, 1, 2), (30, 2, 1)}:
        require(notes.endswith(" or GE A"), "CHE 120 choice")
        title += " or GE A"
        notes = notes.removesuffix(" or GE A")
    return title, notes, numbers[0] if numbers else None


def normalized(title):
    title = clean(title.replace("#", "").replace("*", ""))
    # Expand only observed shorthand where the previous subject is unambiguous.
    if title.startswith("CSCI ELECTIVE ("):
        return "CSCI ELECTIVE", ["CSCI " + code for code in re.findall(r"\d{3}", title)], "menu"
    expanded = re.sub(r"\b(MATH|ITP|BUAD|CSCI) (\d{3}) (or|OR) (\d{3})\b", r"\1 \2 or \1 \4", title)
    expanded = expanded.replace("CSCI 353 or 356 or 360", "CSCI 353 or CSCI 356 or CSCI 360")
    expanded = expanded.replace("MATH 226/229", "MATH 226/MATH 229")
    expanded = expanded.replace("400-level BME Course", "400-LEVEL BME COURSE")
    codes = [a + " " + b for a, b in TOKEN.findall(expanded) if a != "OR"]
    # Classify the public placeholders separately. No text descriptions or instructor data.
    slot = TOKEN.sub(" ", expanded)
    if codes:
        slot = clean(re.sub(r"\b(?:OR|or)\b", " ", slot).strip("/,: "))
    slot = re.sub(r"\s+", " ", slot).strip("/,: ")
    if re.fullmatch(r"[/,\s]+", slot or " "):
        slot = ""
    if slot in ("Senior Project", "Senior Projects"):
        slot = "senior_project"
    if slot and slot not in {"senior_project", "Recommended"}:
        require(re.fullmatch(r"[A-Z0-9() /:#-]+", slot.replace(" or ", " OR ").replace("(gw OR gp as needed)", "")
                             .replace("(gw gp as needed)", "").strip()), "new slot type " + slot)
    if not codes:
        relation = "placeholder"
    elif "/" in expanded and len(codes) > 1:
        relation = "slash_review"
    elif len(codes) > 1:
        relation = "one_of" if re.search(r"\bor\b", expanded, re.I) else "review"
    elif re.search(r"\bor\b", expanded, re.I):
        relation = "mixed_choice"
    else:
        relation = "single"
    return slot or None, codes, relation


def parse_cell(addr, color, group):
    title, notes, units = split(addr, group)
    require(title, "empty cell")
    slot, codes, kind = normalized(title)
    result = {"row": addr[2], "units": units, "color": color, "kind": kind, "codes": codes}
    if slot:
        result["slot"] = slot
    if "#" in title or "*" in title:
        result["marker"] = "".join(c for c in title if c in "#*")
    references = [a + " " + b for a, b in TOKEN.findall(notes) if a != "OR"]
    if references:
        result["annotation_codes"] = references
        if re.search(r"(?<![A-Za-z])\d{3}", TOKEN.sub("", notes)):
            result["unexpanded_number"] = True
        if "(" in notes:
            result["parentheses"] = True
        if re.search(r"\bor\b", notes, re.I):
            result["or_in_annotation"] = True
    if "co-req" in notes.lower():
        require(references, "corequisite without code")
        result["explicit_coreq"] = references[-1:]
        if "prereq:" in notes.lower():
            result["explicit_prereq"] = references[:-1]
    return result


def extract(doc):
    diagrams = []
    found = []
    for n, page in enumerate(doc, 1):
        words = [s.strip() for s in page.get_text().splitlines()]
        if "FALL" in words and "SPRING" in words and set(YEAR) & set(words):
            found.append(n)
    require(found == GRID_PAGES, "term diagram denominator")
    for n in GRID_PAGES:
        page = doc[n - 1]
        columns = {}
        for addr, color, group in visible_cells(page, n, texts(page)):
            columns.setdefault(addr[1], []).append(parse_cell(addr, color, group))
        offset = 0
        for index, (name, track, periods, entry) in enumerate(layout(n), 1):
            terms = []
            for year, season in periods:
                offset += 1
                if not terms or (year, season) != (terms[-1]["year"], terms[-1]["season"]):
                    terms.append({"year": year, "season": season, "items": []})
                terms[-1]["items"].extend({"col": offset, **item} for item in columns[offset])
            diagrams.append({"page": n, "panel": index, "name": name, "track": track, "terms": terms,
                             "entry_cs": entry, "entry_from_first_cell": n == 41 and index == 2})
        require(offset == len(columns), "column coverage")
    return diagrams
