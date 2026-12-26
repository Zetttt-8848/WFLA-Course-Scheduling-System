"""Parse chart cells without inventing course choices or assigning units to blank slots."""
from __future__ import annotations

import re

RANGE = re.compile(r"\b([A-Z]{2,6}) +(\d{3})\s*(?:[-–] *(?:(\d{3})\b|[Ll]evel)|\+)")
CODE = re.compile(r"\b(?:([A-Z]{2,6}) *)?(\d{3}[a-zA-Z]{0,3})\b")
TIME = re.compile(r"\b(Fall|Spring)\b", re.I)
CREDITS = re.compile(r"\b(\d)(?: *(OR|TO|[-–]) *(\d))? *UNITS?\b", re.I)
SHORT = {"GE", "OR", "AND", "THE", "FALL", "SPRING", "FOR", "ONLY", "II", "III", "IV"}


def extract(s):
    # Bare follow-on numbers are accepted only within a printed enumeration.
    s = s.replace("GR or LAT ", "GR/LAT ")
    results = []
    last, prior = None, 0
    for m in CODE.finditer(s):
        subject, n = m.groups()
        if subject in SHORT:
            subject = None
        if not subject:
            if not last or not re.search(r"\bor\b|/|,|\band\b|\+", s[prior:m.start(2)], re.I):
                continue
            subject = last
        if prev := re.search(r"\b([A-Z]{2,6})/$", s[:m.start()]):
            results.append((prev[1] + " " + n, m.start()))
        results.append((subject + " " + n, m.start()))
        last, prior = subject, m.end()
    return results


def kind(s):
    if re.search(r"^GE ?Seminar|^GESM\b", s, re.I):
        return "ge_seminar"
    if re.search(r"^GE\b", s):
        return "ge"
    if "Foreign Language" in s:
        return "language"
    if s == "Dornsife BA":
        return "other_major"
    if "lective" in s:
        return "elective"
    if "CAPSTONE" in s.upper():
        return "capstone"
    return "unspecified_requirement"


def parse(s):
    ranges = RANGE.findall(s)
    without_ranges = RANGE.sub("", s)
    raw = extract(without_ranges)
    codes = list(dict.fromkeys(v for v, pos in raw))
    result = {"kind": kind(s), "labels": codes}
    if ranges:
        result["number_bounds"] = [[sub, int(lo), int(hi) if hi else None] for sub, lo, hi in ranges]
    if raw:
        result["kind"] = "course" if len(codes) == 1 else "one"
        if len(raw) != len(codes):
            result["duplicate_printed"] = True
        if len(codes) > 1 and re.search(r"\band\b|\+", re.sub(r"\([^)]*\)", "", s), re.I):
            result["kind"] = "check_relation"
        if "463L + 467L" in s:
            result["kind"] = "one_group"
            result["groups"] = [[c] for c in codes[:-2]] + [codes[-2:]]
        elif ranges or re.search(r"\bor\b[^()]*Elective", s, re.I):
            result["kind"] = "partial_options"
        elif re.search(r"\b[A-Z]{2,6}/[A-Z]{2,6} \d{3}", s):
            result["kind"] = "shared_label"
    if "if needed" in s.lower():
        result["conditional"] = True
    if "MAYMESTER" in s.upper():
        result["special_session"] = "Maymester"
    if "*" in s:
        result["footnote"] = True
    if "RECOMMENDED" in s.upper():
        result["recommended"] = True
    if u := CREDITS.search(s):
        result["units"] = [int(u[1])] if not u[2] else [int(u[1]), int(u[3])]
        if u[2] and u[2].upper() != "OR":
            result["unit_range"] = True
    if "GE " in s or "GE-" in s:
        ge = re.findall(r"\b[A-H]\b", re.sub(r"^Foreign Language I+", "", s))
        if ge:
            result["ge_mentions"] = sorted(set(ge))
    hints = [m[1].title() for m in TIME.finditer(without_ranges)]
    if hints:
        if s == "MATH 434/440 (FALL) or MATH 435 (SPRING)":
            result["by_option"] = {"MATH 434": "Fall", "MATH 440": "Fall", "MATH 435": "Spring"}
        elif s.startswith("CHEM 103L (FALL) or"):
            result["by_option"] = {"CHEM 103L": "Fall"}
        elif len(set(hints)) == 1:
            result["season_note"] = hints[0]
        elif len(hints) == len(codes):
            result["by_option"] = dict(zip(codes, hints))
        else:
            result["season_unresolved"] = True
        result["only"] = "ONLY" in s.upper()
    if parity := re.search(r"(EVEN|ODD) YEAR", s.upper()):
        result["parity"] = parity[1].lower()
    if "EVERY OTHER" in s.upper():
        result["alternate_years"] = True
    return result


def conflicts(item, term, start_parity=None):
    """Only flag literal discrepancies. A different route, waiver or future offering may resolve one."""
    issues = []
    if item.get("season_note", term["season"]) != term["season"]:
        issues.append("season")
    if "parity" in item and start_parity:
        delta = term["year"] - 1 + int(term["season"] == "Spring")
        parity = ("even", "odd")[(delta + (start_parity == "odd")) % 2]
        if parity != item["parity"]:
            issues.append("calendar_parity")
    if item.get("season_unresolved"):
        issues.append("check_option")
    return issues
