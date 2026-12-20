"""Six historical AXLE tables. Preserve grouped course/lab hours and rows without a semester."""
from __future__ import annotations

import re

from ...plans.parse import text
from ...verify import require

ENTRY = ("no_ap_general_chemistry_or_calculus", "ap_general_chemistry", "ap_general_chemistry_and_calculus")
NUMBER = re.compile(r"\b(?:(CHEM|MATH|Math|BSCI|Phys|PHYS|BCB|CS|NSC)\s+)?(\d{4} ?L?)\b")


def labels(value):
    subject, output, implied = None, [], []
    for match in NUMBER.finditer(value):
        if match[1]:
            subject = match[1].upper()
        else:
            implied.append(len(output))
        require(subject, "no subject for continuation")
        output.append(subject + " " + match[2].replace(" ", ""))
    return output, implied


def slot(value, line):
    refs, implied = labels(value)
    units = re.findall(r"\(([1-6])\)", value)
    require(len(units) <= 1, "multiple hours")
    lower = value.lower()
    row = {"line": line, "labels": refs, "hours": int(units[0]) if units else None}
    if implied:
        row["implied_prefix"] = implied
    if lower.startswith("axle"):
        row["kind"] = ("axle_fyws" if "fyws" in lower else "axle_language_if_needed" if "language" in lower
                       else "axle_writing" if "writing" in lower else "axle")
    elif lower.startswith("choose two bcb"):
        row.update(kind="track_elective", choose=2, named_without_code=3)
    elif lower.startswith("bcb general"):
        row.update(kind="general_elective")
    elif lower.startswith("bcb track elective"):
        row.update(kind="track_elective", choose=1, other_possible="other elective" in lower)
    elif len(refs) == 1:
        row.update(kind="single")
        if "lab" in lower and not refs[0].endswith("L"):
            row["lab_in_title_only"] = True
    elif len(refs) == 2 and refs[1].endswith("L"):
        row.update(kind="lecture_and_lab")
    elif len(refs) == 3 and refs == ["BSCI 1511", "BSCI 1511L", "BSCI 1512L"]:
        row.update(kind="lecture_and_one_lab")
    else:
        require(refs == ["BSCI 4274", "BSCI 4275", "BSCI 4285"], "unsupported schedule row")
        row.update(kind="one_of", choose=1)
    return row


def cell(td):
    fragments = [s.strip() for s in td.itertext() if s.strip()]
    merged = []
    for j, s in enumerate(fragments, 1):
        if s.startswith(("Analytical OR other elective", "Advanced Chemical Biology,")):
            merged[-1][1] += " " + s
        else:
            merged.append([j, s])
    return [slot(s, j) for j, s in merged]


def paths(root, track, url, pid):
    require("Not all credit hours are shown" in text(root) and "AXLE" in text(root), "sample context")
    headings = [text(h) for h in root.xpath(".//h3") if text(h)]
    require(len(headings) == 3 and "no advanced placement" in headings[0]
            and headings[1].endswith("general chemistry") and headings[2].endswith("and calculus"),
            "entry placement")
    tables = root.xpath(".//table")
    require(len(tables) == 3, "missing entry route")
    for table_index, tab in enumerate(tables):
        terms, unplaced = [], []
        for idx, tr in enumerate(tab.xpath(".//tr"), 1):
            a, b, c = tr.xpath("./td|./th")
            if idx == 1:
                require([text(a), text(b), text(c)] == ["", "Fall", "Spring"], "semester headings")
            elif text(a):
                require(re.fullmatch("Year [1-4]", text(a)), "missing year")
                for season, td in zip(("fall", "spring"), (b, c)):
                    terms.append({"year": int(text(a)[-1]), "season": season, "row": idx, "items": cell(td)})
            else:
                require(not text(c), "unassigned annotation")
                value = text(b)
                refs, _ = labels(value)
                if "junior year" in value:
                    require(refs == ["BCB 3201"], "junior research")
                    unplaced.append({"row": idx, "years": [3], "role": "typical_research",
                                     "labels": refs, "hours": 3})
                else:
                    require("first or second year" in value and "popular" in value, "advisory timing")
                    unplaced.append({"row": idx, "years": [1, 2], "role": "general_elective_examples",
                                     "labels": refs, "hours": None})
        yield {"url": url, "program_id": pid, "track": track, "table": table_index + 1,
               "placement": ENTRY[table_index], "scope": "AXLE_legacy", "terms": terms, "unplaced": unplaced}
