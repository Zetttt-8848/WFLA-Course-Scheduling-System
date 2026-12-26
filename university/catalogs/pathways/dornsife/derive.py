"""Map a whole degree sheet onto its admission-directory ID and eight explicit terms."""

from __future__ import annotations

import re

from ...model import clean
from ...plans.collect import candidates
from ...verify import require
from . import cells, grid, rules

SCHOOL = "usc.edu"


def identity(s):
    s = re.sub(r"(?:- *|– *)?(?:Prior to Fall|Started in Fall|Fall \d\d\d\d).*", "", s)
    s = re.sub(r"\s*\((?:Adjunct Major|1 Lab First Semester)\)", "", s)
    return re.sub(r"[^A-Za-z]", "", s.replace("&", "and")).lower()


def directory():
    original = candidates(SCHOOL)
    entries = {identity(p["name"]): p for p in original}
    require(len(entries) == len(original) == 207, "ambiguous USC names")
    return entries


def target(i, title, entries):
    name = "English BA" if 16 <= i <= 19 else title
    require(identity(name) in entries, f"unmapped {i}")
    return entries[identity(name)]


def variant(i, j, title):
    compact = title.upper().replace(" ", "")
    detail = {}
    if match := re.search(r"BEFOREFALL(20\d\d)", compact):
        detail["before_fall"] = int(match[1])
    if i == 82:
        require("FORFALL2022ORSPRING2023" in compact, "special math cohort")
        detail["start_terms"] = ["Fall 2022", "Spring 2023"]
    if "EVENYEARSTART" in compact or "ODDYEARSTART" in compact:
        detail["entry_parity"] = "even" if "EVENYEARSTART" in compact else "odd"
    if match := re.search(r"WITHMATH(125|126)", compact):
        detail["initial_math"] = "MATH " + match[1]
    if i in (48, 50):
        detail["labs_first_term"] = 1
    track = {10: ["german", "polish", "russian"], 11: ["ancient_civilizations", "classical_humanities",
             "languages_literatures"], 12: ["literature_media_critical_thought", "foreign_language"],
             16: ["creative_writing"], 17: ["creative_writing"], 18: ["literature"], 19: ["literature"],
             64: ["tac", "csci_113_114", "csci_tac"], 97: ["csci_103_104_170", "csci_113_114_qbio"],
             99: ["medical", "biological", "sociocultural"],
             103: ["csci_310", "csci_360"], 104: ["csci_102_103", "csci_113_114"],
             125: ["general", "iranian_studies"]}
    if i in track:
        detail["track"] = track[i][j - 1]
    return detail


def make_path(i, j, page, source, program):
    raw, title = grid.read_grid(page)
    editions, revised, totals = grid.metadata(page)
    require(len(editions) == len(revised) == len(totals) == 1, f"chart metadata {i}/{j}")
    key = identity(source["listing"])
    if i in (98, 131):
        key = key.replace("withanemphasis", "emphasis")
    require(key in identity(title).replace("withanemphasis", "emphasis"), f"review title {i}/{j}")
    detail = variant(i, j, title)
    notes = rules.notes(i, j, clean(page.get_text()))
    terms, warnings = [], []
    for n, col in enumerate(raw):
        term = {"year": n // 2 + 1, "season": grid.SEASONS[n % 2], "items": []}
        for k, label in enumerate(col, 1):
            require(label, f"empty cell {i}/{j}/{n+1}/{k}")
            item = {"row": k, **cells.parse(label)}
            issues = cells.conflicts(item, term, detail.get("entry_parity"))
            if item.get("duplicate_printed"):
                issues.append("duplicate_option")
            if "DCSI 351" in item["labels"]:
                issues.append("prefix_as_printed")
            if item["kind"] == "check_relation":
                issues.append("check_relation")
            if issues:
                warnings.append({"column": n + 1, "row": k, "issues": issues})
            term["items"].append(item)
        terms.append(term)
    if "review_title_cell_difference" in notes:
        warnings.append({"issues": ["header_options"]})
    return {"id": f"usc-dornsife-{i:03d}-{j}", "ref": i, "page": j, "url": source["url"],
            **{k: program[k] for k in ("school_id", "unit_ids", "name", "program_id")},
            "edition": editions[0], "updated": revised[0], "degree_units": totals[0],
            "variant": detail, "notes": notes, "review": warnings, "terms": terms}
