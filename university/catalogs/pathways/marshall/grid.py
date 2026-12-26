"""Preserve written credit ranges and grid coordinates. Do not assign missing units or collapse slash-linked rows."""
from __future__ import annotations

from io import BytesIO
import re
from zipfile import ZipFile

from ...model import digest
from ...verify import require

YEARS = ("Freshman", "Sophomore", "Junior", "Senior")
OLD_BAIR = (
    ("WRIT 150", "GE", "GE", "MATH 118g"),
    ("GESM", "BUAD 310", "ECON 351x", "BUAD 304", "GLP/LINC"),
    ("GE", "BUAD 280", "ECON 352x", "IR 210g", "free"),
    ("BUAD 307", "BUAD 281", "BUAD 302", "ir_economy", "free"),
    ("GE", "BUAD 311", "BUAD 306", "ir_regional"),
    ("WRIT 340", "BUAD 497", "business_elective", "ir_regional"),
    ("GE", "BUAD 425", "business_elective", "ir_elective", "free"),
    ("GE", "GE", "business_elective", "ir_elective"),
)
WBB = (
    (("MATH 118", 4), ("WRIT 150", 4), ("life_sciences", 4), ("BUAD 280", 3), ("BUAD 101", 2)),
    (("ECON 351x", 4), ("WRIT 340", 4), ("physical_science_lab", 4), ("GESM 120", 4), ("social_impact", 2)),
    (("ECON 2123", 3), ("WBBA 2030", 3), ("arts", 3), ("MGMT 2110W", 3), ("humanistic_inquiry", 3)),
    (("WBBA 2080", 3), ("ISOM 2010", 3), ("ISOM 2500", 3), ("communications", 3),
     ("FINA 1303", None), ("technology", 3)),
    (("30015", 3), ("30047", 3), ("30364", 3), ("30372", 3), ("financial_math", 3)),
    (("30366", 3), ("30048", 3), ("30056", 3), ("30152", 3), ("language", 3), ("30361", 1)),
    (("ISOM 2700/30214/BUAD 311", None), ("strategy", None), ("social_ethics", None), ("free", None)),
    (("final_report", None), ("business_law", None), ("free", None)),
)
WBB_SHA = "6148495d86e6620e94a8251d7be0094d5d844ed2066349ca2dd27ab86e058d25"
BAIR_SHA = "886953724b068c01b61bde7d4a6d8e1b6de507d13a403044816d593cd3c31047"
WBB_TOTALS = (17, 18, 15, 18, 15, 16, 18, 18)
CODE = re.compile(r"\b([A-Z]{2,6}) (\d{3}[a-zA-Z]?)\b")
UNITS = re.compile(r"\(([1-9])(?:-([1-9]))?\)")


def item(slot, codes, units, *, kind=None, tags=(), flags=()):
    if isinstance(units, int):
        units = [units, units]
    return {"slot": slot, "codes": codes, "units": units, "kind": kind or ("course" if codes else "category"),
            "tags": list(tags), "flags": list(flags)}


def term(column, year, items, *, season=None, campus="USC", total=None):
    return {"column": column, "year": year, "season": season or ("fall" if column % 2 else "spring"),
            "campus": campus, "printed_units": total, "items": items}


def world(raw):
    """Hand-checked on slide 1. Restrict reuse to the exact embedded raster, not the deck's file name."""
    with ZipFile(BytesIO(raw)) as archive:
        require(sum(q.file_size for q in archive.infolist()) < 8_000_000, "large slide source")
        require(digest(archive.read("ppt/media/image13.jpg")) == WBB_SHA and
                b"../media/image13.jpg" in archive.read("ppt/slides/_rels/slide1.xml.rels"), "review WBB slide")
    for n, col in enumerate(WBB, 1):
        year = (n+1)//2
        rows = []
        for i, (name, units) in enumerate(col, 1):
            is_code = bool(re.search(r"\d", name))
            labels = name.split("/") if is_code else []
            rows.append(item(i, labels, units, kind="slash_unresolved" if "/" in name else None,
                             tags=[] if is_code else [name]))
        yield term(n, year, rows, season="term_one" if n % 2 else "final_term" if n == 8 else "term_two",
                   campus=("USC", "HKUST", "Bocconi", None)[year-1], total=WBB_TOTALS[n-1])


def old_bair(page):
    """The older PDF uses borderless rectangular fills instead of through-lines. Transcribed by position."""
    text = " ".join(page.get_text().split())
    require("BAIR four-year sample course sequence" in text and "128 units" in text, "archive changed")
    for n, col in enumerate(OLD_BAIR, 1):
        rows = []
        for i, name in enumerate(col, 1):
            labels = [name] if CODE.fullmatch(name) else []
            require(not labels or name in text, "BAIR course mismatch")
            units = (3 if name in ("BUAD 280", "BUAD 281") else 2 if name in ("BUAD 425", "GLP/LINC") else
                     [1, 4] if name == "free" and n == 7 else [1, 3] if name == "free" else 4)
            rows.append(item(i, labels, units, tags=[] if labels else [name.lower()]))
        yield term(n, (n+1)//2, rows)


def _lines(page):
    for block in page.get_text("dict")["blocks"]:
        if block["type"] != 0:
            continue
        for line in block["lines"]:
            x0, y0, x1, y1 = line["bbox"]
            value = " ".join("".join(s["text"] for s in line["spans"]).split())
            if value:
                yield (y0+y1)/2, (x0+x1)/2, value


def _cells(page):
    drawings = [d["rect"] for d in page.get_drawings()]
    edges = sorted({round((d.x0+d.x1)/2, 1) for d in drawings if d.width < 4 and d.height > 100})
    horizontal = [d for d in drawings if d.height < 4 and d.width > 32]
    require(len(edges) in (5, 7, 9), "unexpected semester count")
    lines = sorted(_lines(page))
    for left, right in zip(edges, edges[1:]):
        center = (left+right)/2
        grid = sorted({round((d.y0+d.y1)/2, 1) for d in horizontal if d.x0 < center < d.x1})
        yield [" ".join(s for y, x, s in lines if left < x < right and a < y < b)
               for a, b in zip(grid, grid[1:])]


def cell(value, slot, tag):
    if not value:
        return item(slot, [], None, kind="empty")
    if value.startswith(("•", "BS in ", "GE requirements.", "requirements.", "*must ", "* Cohorted",
                         "Financial aid", "take a minimum")):
        return item(slot, [], None, kind="note_area")
    units = UNITS.findall(value)
    require(len(units) <= 1, "ambiguous credit amount")
    amount = [int(units[0][0]), int(units[0][1] or units[0][0])] if units else None
    require(amount or "BUAD 489 Business Practicum" in value or "Recommended" in value, "unknown credit field")
    labels = [f"{s} {n}" for s, n in CODE.findall(value)]
    if m := re.match(r"^BUAD (\d+) or (\d+)\b", value):
        require(labels == ["BUAD " + m[1]], "ambiguous shared prefix")
        labels.append("BUAD " + m[2])
    kind = ("recommendation" if "Recommended" in value else "one" if len(labels) > 1 and " or " in value
            else "slash_unresolved" if len(labels) > 1 and "/" in value else "course" if labels else "category")
    require(len(labels) <= 1 or kind in ("one", "slash_unresolved", "recommendation"), "unknown link")
    tags = []
    if re.search(r"\bGE\b", value):
        tags.append("ge")
    for word, key in (("GESM", "ge_seminar"), ("Minor", "minor"), ("Elective", "elective"),
                      ("Free", "free"), ("Emphasis", "emphasis"), ("Upper Division", "upper"),
                      ("Marshall", "business"), ("Ethics Elective", "ethics"), ("GLP/LINC", "glp_linc")):
        if word.lower() in value.lower():
            tags.append(key)
    tags.extend("ge_" + k.lower() for k in re.findall(r"\bGE (?:Core |Global )?([A-H](?:-[A-H]|[12])?)\b", value))
    if "Not GE" in value:
        tags.append("exclude_ge_f")
    flags = []
    if "Optional" in value:
        flags.append("optional")
    if "*" in value:
        flags.append("cohort_section" if tag == "BUAI" and "**" in value else
                     "fixed_semester" if tag == "BUAI" else "cohort_course" if tag == "REFD" else "unresolved_star")
    return item(slot, labels, amount, kind=kind, tags=tags, flags=flags)


def table(page, tag):
    cols = list(_cells(page))
    require(all(len(c) in (6, 7, 8) for c in cols), "review vertical structure")
    for j in range(0, len(cols), 2):
        h = " ".join(col[0] for col in cols[j:j+2])
        year = 5 - len(cols)//2 + j//2
        require(YEARS[year-1] in h and [col[1] for col in cols[j:j+2]] == ["Fall", "Spring"],
                "year or season changed")
        for pos, col in enumerate(cols[j:j+2], j+1):
            yield term(pos, year, [cell(v, i, tag) for i, v in enumerate(col[2:], 1)])


def extract(row, data):
    tag, ref = row["tag"], row["ref"]
    base = {"ref": ref, "tag": tag, "page": 1, "scope": row["cohort"], "year_totals": None, "variant": None}
    if ref == 17:
        yield {**base, "terms": list(world(data)), "basis": "reviewed_slide", "variant": "from_fall_2024_intake"}
        return
    import pymupdf
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        require(len(doc) == (2 if ref == 14 else 1), "new page count")
        for i, page in enumerate(doc, 1):
            if ref == 18:
                require(digest(data) == BAIR_SHA, "review archived BAIR sample")
                yield {**base, "terms": list(old_bair(page)), "basis": "reviewed_archive"}
                continue
            text = " ".join(page.get_text().split())
            route = "transfer" if "Transfer Sample" in text else None
            if i == 2:
                require("waive Math 125" in text, "unexpected BUAI route")
                route = "math_125_waived"
            totals = [int(v) for v in re.findall(r"\((3\d) units\)", text)] if ref == 16 else None
            if ref == 16:
                ordered = [int(m[1]) for _, _, s in sorted(_lines(page), key=lambda t: t[1])
                           if (m := re.fullmatch(r"\((3\d) units\)", s))]
                require(len(totals) == 4 and ordered == [33, 31, 32, 32], "ACFN year totals")
                totals = ordered
            yield {**base, "page": i, "variant": route, "terms": list(table(page, tag)),
                   "basis": "pdf_vector_grid", "year_totals": totals}
