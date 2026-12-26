"""Requirement sheets. Keep semester codes literal and unit cells scoped to their printed row."""
from __future__ import annotations

import re

from ...verify import require

TERMS = {"FaSp", "Fa/Sp", "Fa", "Sp", "FaSpSu", "Sp/Fa", "Fall", "Spring",
         "Biennial", "Biennial/Fa", "Biennial/Sp", "Varies"}
COURSE = re.compile(r"([A-Z]{4}) (\d{3}[a-z]*)")
TAGS = (
    ("GENERAL EDUCATION", "GE_writing"), ("GUITAR COURSES", "guitar"), ("KEYBOARD OR DRUM", "proficiency"),
    ("MUSICAL ENSEMBLE", "ensemble"), ("MUSIC ENSEMBLE", "ensemble"), ("MUSIC THEORY", "theory_composition"),
    ("CONDUCTING", "conducting_orchestration"), ("MUSIC HISTORY", "history"), ("CAREERS", "careers_project"),
    ("ELECTIVES", "electives"), ("STRINGS", "strings"), ("KEYBOARD COURSES", "keyboard"),
    ("JAZZ STUDIES", "jazz"), ("GUITAR INTENSIVE", "guitar_intensive"), ("MUSIC TECHNOLOGY", "technology"),
    ("OTHER REQUIRED", "other_required"), ("PROFICIENCY", "proficiency"), ("PIANO", "piano"),
    ("VOCAL ARTS", "vocal_arts"), ("ENSEMBLE", "ensemble"), ("FOREIGN LANGUAGE", "language_diction"),
    ("INDIVIDUAL", "individual_instruction"), ("UPPER DIVISION CHORAL", "upper_division_choral"),
    ("POPULAR MUSIC", "popular_music"), ("PROGRAM INTENSIVE", "intensive"), ("MUSIC ELECTIVE", "music_electives"),
    ("CAPSTONE", "capstone"), ("LESSONS", "lessons_forum"), ("CORE THORNTON", "music_core"),
    ("WIND", "wind_percussion"), ("BUSINESS", "business"), ("MUSIC INDUSTRY", "music_industry"),
    ("MUSICIANSHIP", "musicianship"), ("MUSICOLOGY", "musicology"),
)


def _groups(spans):
    for x, y, t, f in sorted(spans, key=lambda r: r[1]):
        if x >= 80 or not re.match(r"^[A-Z]{2}", t):
            continue
        amt = re.search(r"(\d+) units?", t)
        if not amt and t != "ELECTIVES":
            continue
        tag = next((v for prefix, v in TAGS if t.startswith(prefix)), None)
        require(tag, "review new group")
        yield {"key": tag, "y": y, "header_units": int(amt[1]) if amt else None}


def _label(text, file, y):
    val = text.replace("*", "").removesuffix(" or")
    if COURSE.fullmatch(val) and "XXX" not in val:
        return "ab_group" if val.endswith("ab") else "course", val
    if re.fullmatch(r"[A-Z]{4} \d{3}-\d{3}", val):
        return "range", val
    if val.startswith("Select "):
        return "menu", "technology" if "Pop-Music" in file else "ensemble"
    if val.startswith("Advanced Guitar"):
        return "menu", "advanced_guitar"
    if val == "MUSC":
        return "menu", "musicology"
    if not val:
        # Both long MUIN names wrap onto the next baseline under their course numbers.
        if file.startswith("BS-"):
            return {307: ("course", "MUIN 410"), 366: ("course", "MUIN 497"),
                    504: ("menu", "musicianship")}[y]
        if "Wind-Percussion" in file:
            require(y == 443, "review conducting row")
            return "menu", "conducting"
        require("Production" in file, "review unlabelled requirement")
        return "menu", {357: "music_electives", 547: "composition", 610: "history_ge_a", 634: "history_choice"}[y]
    require(val in {"G.E.", "MUEN 3XX", "DCM Electives", "Electives", "DANC", "MXXX", "MXXX 301", "MTEC",
                    "MUHL/MUSC", "DANC Electives", "Industry Electives", "Tech Electives"}, "review category")
    return "category", val


def _rows(file, spans, groups):
    u, = [x for x, y, s, f in spans if s == "Units"]
    semester, = [x for x, y, s, f in spans if s == "Semester"]
    for px, y, raw, font in sorted(spans, key=lambda r: r[1]):
        if abs(px-semester) > 2 or raw == "Semester":
            continue
        require(raw in TERMS, "review new semester code")
        others = sorted([(x, t) for x, j, t, f in spans if abs(y-j) <= 2])
        left = [s for x, s in others if x < 80]
        require(len(left) <= 1, "review overlapping labels")
        units = [s for x, s in others if u-3 <= x < semester-8 and s != "♦"]
        require(len(units) <= 1, "review unit column")
        t = left[0] if left else ""
        kind, name = _label(t, file, y)
        group = max((g for g in groups if g["y"] < y), key=lambda g: g["y"])
        flags = []
        if t.endswith(" or"):
            flags.append("alternative_follows")
        if "*" in t or name == "MUIN 410":
            flags.append("footnote")
        if units and units[0].startswith("("):
            flags.append("parenthesized_units")
        if not units:
            require("alternative_follows" in flags, "unknown units")
        line = " ".join(s for x, s in others)
        prior, hint = [], None
        if "Prereq:" in line:
            prior = re.findall(r"[A-Z]{4} \d{3}[a-z]*(?:/\d{3}[a-z]*)?", line.split("Prereq:", 1)[1])
            if not prior:
                flags.append("menu_prerequisite_review")
            if any("/" in item for item in prior):
                flags.append("prerequisite_slash")
        if "Rec. Prep" in line:
            hint = re.search(r"Rec\. Prep:?\s*([^()]+)\)", line)[1]
        when = [z for x, z in others if re.fullmatch(r"(?:Fall|Spring) \d{4}", z)]
        require(len(when) <= 1, "several calendar terms")
        yield {"y": y, "group": group["key"], "kind": kind, "label": name,
               "row_units": int(re.search(r"\d+", units[0])[0]) if units else None,
               "semester": raw, "calendar_label": when[0] if when else None,
               "prerequisite_labels": prior, "suggested_preparation": hint, "flags": flags}


def extra_codes(rows, spans):
    """Retain labels on lines without a semester entry. They do not inherit a term from adjacent choices."""
    for x, y, t, f in sorted(spans, key=lambda r: r[1]):
        c = t.replace("*", "")
        if x >= 80 or not COURSE.fullmatch(c) or any(r["label"] == c and abs(r["y"]-y) <= 2 for r in rows):
            continue
        if any(r["label"] == c and 0 < r["y"]-y <= 12 for r in rows):
            continue
        yield {"y": y, "label": c}


def extract(file, spans):
    groups = list(_groups(spans))
    rows = list(_rows(file, spans, groups))
    credits = [t for x, y, t, f in spans if re.fullmatch(r"(?:128|132)(?: units)?", t)]
    require(len(credits) == 1, "degree total")
    for group in groups:
        members = [row for row in rows if row["group"] == group["key"]]
        group["row_numerals_sum"] = sum(row["row_units"] or 0 for row in members)
    require(len(set(g["key"] for g in groups)) == len(groups), "duplicate grouping")
    return {"file": file, "degree_units": int(credits[0][:3]), "groups": groups,
            "semester_rows": rows, "additional_labels": list(extra_codes(rows, spans))}
