"""Checked facts by page-one column, then row. No course descriptions or individual records."""
from __future__ import annotations

import re

from ...verify import require


# Annenberg: fall then spring in grade order. SCA: semester one then two within each plan year.
# :n or :lo-hi records credits. Annenberg blanks remain explicit. :? marks no printed amount.
# Four units by default only where the cells or the chart's own note explicitly support it.
GRIDS = {
    "pra26": (
        "ASCJ200 lang1 WRIT150 core", "PR209 lang2 seminar core",
        "PR250 lang3 core core", "jp_upper core core core",
        "jp_upper global global free", "PR351A jp_upper free free",
        "PR427 PR429 WRIT340 free", "PR450 jp_upper free free"),
    "pra2": (
        "PR209 PR250 ASCJ200 dornsife", "PR351A jp_upper jp_upper dornsife",
        "PR427 PR429 WRIT340 free", "PR450 jp_upper jp_upper free"),
    "pra": (
        "WRIT150 lang1 core core", "PR209 lang2 core seminar",
        "PR250 lang3 core core", "jp_upper core core free",
        "jp_upper jp_upper global global", "PR351A jp_upper WRIT340 free",
        "PR427 PR429 free free", "PR450 jp_upper free free"),
    "pra15": (
        "lang1 core core WRIT150", "PR250 lang2 core seminar",
        "PR209 lang3 core core", "PR253 PR351A core core",
        "PR351B PR429 global global", "PR463 WRIT340 free free",
        "jp jp free free", "PR428 PR450 free free"),
    "praold": (
        "WRIT150 old34 old126 lang1", "PR250 old5 old34 lang2",
        "PR209 old126 old126 lang3", "PR253 PR351A diversity free",
        "PR351B WRIT340 free free", "PR463 jp free free",
        "PR429 jp free free", "PR450 PR428 free free"),
    "comm": (
        "theory lang1 core seminar", "ASCJ200|ASCJ210 WRIT150 lang2 core",
        "theory lang3 core core", "theory comm_upper core core",
        "methods comm_upper core global", "methods comm_upper WRIT340 global",
        "comm_ascj comm_upper free free", "comm_400 free free free"),
    "comm2": (
        "ASCJ200|ASCJ210 theory theory dornsife", "theory methods comm_upper dornsife",
        "methods comm_upper comm_upper WRIT340", "comm_400 comm_ascj comm_upper free"),
    "comm15": (
        "comm_core lang1 core seminar", "comm_core lang2 core WRIT150",
        "comm_core lang3 core core", "comm_core core core core",
        "comm_methods comm_upper global global", "comm_methods comm_upper WRIT340 free",
        "comm_upper comm_400 free free", "comm_upper comm_ascj free free"),
    "commold": (
        "comm_core lang1 old34 old5", "comm_core lang2 WRIT150 old34",
        "comm_core lang3 free old126", "comm_core comm_upper old126 old126",
        "comm_methods diversity WRIT340 free", "comm_methods comm_400 free free",
        "comm_upper comm_upper free free", "comm_upper comm_ascj free free"),
    "jour26": (
        "JOUR201 lang1 seminar core blank", "ASCJ200|JOUR300 JOUR207 lang2 WRIT150 blank",
        "JOUR206:1 JOUR321:3 lang3 core free", "JOUR206:1 JOUR307:3 JOUR462 core core",
        "JOUR372:2 jp_upper core core global", "reporting:4-6 JOUR322:2 core global free:2",
        "JOUR301:2 jp_upper WRIT340 free free:2", "JOUR414:2 jp_upper free free free:2"),
    "jour2": (
        "JOUR201 JOUR207 jp_upper dornsife blank blank",
        "ASCJ200|JOUR300 JOUR206:1 JOUR307:3 jp_upper dornsife blank",
        "JOUR206:1 JOUR321:3 JOUR322:2 JOUR372:2 reporting_category:4-6 free",
        "JOUR301:2 JOUR414:2 JOUR462 jp_upper:2 WRIT340 free:2"),
    "jour": (
        "lang1 core core WRIT150 free:0-2 blank", "lang2 JOUR201|ASCJ200 seminar core free:0-2 blank",
        "lang3 JOUR201|ASCJ200 JOUR206:1 JOUR207:3 JOUR321:2 free:2",
        "core core JOUR206:1 JOUR307:3 JOUR320:2 free:2",
        "core global JOUR372:2 JOUR462 free:2-4 blank", "JOUR322:2 JOUR402:4-6 global core free:0-2 blank",
        "jp_upper free WRIT340 free blank blank", "JOUR414:2 jp_upper free free free:0-2 blank"),
    "jour16": (
        "JOUR201|ASCJ200 lang1 core WRIT150 optional:?", "JOUR208:2 JOUR201|ASCJ200 lang2 seminar core",
        "JOUR321:2 JOUR207 lang3 core core", "JOUR320:2 JOUR307 core core free",
        "JOUR322:2 jp_upper core global optional:?", "ASCJ440/JOUR372:2 jp_upper global WRIT340 optional:?",
        "JOUR408:2 JOUR414:2 free free free", "JOUR323:2 jp_upper free free optional:?"),
    "jour15": (
        "free:2 lang1 core core WRIT150", "free:2 JOUR201|ASCJ200 lang2 core seminar",
        "JOUR321:2 JOUR201|ASCJ200 JOUR207 lang3 core", "JOUR208:2 JOUR320:2 JOUR307 core core",
        "JOUR322:2 jp_upper core global optional:?", "ASCJ440/JOUR372:2 jp_upper WRIT340 global optional:?",
        "JOUR414:2 JOUR408:2 free free free", "JOUR323:2 jp_upper free free optional:?"),
    "bfa": (
        "CNTV101:2 CTCS190 old14 ARLT100 free:2",
        "WRIT140 old6_diversity old14 CTPR285:2 free:2",
        "CTPR290:6 CTCS200 old14 free:2",
        "CTPR294 CTPR295 CTWR413:2 old14 free:2",
        "CTPR310:6 CTWR414:2 elective_diversity free",
        "practicum1:2 practicum2:2 CTPR450:2 CTCS201 WRIT340 free:2",
        "CTPR480 CTWR411|CTWR416:2 interactive_animation free free:2",
        "critical_examples CTPR458/CTPR466/CTPR495/CTPR496:2 practicum3:2 free free"),
    "ba": (
        "CNTV101:2 CTCS190 CTPR294 CTPR295 CTWR413:2",
        "CTPR310:6 old46 CTCS201 free:2",
        "practicum1:2 practicum2:2 CTPR450:2 writing_340 critical_examples free:2",
        "CTPR480 CTWR411/CTWR414/CTWR416:2 practicum3:2 old46 free"),
}
TOTALS = {
    "jour26": "16 16 16 16 16 16-18 16 16",
    "jour": "16-18 16-18 16 16 16-18 16-18 16 14-16",
    "jour16": "16-18 18 18 18 14-18 14-18 16 14-18",
    "jour15": "18 18 18 16 14-18 14-18 16 14-18",
}
CODES = re.compile(r"^([A-Z]{2,6})(\d{3}[A-Z]?)$")
GROUPS = {
    "theory": [["COMM 200", "COMM 313"], ["COMM 206", "COMM 311"], ["COMM 209", "COMM 309"]],
    "methods": [["COMM 204", "COMM 322"], ["COMM 301", "COMM 305"]],
}
SCA = {"ba", "bfa"}


def units(s):
    if s == "?":
        return None
    values = [int(v) for v in s.split("-")]
    return [values[0], values[-1]]


def cell(key, token, slot):
    label, _, amt = token.partition(":")
    amount = units(amt or ("?" if key == "comm15" or label == "blank" else "4"))
    codes = []
    kind = "blank" if label == "blank" else "category"
    group = label
    alternatives = None
    if label in GROUPS:
        codes = [c for pair in GROUPS[label] for c in pair]
        kind = "shared_choice"
    elif label == "reporting":
        codes = ["JOUR "+s for s in ("402", "403", "405", "409", "448")]
        alternatives = dict(zip(codes, (6, 6, 4, 4, 4), strict=True))
        kind = "one_of"
    elif label == "critical_examples":
        codes = ["CTCS 367", "CTCS 392", "CTCS 393"]
        kind = "examples"
    elif label[0].isupper():
        values = re.split(r"[|/]", label)
        codes = [" ".join(CODES.fullmatch(v).groups()) for v in values]
        kind = "one_of" if "|" in label else "slash" if "/" in label else "course"
        group = None
    return {"slot": slot, "kind": kind, "codes": codes, "units": amount, "units_by_code": alternatives,
            "category": group, "internship": label == "PR450" and key in {"praold", "pra15"}}


def terms(key):
    columns = GRIDS[key]
    for col, raw in enumerate(columns):
        data = [cell(key, v, i+1) for i, v in enumerate(raw.split())]
        index = col//2+1
        year = None if key == "ba" else index+2 if key.endswith("2") else index
        season = None if key in SCA else ("spring" if col % 2 else "fall")
        total = units(TOTALS[key].split()[col] if key in TOTALS else "16")
        nonempty = [i for i in data if i["kind"] != "blank"]
        bounds = ([sum(v["units"][j] for v in nonempty) for j in (0, 1)]
                  if all(v["units"] is not None for v in nonempty) else None)
        if bounds is None:
            relation = "slot_units_incomplete"
        elif total == bounds:
            relation = "equal"
        elif max(total[0], bounds[0]) <= min(total[1], bounds[1]):
            relation = "overlap_only"
        else:
            relation = "disjoint"
        require(len(data) and total[0] <= total[1], "empty column or reversed total")
        yield {"ordinal": col+1, "year": year, "plan_year": index, "season": season,
               "semester": col % 2+1, "page": 1, "items": data, "printed_units": total,
               "slot_unit_bounds": bounds, "unit_comparison": relation}
