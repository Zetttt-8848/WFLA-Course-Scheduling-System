"""Read UCLA engineering plans, transfer illustrations and tentative quarter notices."""
from __future__ import annotations

from io import BytesIO
import re
from zipfile import ZipFile

from ...model import clean
from ...plans.parse import text
from ...requirements.leaf.tables import tags
from ...verify import require
from ..native import document

HOST = "https://www.seasoasa.ucla.edu/"
INDEX = HOST + "major-and-minor-requirements/"
QUARTERS = ("1st Quarter", "2nd Quarter", "3rd Quarter")
YEARS = ("Freshman Year", "Sophomore Year", "Junior Year", "Senior Year")
TERMS = ("Fall", "Winter", "Spring")
DEPARTMENTS = {
    "Chemical Engineering": "CH ENGR",
    "Civil and Environmental Engineering": "C&EE",
    "Electrical and Computer Engineering": "EC ENGR",
    "Mechanical and Aerospace Engineering": "MECH&AE",
    "Materials Science and Engineering": "MAT SCI",
    "Computer Science": "COM SCI",
    "Bioengineering": "BIOENGR",
    "Chemistry and Biochemistry": "CHEM",
    "English Composition": "ENGCOMP",
    "Life Sciences": "LIFESCI",
    "Mathematics": "MATH",
    "Physics": "PHYSICS",
    "Engineering": "ENGR",
}
NUMBER = r"[A-Z]{0,2}\d{1,3}[A-Z]{0,2}"
SUBJECT = re.compile(r"\b(" + "|".join(re.escape(n) for n in DEPARTMENTS) + r") (" +
                     NUMBER + r"(?:/" + NUMBER + r")?)\b")
PROGRAMS = {
    "aero": "0279", "bioeng": "0288", "chem": "0294", "civil": "0300", "compeng": "0302",
    "elec": "0303", "matl": "0336", "mech": "0330", "CS": "0201", "CSE": "0193",
}


def targets(raw):
    pages = {}
    for i, a in enumerate(document(raw).xpath("//a[@href]"), 1):
        url = a.get("href")
        if not url.startswith(HOST):
            continue
        item = {"url": url, "label": text(a), "at": i}
        if "/curric-24-25/" in url and url.endswith(".html"):
            item.update(role="quarter_plan", code=PROGRAMS[url.split("/")[-1].split("-")[1]])
            if "/81-chem-biomol" in url:
                note = text(a.getparent())
                require("104D" in note and "Fall of your fourth year" in note
                        and "Winter and Spring" in note and "Winter of your fourth year" in note,
                        "review current program notice")
                item["notice"] = {"course": "CH ENGR 104D", "year": 4, "referred": "Fall",
                                  "suggested": "Winter", "listed": ["Winter", "Spring"]}
        elif "offering" in url.lower() and "2026-2027" in text(a):
            item.update(role="tentative")
        elif url.endswith(".xlsx") and re.match(
                r"Computer Science( and Engineering)? \((FALL 2025|2022-PRESENT)", text(a)):
            item.update(role="transfer", code=PROGRAMS["CSE" if "and Engineering" in text(a) else "CS"])
        else:
            continue
        require(url not in pages, "ambiguous links")
        pages[url] = item
    return pages


def units(raw):
    match = re.fullmatch(r"(\d+)(?:\s*-\s*(\d+))?", raw)
    if match:
        return [int(match[1]), int(match[2] or match[1])]
    return None


def check_total(plan):
    parts = [units(cell[1]) for block in plan["blocks"] for cell in block["cells"]]
    requested = units(plan["total"])
    if not requested or not parts or any(p is None for p in parts):
        return "unavailable"
    total = [sum(x[j] for x in parts) for j in (0, 1)]
    if total == requested:
        return "equal"
    if requested[1] < total[0] or total[1] < requested[0]:
        return "disjoint"
    return "overlap"


def quarter_plan(raw):
    doc = document(raw)
    rows = doc.xpath("//table//tr")
    year = quarter = total = None
    blocks = []
    for i, tr in enumerate(rows, 1):
        tds = tr.xpath("./td")
        if not tds:
            continue
        col = tds[0]
        if text(col) in YEARS:
            year = text(col)
            quarter = None
            continue
        if text(col) in QUARTERS:
            quarter = text(col)
            blocks.append({"year": year, "quarter": quarter, "heading": i, "cells": []})
            continue
        if text(col) == "TOTAL":
            total = text(tds[1])
            break
        require(year and quarter and len(tds) == 2, "unknown quarter row")
        words = clean(" ".join(col.xpath(".//text()[not(ancestor::sup)]")))
        credit = text(tds[1])
        require(re.fullmatch(r"[\d -]+", credit), "unknown units")
        tokens = [DEPARTMENTS[dept] + " " + code for dept, code in SUBJECT.findall(words)]
        flags = tags(words)
        if any("/" in c for c in tokens):
            flags.append("slash")
        refs = [int(n) for n in re.findall(r"\d+", " ".join(text(x) for x in col.xpath(".//sup")))]
        blocks[-1]["cells"].append([i, credit, tokens, flags, refs])
    plan = {"blocks": blocks, "total": total}
    plan["check"] = check_total(plan)
    return plan


def term_status(values):
    """Use only literal publication markers. Keep uncertain and stale values separate."""
    if "Not Offered 2026-2027" in values:
        return ["not_offered"] * 3
    out = []
    for index, (expected, word) in enumerate(zip(TERMS, values)):
        if word in {"–", "—", "-", ""}:
            out.append("dash" if word else "blank")
        elif word == expected or word == expected + (" 2026" if index == 0 else " 2027"):
            out.append("listed")
        elif word.endswith("?"):
            out.append("uncertain")
        elif re.search(r"\b(?:2025|25)\b", word):
            out.append("year_review")
        elif word.startswith(expected) and re.search(r"only|seats in|\(MAE\)", word, re.I):
            out.append("cross_listing")
        elif word.startswith(expected):
            out.append("qualified")
        else:
            out.append("review")
    return out


def tentative(raw, url):
    d = document(raw)
    label = text(d)
    require(re.search(r"2026.(?:2027|Spring 2027)", label), "unverified offering year")
    cs = "/cs-tentative-" in url
    rows = d.xpath('//div[contains(concat(" ",normalize-space(@class)," ")," et_pb_row ")]' if cs else "//tr")
    result = []
    notices = []
    for i, tr in enumerate(rows, 1):
        cells = [text(x) for x in tr.xpath("./div" if cs else "./td")]
        if not cells or not any(cells) or cells[0] == "DEPT":
            continue
        if cs and len(cells) != 4:
            continue
        if cs or "/ee-course" in url:
            dept = "COM SCI" if cs else "EC ENGR"
            course, quarters = cells[0], cells[1:]
        elif "/mae-course" in url:
            match = re.match(r"^(MECH&AE|EC ENGR|MAT SCI) (.+)", cells[1])
            require(match, "unknown MAE offering row")
            dept, course = match.groups()
            quarters = cells[3:6]
        else:
            dept, course, *quarters = cells
            if not dept and not course and all(v in {"", "–", "—"} for v in quarters):
                continue
        require(dept in DEPARTMENTS.values() and len(quarters) == 3, "unknown timetable shape")
        token = re.match(r"^([A-Z]{0,2})\s*(\d{1,3}[A-Z]{0,2})\b", course)
        require(token, "unexpected course token")
        code = dept + " " + "".join(token.groups())
        states = term_status(quarters)
        deleted = re.search(r"DELETED COURSE EFFECTIVE (\d{4}-\d{4}), see (\d+[A-Z]/[A-Z]) for AE capstone", course)
        if deleted:
            require(set(states) == {"dash"}, "deleted course also listed")
            notices.append({"row": i, "code": code, "status": "deleted", "effective": deleted[1],
                            "see": deleted[2], "subject": "AE capstone"})
            states = ["deleted"] * 3
        elif "NOT OFFERED 2026-2027" in course:
            require(set(states) <= {"dash", "blank"}, "non-offering conflicts with listed terms")
            states = ["not_offered"] * 3
        result.append([i, code, states])
    require(result, "empty tentative list")
    return {"rows": result, "notices": notices}


def transfers(raw):
    from openpyxl import load_workbook
    with ZipFile(BytesIO(raw)) as z:
        require(sum(i.file_size for i in z.infolist()) <= 5_000_000, "large workbook")
    book = load_workbook(BytesIO(raw), read_only=True, data_only=True, keep_links=False)
    try:
        require(book.sheetnames == ["Sheet1", "Sheet2", "Sheet3"], "unexpected workbook")
        sheet = book["Sheet1"]
        require(sheet.max_row < 80 and sheet.max_column == 8, "unexpected transfer table")
        rows = {i: cells for i, cells in enumerate(sheet.values, 1)}
    finally:
        book.close()
    out = []
    for variant, with_summer, first, count, c0, c1 in (
            (1, False, 9, 3, 0, 3), (1, True, 9, 2, 4, 8), (2, False, 32, 3, 0, 3)):
        at = 5 if variant == 1 else 29
        require("TRANSFER PLAN #" + str(variant) in rows[at][0], "unknown transfer track")
        baseline = rows[at+1][0]
        require("all Physics, Math (except 61), CS 31" in baseline and "English Composition" in baseline
                and ("CS 32" in baseline) == (variant == 1)
                and ("3 GE" in baseline) == (variant == 2), "new assumptions")
        blocks = []
        for j in range(count):
            line = first + 7 * j
            year = rows[line][c0]
            require(year == ("FIRST YEAR", "SECOND YEAR", "THIRD YEAR")[j], "transfer year label")
            for column in range(c0, c1):
                term = rows[line+1][column]
                require(term in {"FALL", "WINTER", "SPRING", "SUMMER"}, "transfer term")
                cells = []
                for row in range(line + 2, line + 7):
                    if variant == 1 and row >= 29:
                        break
                    if row not in rows or not (v := rows[row][column]) or str(v).startswith("*"):
                        continue
                    word = clean(v)
                    code = word if re.fullmatch(r"(?:COM SCI|EC ENGR|EL ENGR|MATH|STATS) " + NUMBER, word) else None
                    attr = next((key for key in ("ELECTIVE", "BREADTH", "ETHICS", "GE COURSE") if key in word), None)
                    require(code or attr, "unknown transfer cell")
                    cells.append([row, code, attr])
                blocks.append({"year": year, "term": term, "column": column + 1, "cells": cells})
        out.append({"variant": variant, "with_summer": with_summer, "assumptions_row": at + 1,
                    "completed_cs": ["COM SCI 31", "COM SCI 32"] if variant == 1 else ["COM SCI 31"],
                    "completed_ge": "all" if variant == 1 else 3, "math_61_exception": True, "periods": blocks})
    return {"tracks": out}
