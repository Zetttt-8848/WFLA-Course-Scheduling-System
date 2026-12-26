"""Slots in the published term grids and a separate index of earlier course references."""
from __future__ import annotations

import re
from pathlib import Path

from ...model import digest, packed, read_json
from ...verify import require
from . import source, policy

YEARS = ["FIRST", "SECOND", "THIRD", "FOURTH", "FIFTH"]
NUMBER = r"\d+(?:\.5)?"
INTERVAL = NUMBER+r"(?:[-–]"+NUMBER+r")?"
CREDIT = re.compile(r"\(?("+INTERVAL+r") credits?\)", re.I)
HEADING = re.compile(r"([A-Z]+) YEAR (FALL|WINTER) TERM: CREDIT TOTAL = ("+INTERVAL+r") credits?")
SUBJECTS = (
    "Music Education", "Musical Theatre", "Piano Literature", "Organ Literature", "Voice Literature",
    "Sacred Music", "Secondary Lessons", "Early Music", "Piano Lit", "Theory", "Performance", "Theatre",
    "Piano", "Musicology", "Jazz", "PAT", "Ensemble", "English", "Voice", "Education", "Conducting",
    "Composition", "Musperf", "Dance", "Harp", "Organ", "Opera", "EECS", "Math", "Physics", "Music",
    "Violin", "Voicelit", "RCMUSIC", "Chamber", "Arts Administration", "WGS", "FTVM", "RCHUMS", "Interarts")
CODE = re.compile(r"\b("+"|".join(SUBJECTS)+r") (\d{3}(?:(?:/| OR )\d{3})*)\b(?![- ]level)", re.ASCII)
GENERIC = {"Performance", "Secondary Lessons"}
SPLIT = re.compile(r" OR | \(or (?=Jazz )")


def bounds(text):
    parts = [float(x) if "." in x else int(x) for x in re.split("[-–]", text)]
    require(1 <= len(parts) <= 2 and parts[0] <= parts[-1], "invalid credit range")
    return [parts[0], parts[-1]]


def labels(text):
    return [subj+" "+n for subj, nums in CODE.findall(text) for n in re.split("/| OR ", nums)]


def item(n, text):
    text = text.removeprefix("* ")
    amounts = [bounds(q) for q in CREDIT.findall(text)]
    require(amounts and len(set(map(tuple, amounts))) == 1, f"check line {n} credits")
    row = {"line": n, "units": amounts[0]}
    codes = labels(text)
    if not codes:
        name = CREDIT.sub("", text).strip()
        require(not re.search(r"\d{3}(?!-level)", name, re.I) and len(name) < 70, "unparsed label")
        return {**row, "codes": [], "kind": "category", "area": name}
    require(CODE.match(text), f"unparsed subject at {n}")
    subj, nums = CODE.match(text).groups()
    kind = "named"
    if subj in GENERIC:
        # These can describe instrument-specific lesson sequences without a registrar subject.
        row["lesson_labels"] = codes
        codes = []
        kind = "lesson"
    elif " OR " in nums or subj == "English" and "/" in nums:
        kind = "options"
        row["branches"] = [[c] for c in codes]
        if "or equivalent" in text:
            row["equivalent_allowed"] = True
    elif "/" in nums:
        kind = "slash"
    elif len(codes) > 1:
        parts = SPLIT.split(text)
        branches = [labels(part) for part in parts]
        require(len(parts) > 1 and sum(branches, []) == codes, f"ambiguous row {n}")
        row["branches"] = branches
        kind = "options"
        if "OR elective" in text:
            row["open_elective_branch"] = len(parts)-1
        if "Percussionists" in text:
            row["percussion_branch"] = 1
        if "if placed" in text:
            row["placement_branch"] = 0
        if "/Theory" in text:
            row["slash_in_branch"] = 0
    if "if not taking" in text:
        row["exclusive"] = "MUSED_341_342"
    if "if required" in text:
        row["if_required"] = True
    return {**row, "kind": kind, "codes": codes}


def preamble(key, rows):
    mins, refs, changes = [], [], []
    for n, x in rows:
        m = re.match(r"Minimum ([A-Za-z -]+): (\d+)", x)
        if m:
            mins.append({"line": n, "area": m[1], "minimum": int(m[2])})
        codes = labels(x)
        if codes:
            ref = {"line": n, "codes": codes}
            amounts = CREDIT.findall(x)
            if len(amounts) == len(codes) == 1 and CODE.match(x.removeprefix("* ")):
                ref["units"] = bounds(amounts[0])
            refs.append(ref)
        if "can be taken in place of Theory 239/249" in x:
            require("Theory 240/250" in x and "some 400-level Theory" in x, "prerequisite warning")
            changes.append({"line": n, "substitution": {"Theory 239/249": "Jazz 220", "Theory 240/250": "Jazz 221"},
                            "check_400_level_theory_prerequisites": True})
        if "Music Education 341:" in x and "OR Music Education 342:" in x:
            require(key in policy.INSTRUMENTAL, "unexpected either/or")
            changes.append({"line": n, "exclusive": "MUSED_341_342", "take": 1,
                            "choices": dict(zip(codes, map(bounds, CREDIT.findall(x))))})
        if "Music Education 495: Student Teaching" in x:
            require("7-11 credits" in x, "check practice credits")
            changes.append({"line": n, "student_teaching_units": [7, 11]})
    total, = [v["minimum"] for v in mins if v["area"].startswith("Total")]
    guideline, = [n for n, x in rows if "term layout is provided as a guideline only" in x]
    return {"minimum": total, "credit_floors": mins, "references": refs, "exceptions": policy.exceptions(key),
            "rules": changes, "guideline_line": guideline}


def extract(raw, key, info):
    raw = Path(raw)
    data = (raw/(key+".txt")).read_text(encoding="utf-8-sig")
    rows = [(n, " ".join(x.split())) for n, x in enumerate(data.splitlines(), 1) if x.strip()]
    require("2026" in data[:400] and "2027" in data[:400] and "BACHELOR" in data[:400], "admission cohort")
    split = next(i for i, (_, x) in enumerate(rows) if HEADING.fullmatch(x))
    pre = preamble(key, rows[:split])
    bold = source.bold_projection(raw/"t234.docx", rows[split:]) if key == "t234" else {}
    terms = []
    for n, x in rows[split:]:
        m = HEADING.fullmatch(x)
        if m:
            terms.append({"line": n, "year": YEARS.index(m[1])+1, "season": m[2].lower(),
                          "stated_units": bounds(m[3]), "items": []})
        else:
            require(x.startswith("* ") or (key == "t314" and n == 88), f"unexpected slot {key}/{n}")
            slot = item(n, x)
            if n in bold:
                slot["term_required"] = True
                slot["word_paragraph"] = bold[n]
            terms[-1]["items"].append(slot)
    return {"id": key, "name": info["name"], "url": info["site"], "index_line": info["n"],
            "normalized_text_sha256": digest(data.encode()), "nongap_lines": len(rows),
            "formatted_selection_sha256": digest(packed(sorted(bold.items())).encode()) if bold else None,
            "edition": "2026-27", "entry": "fall_2026", "terms": terms, **pre}


def extract_all(raw):
    for key, info in read_json(source.CATALOG).items():
        if info.get("doc"):
            yield extract(raw, key, info)
