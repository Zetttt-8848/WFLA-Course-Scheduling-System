"""Extract the CHE ordinal three-year example and three dated fall/spring diagrams."""
from __future__ import annotations

import re

from ...model import read_rows
from ...verify import require
from ..uva_engineering.source import course, slot, term

URLS = {
    "chem": "https://engineering.virginia.edu/department/chemical-engineering/academics/undergraduate-programs/bs-chemical-engineering",
    "chegen": "https://engineering.virginia.edu/sites/default/files/_common/departments-programs/che/UVAEng_CHECurriculum_general.pdf",
    "chemap": "https://engineering.virginia.edu/sites/default/files/_common/departments-programs/che/UVAEng_CHECurriculum_biotech.pdf",
    "premed": "https://engineering.virginia.edu/sites/default/files/_common/departments-programs/che/UVAEng_CHECurriculum_premed.pdf"
}
# The first-page diagrams are indexed out of order. Coordinates were checked against each page.
MAPS = {
    "chegen": ("general", [7, 0, 12, 17, 22, 27, 32, 38]),
    "chemap": ("biotechnology", [42, 35, 0, 5, 10, 15, 20, 26]),
    "premed": ("pre_med_guidance", [37, 30, 43, 0, 5, 10, 15, 21]),
}
WIDTHS = (5, 7, 5, 5, 5, 5, 6, 5)
CODE = re.compile(r"\b[A-Z]{2,4}\s+\d{3}[\dX]\b")
PHYSICS = [["ECE 2200"], ["PHYS 2415", "PHYS 2419"]]
PCHEM = [["CHE 4561"], ["CHEM 3410"], ["CHEM 3610"]]


def read_index(path):
    data = read_rows(path)
    require(len(data) == len(URLS) and {k for k, _ in data} == URLS.keys(), "missing or duplicate source")
    pages = {}
    for key, doc in data:
        require(doc["url"] == URLS[key], "source redirect")
        pages[key] = {n: " ".join(s.split()) for n, _, s in doc["rows"]}
        require(len(pages[key]) == len(doc["rows"]), "duplicate line")
    reference = [pages["chegen"][n] for n in range(56, 109)]
    for key, off in (("chemap", -3), ("premed", 0)):
        require([pages[key][n+off] for n in range(56, 109)] == reference, "second page rules differ")
    return pages


def sources(pages, reviewed):
    for key, p in pages.items():
        yield {"key": key, "url": URLS[key], "locator": "pp.1–2" if key in MAPS else "ChE Curriculum Pathways",
               "line_range": [min(p), max(p)], "document_date": "2023-11-17" if key in MAPS else None,
               "reviewed": reviewed, "source_sha256": None, "reason": "public_index_no_original_bytes"}


def _row(n, p):
    cell = p[n]
    end = n
    if cell.count("|") == 1:
        end += 1
        cell += " "+p[end]
    code, subject, amount = (v.strip() for v in cell.split("|"))
    amount = int(amount)
    if code == "CHE 4474 & 4475":
        return slot(n, "CHE 4474", "CHE 4475", units=amount)
    if code.startswith("SWR or STS"):
        return slot(n, category="second_writing_or_sts_2000_3000", units=amount)
    if code:
        return slot([n, end] if end != n else n, course(code), units=amount)
    kind = subject.split("(")[0].strip().lower().replace(" ", "_")
    require(kind.endswith("elective"), "unexpected open position")
    return slot(n, category=kind, units=amount)


def accelerated(page):
    require("Three-Year" in page[224] and "128 Credits" in page[226] and "sample" in page[297], "scope")
    groups = []
    for ordinal, (start, end) in enumerate(((227, 238), (240, 248), (249, 257), (259, 268),
                                            (270, 278), (279, 286), (287, 294))):
        if ordinal:
            require(page[start] == f"### Semester {ordinal}", "accelerated semester order")
        items = []
        n = start+1
        while n < end:
            if n in page:
                row = _row(n, page)
                items.append(row)
                n = row["lines"][-1]
            n += 1
        total = int(page[end].split("|")[-1])
        require(sum(s["units"][0] for s in items) == total, "accelerated term credit mismatch")
        groups.append(term(ordinal, items, units=total))
    prior = groups[0]
    prior["ordinal"] = None
    prior["status"] = "ap_or_prior_college_credit"
    return {"key": "chem", "route": "accelerated", "source": "chem", "basis": "ordinal_only",
            "cohort": None, "unit_scope": "slot_and_term", "prerequisite_document": "web_undated",
            "prior_block": prior, "terms": groups[1:], "minimum_total": 128, "consultation_advised": True}


def _legacy_slot(p, key, n):
    cell = p[n]
    # The 2023 diagram p.1 has no per-course credit column. Use p.2 only when directly identified.
    offset = -3 if key == "chemap" else 0
    if cell.startswith("Physics II"):
        line = 47 if key == "chegen" else 49
        require(CODE.findall(p[line]) == ["ECE 2200", "PHYS 2415", "PHYS 2419"], "physics options")
        return {**slot([n, line], choices=PHYSICS, units=4), "component_units": [[4], [3, 1]]}
    if cell.startswith("Physical Chemistry"):
        line = 48 if key == "chegen" else 50
        require(CODE.findall(p[line]) == [x[0] for x in PCHEM], "physical chemistry choices")
        return {**slot([n, line, 107+offset, 108+offset], choices=PCHEM, units=3),
                "topic_required": {"CHE 4561": "physical_chemistry_for_engineers"},
                "crosslisted": ["CHEM 3410", "CHEM 3610"]}
    if m := CODE.match(cell):
        label = m.group()
        if label == "CS 111X":
            return slot(n, labels=[label])
        if label.startswith("CHEM ") and not (key == "premed" and label in {"CHEM 2411", "CHEM 2421"}):
            notes = " ".join(p[i+offset] for i in range(94, 98))
            value = re.search(label+r" \((\d+) hr\)", notes)
            require(value, "chemistry credit unverified")
            return {**slot(n, label, units=int(value[1])), "units_lines": [94+offset, 97+offset]}
        return slot(n, label)
    require("Elective" in cell, f"review missing course {key} L{n}")
    category = re.sub(r"\([a-z]\)", "", cell).lower().replace(" ", "_")
    return slot(n, category=category)


def historical(key, p):
    name, starts = MAPS[key]
    require(any("November 17, 2023" in s for s in p.values()), "publication date")
    require(any("First Year" in s for s in p.values()) and any("Fourth Year" in s for s in p.values())
            and any("Fall Semester Spring Semester" in s for s in p.values()), "year and season labels")
    terms = []
    for i, (first, width) in enumerate(zip(starts, WIDTHS, strict=True)):
        items = [_legacy_slot(p, key, n) for n in range(first, first+width)]
        terms.append(term(None, items, year=1+i//2, season=("fall", "spring")[i % 2]))
    return {"key": "chem", "source": key, "route": name, "basis": "year_season",
            "cohort": None, "unit_scope": "partial_slot_only", "terms": terms,
            "official_program": key != "premed", "prior_block": None,
            "prerequisite_document": "guide_2023"}


def extract(path):
    from . import requirements
    pages = read_index(path)
    return ([accelerated(pages["chem"])]+[historical(k, pages[k]) for k in MAPS],
            requirements.rules(pages), pages)
