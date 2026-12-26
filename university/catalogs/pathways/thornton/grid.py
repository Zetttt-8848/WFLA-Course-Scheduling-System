"""Decode paired Fall/Spring columns and the typography used for biennial offerings."""
from __future__ import annotations

import re
from ...verify import require

YEARS = ("Freshman", "Sophomore", "Junior", "Senior")
NAMED = {"course", "one_of"}
BOLD_NOTE = "biennial_prescribed_term"


def _semester_lines(spans):
    headers = [s for s in spans if re.match(r"^(Freshman|Sophomore|Junior|Senior) Year", s[2])]
    headers.sort(key=lambda v: (v[1], v[0]))
    require(len(headers) == 8, "review headers")
    for j, (x, y, title, font) in enumerate(headers):
        season = ("Fall", "Spring")[j % 2]
        require(title.startswith(YEARS[j//2]+" Year") and title.endswith(season), "review semester label")
        end_y = headers[j+2][1]-4 if j < 6 else y+145
        end_x = 610 if j % 2 else headers[j+1][0]-4
        cells = [(i-x, k, t, f) for i, k, t, f in spans if y+3 < k <= end_y and x-3 <= i < end_x]
        lines = []
        for cell in sorted(cells, key=lambda c: (c[1], c[0])):
            if lines and cell[1]-lines[-1][0][1] <= 3:
                lines[-1].append(cell)
            else:
                lines.append([cell])
        yield j//2+1, season.lower(), y, [sorted(s) for s in lines]


def _number(line):
    u = [int(t) for x, y, t, f in line if x >= 230 and t.isdigit()]
    require(len(u) <= 1, "review unit alignment")
    return u[0] if u else None


def _normalize(lines):
    """Separate numerical rows, uncredited milestones, and wrapped text."""
    total_index = max(i for i, l in enumerate(lines) if _number(l) is not None)
    total = _number(lines[total_index])
    require(10 <= total <= 20, "semester footer")
    rows, pending = [], []
    for line in lines[:total_index]:
        marks = [t for _, _, t, _ in line]
        if _number(line) is not None:
            rows.append(pending + line)
            pending = []
        elif marks[0] in {"Composition", "Music History"}:
            require(not pending, "double wrap")
            pending = line
        elif marks[0] in {"SENIOR RECITAL", "JUNIOR RECITAL", "Choral Lab/Choral Forum"}:
            rows.append(line)
        elif marks[0] in {"Literature", "Pop, Baroque/Lute", "History & Literature", "Guitarists II",
                          "443", "or MPPM 250"}:
            rows[-1].extend(line)
        else:
            # Four split descriptions in BS MUIN and one split 301 title in BM double bass.
            require(line[0][0] >= 70 and len(line) == 1, "unknown uncredited position")
            pending.append(line[0])
    require(not pending, "dangling continuation")
    require(sum(_number(l) or 0 for l in rows) == total, "printed unit checksum")
    return total, rows


def _unpack(line, order, has_bold_rule, movable_note):
    flags = []
    units = _number(line)
    texts = [t for x, y, t, f in line if x < 230]
    prefix = [t for x, y, t, f in line if x < 69 and "Wingdings" not in f and t != "♦"]
    if any(f.startswith("Wingdings") for x, y, t, f in line):
        flags.append("term_movable_with_advising" if movable_note else "symbol_review")
    if any("Bold" in f for x, y, t, f in line if x < 69):
        require(has_bold_rule, "unexplained bold course")
        flags.append(BOLD_NOTE)
    if stars := re.search(r"\*+", " ".join(texts)):
        flags.append("footnote_"+str(len(stars[0])))
    raw = " ".join(prefix).replace("*", "").strip()
    all_text = " ".join(texts)
    codes = []
    category = None
    if not prefix:
        if "Musicianship" in all_text:
            category, kind, codes = "musicianship", "paired_choice", ["MTEC 176"]
            flags.remove("symbol_review")
            flags.append("reverse_choices_in_year_one")
        else:
            require(all_text == "Choral Lab/Choral Forum", "unidentified row")
            category, kind = "choral_lab_or_forum_review", "milestone"
    elif raw in ("Recital", "SENIOR RECITAL", "JUNIOR RECITAL"):
        kind, category = "milestone", "junior_recital" if "JUNIOR" in all_text else "senior_recital"
    elif not raw.startswith("MXXX ") and re.fullmatch(r"(?:M[A-Z]{3}|WRIT|ACCT) \d{3}[a-z]*", raw):
        kind, codes = "course", [raw]
        if raw.endswith("mgw"):
            flags.append("literal_w_suffix_review")
        if "Individual Instruction" in all_text:
            flags.append("individual_instruction")
    elif raw.startswith("MUEN ") and "/" in raw:
        kind = "slash_review"
        codes = ["MUEN "+token for token in raw[5:].split("/")]
    elif raw == "MUCD 340/ 443":
        require(" or " in all_text, "conductor option")
        kind, codes = "one_of", ["MUCD 340", "MUCD 443"]
    elif raw == "ECON 203/205":
        kind, codes = "slash_review", ["ECON 203", "ECON 205"]
        flags.append("GE_F_note_with_g_suffix")
    elif raw == "Composition":
        require("SCOR 403/405" in all_text, "review production menu")
        kind, codes = "menu_with_approval", ["MPPM 325ab", "MUJZ 400", "MUCD 348", "MUSC 455", "SCOR 403", "SCOR 405"]
    elif raw == "Music History":
        kind = "one_of"
        if "350g" in all_text:
            codes = re.findall(r"M[A-Z]{3} 350g", all_text)
            require(len(codes) == 3, "review history group")
        else:
            require("MUHL 351, MUSC 102" in all_text and "or 465" in all_text, "review history group")
            codes = ["MUHL 351"]+["MUSC "+k for k in re.findall(r"\d{3}", all_text)[1:]]
    elif raw == "Mxxx" and "MPKS" in all_text:
        kind, codes = "one_of", re.findall(r"M[A-Z]{3} \d{3}[a-z]?", all_text)
        require(len(codes) >= 3 and " or " in all_text, "review proficiency")
    elif raw in {"MPKS", "MTEC"} and "Choice of" in all_text:
        kind = "conditional_choice" if "test out" in all_text else "one_of"
        codes = [raw+" "+i for i in re.findall(r"\d{3}[a-z]?", all_text)]
        require(len(codes) == 3, "review choice")
        if kind == "conditional_choice":
            flags.append("last_code_if_test_out")
    else:
        require(re.fullmatch(r"(?:(?:MUEN|MTEC|MPGU|MUIN|MUSC|GESM|MXXX|Mxxx|BAEP)(?: [0-9Xx]{3})?"
                             r"|Electives?|DANC|GE|MUHL/MUSC|MTEC/MUIN)", raw), f"unknown prefix {raw!r}")
        category, kind = raw, "category"
        if "Musicianship" in all_text:
            category = "musicianship"
        if "Contemporary Division" in all_text:
            category = "contemporary_division"
    require(units is not None or kind == "milestone", "unassigned units")
    if BOLD_NOTE in flags:
        require(kind == "course", "unresolved bold offering")
    return {"slot": order, "y": min(c[1] for c in line), "kind": kind, "codes": codes, "category": category,
            "units": None if units is None else [units, units], "flags": flags}


def plan(name, spans):
    totals = [int(m[1]) for x, y, t, f in spans if (m := re.search(r"Units Required for the Degree: (\d+)", t))]
    require(len(totals) == 1, "degree credits")
    notes = " ".join(t for x, y, t, f in spans if y > 550)
    bold = "bold" in notes and ("every other year" in notes or "every two years" in notes)
    movable = "may be taken in a different semester" in notes
    terms = []
    for year, season, y, lines in _semester_lines(spans):
        total, rows = _normalize(lines)
        items = [_unpack(line, n, bold, movable) for n, line in enumerate(rows, 1)]
        terms.append({"year": year, "season": season, "header_y": y, "total": total, "items": items})
    used = sum(BOLD_NOTE in item["flags"] for t in terms for item in t["items"])
    require(bool(used) == bold, "review bold labels")
    return {"file": name, "degree_units": totals[0], "printed_sum": sum(t["total"] for t in terms),
            "bold_legend": bold, "movable_legend": movable, "terms": terms}
