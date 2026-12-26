"""Official sample plans, separately scoped advising information and sample elective sets."""

import re

from ...model import clean
from ...verify import require
from .profiles import ALIASES, text
from .locators import URLS

SEASONS = ("Fall", "Spring")
TABLES = {
    10: ["chemistry_first", "biology_first", "alternative"],
    47: ["standard", "standard_alternate", "ACS_certification"],
    53: ["standard", "alternate"],
}
LAB_PAIRS = {(31, 33), (32, 34), (51, 53), (52, 54), (61, 63)}
UPPER = {"ChemUL": "CHEM", "Chem UL": "CHEM", "Math UL": "MATH", "Phys UL": "PHYS"}


def item(value):
    if value in UPPER or value == "Elective":
        return {"kind": "upper_level" if value in UPPER else "elective", "subject": UPPER.get(value),
                "labels": []}
    if value == "BME/ChBE/Bio 163":
        return {"kind": "shared_designation", "labels": ["BME 163", "CHBE 163", "BIO 163"]}
    pair = re.fullmatch(r"(Chem|Bio|Phys|Math) ?(\d+)(?:(/| & | or | \(or )(?:Bio )?(\d+)\)?)?(\*)?", value)
    require(pair, f"unknown example cell {value}")
    prefix, first, link, last, star = pair.groups()
    codes = [f"{ALIASES[prefix.upper()]} {v}" for v in [first, last] if v]
    if not link:
        kind = "course"
    elif link == " & " or link == "/" and prefix == "Chem" and (int(first), int(last)) in LAB_PAIRS:
        kind = "all"
    else:
        require(link != "/" or (int(first), int(last)) in {(1, 11), (2, 12)}, "unknown slash")
        kind = "one"
    result = {"kind": kind, "labels": codes}
    if star:
        require(first in ("81", "82"), "new note")
        result["earlier_encouraged"] = True
    return result


def build(get, owners):
    for ref, names in TABLES.items():
        target = owners[ref]
        tables = get(ref).xpath(".//table")
        require(len(tables) == len(names), "new table count")
        for index, (table, track) in enumerate(zip(tables, names), 1):
            rows = table.xpath(".//tr")
            require(len(rows) == 5 and [text(c) for c in rows[0].xpath("./th|./td")] ==
                    ["Year", *SEASONS], "table header")
            terms = []
            for n, row in enumerate(rows[1:], 1):
                cells = row.xpath("./th|./td")
                y = ["First Year", "Sophomore", "Junior", "Senior"][n - 1] if ref == 10 else str(n)
                require(len(cells) == 3 and text(cells[0]) == y, "table year")
                for season, cell in zip(SEASONS, cells[1:]):
                    values = [clean(s) for s in cell.itertext() if clean(s)]
                    terms.append({"year": n, "season": season, "items": [
                        {"line": j, **item(v)} for j, v in enumerate(values, 1)]})
            yield {**{k: target[k] for k in ("school_id", "program_id", "unit_ids", "name")},
                   "id": f"tufts-{ref}-{index}", "ref": ref, "url": URLS[ref], "table": index,
                   "track": track, "scope": "major_only", "basis": "semester", "terms": terms,
                   "variant_ref": 55 if ref == 47 and index <= 2 else ref}


def seasonal(get):
    parts = re.split(r"Courses typically offered (?:in|over) (?:Fall|Spring|Summer) (?:semesters|sessions): ",
                     text(get(10)).split("Degree Sheet Submission Instructions")[0])
    require(len(parts) == 4, "offering pattern list")
    return {season: [item(v) for v in part.strip().split(", ")]
            for season, part in zip((*SEASONS, "Summer"), parts[1:])}


def examples(get):
    """Retain five slots, with slash labels and suffixes intact. Do not extract narratives."""
    token = r"[A-Z]{2,6} ?\d{1,3}(?:-\d+)?"
    for ref, count in zip(range(520, 524), (6, 7, 6, 6)):
        b = get(ref)
        snippets = text(b).split("Intro: ")[1:]
        heads = [text(h) for h in b.xpath(".//h2|.//h3")]
        require(len(snippets) == len(heads) == count, "examples")
        for n, entry in enumerate(snippets, 1):
            if n < count:
                entry = entry.split(heads[n], 1)[0]
            pairs = re.findall(rf"\b{token}(?:/{token})*\b", entry)
            require(len(pairs) == 5, f"check examples {ref}/{n}")
            items = []
            for k, pair in enumerate(pairs, 1):
                labels = [re.sub(r"^([A-Z]+)(?=\d)", r"\1 ", v) for v in pair.split("/")]
                role = ("intro", "methods", "practice", "application", "application") if ref == 522 else (
                    "intro", "methods", "elective", "elective", "elective")
                items.append({"slot": k, "role": role[k - 1], "labels": labels})
            yield {"ref": ref, "example": n, "track": ref - 519, "items": items,
                   "year": None, "semester": None}
