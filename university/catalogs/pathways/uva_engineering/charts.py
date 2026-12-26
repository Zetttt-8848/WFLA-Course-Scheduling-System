"""Compact column maps. Row numbers refer to the indexed views listed in sources.json."""
from __future__ import annotations

import re

from ...verify import require
from .source import course, slot, term, verify_labels

# The two aerospace/mechanical sheets use nearly identical coordinates through semester six.
COMMON = (
    "4:APMA1090/3 5:CHEM1410/3 6:CHEM1411/1 7:ENGR1010/4 8:hss/3",
    "4:APMA1110/4 5:CS111X/3 6:PHYS1425/3 7:PHYS1429/1 8:math_science/3 9:ENGR1020/3",
    "13:APMA2120/4 14:{intro}/2 15:MAE2040/1 16:MAE2300/3 17:physics_ii/4 31:STS2600/3",
    "13:APMA2130/4 14:MAE2100/3 15:MAE2310/3 16:MAE2320/3 23:MAE2330/2 30:free/3",
)
AE = (
    "35:APMA3140/3 36:MAE3215/3 37:MAE3230/2 38:MAE3310/3 39:MAE3610/3 40:MAE3420/3",
    "35:MAE3010/3 36:MAE3220/3 37:MAE3730/3 38:MAE3820/3 39:MAE3720/3 40:APMA3110/3",
    "44:MAE4790/3 45:STS4500/3 46:MAE4120/3 47:free/3 48:hss/3",
    "44:MAE4800/3 45:STS4600/3 46:math_science_technical/3 47:hss/3 48:free/3",
)
ME = (
    "36:APMA3140/3 37:MAE3210/3 38:MAE3230/2 39:MAE3310/3 40:MAE3710/3 41:free/3",
    "36:MAE3140/3 37:MAE3420/3 38:MAE3620/3 39:MAE3840/2 40:MAE4710/4 41:APMA3110/3",
    "45:MAE4610/3 49:STS4500/3 50:math_science_technical/3 51:math_science_technical/3 52:hss/3",
    "48:MAE4620/3 49:STS4600/3 50:math_science_technical/3 51:hss/3 52:free/3",
)
SYS = (
    "7:APMA1090/3 8:CHEM1410/3 9:CHEM1411/1 10:ENGR1010/4 11:hss/3",
    "7:APMA1110/4 8:PHYS1425/3 9:PHYS1429/1 10:CS111X/3 11:ENGR1020/3 12:science/3",
    "15:APMA2120/4 16:SYS2201/4 17:SYS2001/3 18:physics_ii/4 20:SYS3055/1 21:STS2600/3",
    "15:APMA2130/4 16:APMA3100/3 17:SYS2202/4 18:free/3 19:hss/3",
    "24:APMA3080/3 25:APMA3120/3 26:SYS3021/3 27:SYS3023/3 28:hss/3",
    "24:SYS3034/3 25:SYS3060/3 26:SYS4021/3 27:systems/3 28:free/3",
    "31:STS4500/3 32:SYS3062/4 33:SYS4053/4 34:systems/3 35:free/3",
    "31:STS4600/3 32:SYS4054/3 33:engineering/3 34:systems/3 35:free/3",
)
PHYSICS_II = [["PHYS 2415", "PHYS 2419"], ["ECE 2200"]]


def _read_item(spec, key, offset=0):
    line, value = spec.split(":")
    n = int(line)+offset
    label, _, u = value.partition("/")
    credits = int(u) if u else None
    if label == "physics_ii":
        if key == "eechart":
            return slot([42, 45], choices=PHYSICS_II)
        loc = [18, 19, 41] if key == "sys" else [n, n+1, n+4, n+5, n+7, n+11]
        return {**slot(loc, choices=PHYSICS_II, units=credits), "component_units": [[3, 1], [4]]}
    if label in {"MAE4610", "MAE4620"}:
        other = "MAE 4690" if label == "MAE4610" else "MAE 4700"
        return {**slot([n, 48, 65] if n == 45 else [n, 65], units=credits, choices=[[course(label)], [other]]),
                "linked_choice": "me_capstone", "note_marker_discrepancy": True}
    if label == "SYS2201":
        return {**slot([n, 40], units=credits, choices=[["SYS 2201"], ["CS 2100"]]),
                "alternative_units_unstated": True}
    if label == "CS111X":
        return slot(n, labels=["CS 111X"], units=credits)
    if label[0].islower():
        return slot(n, category=label, units=credits)
    return slot(n, course(label), units=credits)


def numeric(pages):
    for src, first, rest in (("ae2029", COMMON, AE), ("me2029", COMMON, ME), ("sys", (), SYS)):
        page = pages[src]
        if src == "sys":
            totals = [int(n) for n in (page[13].split()+[page[22], page[20].split()[-1]]+
                                       page[29].split()+page[36].split())]
            require(sum(totals) == int(page[37].split()[0]) == 129, "systems credit total")
            key, route = "sys", "calc_1"
        else:
            totals = [int(n) for t in page.values() if t.startswith("Total ") for n in t.split()[1:]]
            key, route = src[:2], "class_2029"
        require(len(totals) == 8, "numeric schedule length")
        terms = []
        for i, text in enumerate(first+rest, 1):
            spec = text.format(intro="MAE2020" if key == "me" else "MAE2030")
            cells = [_read_item(tok, src, int(i <= 4 and key == "me")) for tok in spec.split()]
            require(sum(c["units"][0] for c in cells) == totals[i-1], "review semester total")
            terms.append(term(i, cells, units=totals[i-1]))
        plan = {"key": key, "source": src, "route": route, "page": 1,
                "basis": "ordinal_only", "unit_scope": "slot_and_term", "terms": terms}
        verify_labels(page, plan)
        yield plan


EE = (
    "0:APMA1110 11:CHEM1610 8:CHEM1611 5:ENGR1624 3:STS1500",
    "15:APMA2120 23:PHYS1425 20:PHYS1429 27:CS111X 29:hss 17:math_science",
    "35:APMA2130 42:physics_ii 40:ECE2330 31:ECE2300 33:hss",
    "37:CS2130 49:ECE2700 52:ECE2600 54:ECE2410 46:free",
    "73:APMA3100 58:ECE3430 68:ece_elective 67:ece_elective 62:free",
    "65:apma_2000_plus 77:ece_elective 75:ece_lab 71:technical 78:free 69:sts_2000_or_3000",
    "86:ECE4991 90:ece_elective 89:ece_elective 83:free 81:STS4500",
    "103:ece_elective 101:technical 99:hss 96:free 91:STS4600",
)


def ee(page):
    labels = re.findall(r"Year (\d) - (Fall|Spring) \(([\d.]+)\)", page[104])
    require(len(labels) == 8, "EE term labels")
    terms = []
    for i, (spec, (yr, season, total)) in enumerate(zip(EE, labels, strict=True), 1):
        terms.append(term(i, [_read_item(a, "eechart") for a in spec.split()], year=int(yr),
                          season=season.lower(), units=float(total)))
    plan = {"key": "ee", "source": "eechart", "route": "flowchart", "page": 1,
            "basis": "year_season", "unit_scope": "printed_term_only", "terms": terms}
    verify_labels(page, plan)
    return plan


def bme(page):
    """The second and third year split cores span both columns. Do not invent seasons."""
    require("distributed equally" in page[14] and "Year 3" in page[86], "BME notes")
    raw = [
        (1, "left", "3:ENGR1010/4 1:APMA1090/3 45:hss/3"),
        (1, "right", "20:ENGR1020/3 84:APMA1110/4 24:math_science/3 18:PHYS1425/4"),
        (2, "left", "78:APMA2120/4 26:STS2600/3 32:phys/4"),
        (2, "right", "28:APMA2130/4 30:probability/3"),
        (2, "both", "6:BME2000/3 7:BME2101/3 8:BME2104/3 9:BME2220/3 10:BME2315/3"),
        (3, "left", "39:BME3080/4 43:engineering/3 49:technical/3"),
        (3, "right", "41:BME3090/4 47:engineering/3 52:bme_elective/3 76:hss/3 50:free/3"),
        (3, "both", "35:BME2102/3 36:BME3240/3 37:BME3310/3"),
        (4, "left", "54:BME4063/3 66:STS4500/3 62:bme_elective/3 60:hss/3 56:free/3"),
        (4, "right", "58:BME4064/3 68:STS4600/3 64:bme_elective/3 70:free/3"),
    ]
    terms = []
    for year, position, spec in raw:
        cells = [_read_item(tok, "bme") for tok in spec.split()]
        if (year, position) == (1, "left"):
            cells.insert(2, {**slot(16, units=3, labels=["CS 1010/11/12"]), "needs_code_review": True})
            cells.insert(3, slot(22, "CHEM 1410", "CHEM 1411", units=4))
        if (year, position) == (2, "left"):
            cells[-1] = slot(32, choices=[["PHYS 2415"], ["ECE 2200"]], units=4)
        if (year, position) == (2, "right"):
            cells[-1] = {**slot([30, 86], choices=[["APMA 3100"], ["APMA 3110"]], units=3),
                         "if_necessary": {"year": 3, "season": "fall"}}
        terms.append(term(None, cells, year=year, physical=position))
    plan = {"key": "bme", "source": "bme", "route": "split_core", "page": 1,
            "basis": "year_and_column", "unit_scope": "slot_only", "terms": terms}
    verify_labels(page, plan)
    return plan
