"""Versioned projection of an offering block in Princeton's public Undergraduate Announcement."""
from __future__ import annotations

import re

from ...model import clean, digest
from ...plans.collect import candidates
from ...verify import require

SCHOOL = "princeton.edu"
ACCESSED = "2026-12-26"
VERSION = "princeton-ua-2026-v1"
EDITION = "2026-2027"
HOST = "https://ua.princeton.edu/fields-study/departmental-majors-degree-bachelor-"
AB, BSE = "A.B.", "B.S.E."
MENU = {AB: HOST + "arts", BSE: HOST + "science-engineering"}
ROOTS = {AB: MENU[AB], BSE: MENU[BSE].replace("fields-study", "academic-unit-category")}
SKIP = re.compile(r"@|contact|telephone|faculty member|professor|director [A-Z]|coordinator [A-Z]|"
                  r"[A-Z][a-z]+ [A-Z]\. [A-Z][a-z]+")
VISIBLE = re.compile(r"\b[A-Z]{2,5}\s*\d{3}\b|courses?|require|pre.?requisi|-(?:level|year)|seniors?|"
                     r"juniors?|sophomore|first.year|freshmen|freshman|credit|grades?|semesters?|terms?|thesis", re.I)
COURSE = re.compile(r"\b([A-Z]{2,5}) *(\d{3}[A-Z]?)(?!\w)")
SUFFIX = re.compile(r"^\s*(?:,\s*(?:(?:and|or)\s+)?|(?:and|or) +|/ *)(\d{3}[A-Z]?)(?!\w)")
NUMBER = r"\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve"
VALUES = {s: i for i, s in enumerate(NUMBER.split("|")) if i}
QUANTITY = re.compile(rf"\b({NUMBER}) (?:([\w-]+) )?courses?\b", re.I)
STAGES = {
    1: r"first[- ]year|freshm[ae]n", 2: r"sophomore|second[- ]year",
    3: r"junior|third[- ]year", 4: r"senior|fourth[- ]year",
}
MARKS = {
    "mandatory": r"must|requir|mandatory", "permission": r"permission|approval|approved",
    "exclusion": r"\b(?:except|not|only|cannot|exclud\w*)\b", "alternative": r"\bor\b|either|choose|select",
    "substitute": r"substitut|equivalent", "concurrent": r"concurrent", "prior": r"prior|before|prerequis",
    "advice": r"should|encourag|recommend|suggest", "deadline": r"no later than|by the|by [a-z]+ of",
    "thesis": r"thesis", "lab": r"\blab|laboratory", "fall": r"\bfall\b", "spring": r"\bspring\b",
    "summer": r"\bsummer\b", "winter": r"\bwinter\b", "graded": r"grade|pass/fail",
    "minimum": r"\bat least|minimum", "maximum": r"no more than|maximum|up to",
    "prerequisite": r"prerequis", "elective": r"elective", "core": r"\bcore\b",
    "track": r"\btrack\b", "independent": r"independent work",
}
SECTIONS = {
    "Prerequisites": "prerequisites", "Admission to the Program": "admission",
    "Advanced Placement": "placement", "Placement Guidelines": "placement",
    "Program of Study": "program", "Departmental Tracks": "tracks", "Language Requirements": "language",
    "Additional Requirements": "additional", "Independent Work": "independent",
    "Senior Departmental Examination": "examination",
}


def catalog():
    refs = candidates(SCHOOL)
    result = {(r["degree"], r["name"]): r for r in refs}
    require(len(result) == len(refs) and all(r["url"] == ROOTS[r["degree"]] for r in refs), "directory")
    return result


def labels(s):
    direct, short = [], []
    for m in COURSE.finditer(s):
        department = m[1]
        if department in {"AND", "OR", "TO", "IN", "A", "THE", "OF", "AS", "AT", "ON", "BA"}:
            continue
        tail = s[m.end():]
        if re.match(r"^ *(?:[–-] *(?:level|\d{3})|level|[-,] and \d{3}.level)", tail):
            continue
        direct.append(f"{department} {m[2]}")
        while more := SUFFIX.match(tail):
            tail = tail[more.end():]
            if re.match(r"^ *(?:[-–]level|level)", tail):
                break
            short.append(f"{department} {more[1]}")
    return list(dict.fromkeys(direct)), sorted(set(short)-set(direct))


def project(rows):
    sections, tracks, result = [], [], []
    current, track = None, None
    for n, s in rows:
        if s.startswith("### "):
            current, track = SECTIONS.get(s[4:]), None
            if current:
                sections.append([n, current])
            continue
        if not current:
            continue
        if current == "tracks" and s.startswith("#### "):
            title = s[5:]
            require(re.fullmatch(r"[\w ,-]+(?:\(\w+\))?|[\w .,:'&–-]+", title), "unaudited title shape")
            tracks.append([n, title])
            track = n
        direct, shared = labels(s)
        quantities = []
        for m in QUANTITY.finditer(s):
            count = int(m[1]) if m[1].isdigit() else VALUES[m[1].lower()]
            if 0 < count <= 40:
                quantities.append(count)
        mentions = [i for i, test in STAGES.items() if re.search(test, s, re.I)]
        markers = [t for t, test in MARKS.items() if re.search(test, s, re.I)]
        years = sorted(set(re.findall(r"\b20(?:1[0-9]|2[0-9]|3[0-9])\b", s)))
        if direct or quantities or mentions or years or markers:
            result.append([n, current, track, direct, shared, quantities, mentions, years, markers])
    return {"sections": sections, "tracks": tracks, "fields": result}


def compact(hit):
    require(hit["grade"] == hit["degree"] and hit["label"] == hit["title"] and hit["edition"] is True,
            "degree/title/edition mismatch")
    return {k: hit[k] for k in ("title", "degree", "url", "menuLine", "start", "end")} | project(hit["rows"])


def from_text(raw, degree, title, menu_line):
    lines = raw.splitlines()
    head, sep, url = lines[0].partition(" | Undergraduate Announcement (")
    require(sep and url.endswith(")") and head == title and "# Undergraduate Announcement 2026 - 2027" in raw,
            "announcement identity")
    url = url[:-1].split(" ; rewritten summary of ")[-1]
    result = {"url": url, "title": title, "degree": degree, "start": None, "end": None, "menuLine": menu_line}
    rows, scope = [], None
    for line in lines[2:]:
        m = re.match(r"^L(\d+): *(.*)$", line)
        if not m or int(m[1]) < 52:
            continue
        n, text = int(m[1]), clean(m[2])
        if text == degree and result["start"] is None:
            result["start"] = n
        elif result["start"] is not None:
            if text in {"Offering type", "## Faculty"} or text.startswith("## Courses"):
                result["end"] = n
                break
            if text.startswith("### "):
                scope = text[4:]
            if not scope or scope.startswith(("Goals for", "Additional Information")) or SKIP.search(text):
                continue
            if text.startswith("###") or VISIBLE.search(text):
                rows.append([n, re.sub(r"【\d+†([^†】]+).*?】", r"\1", text)])
    require(result["start"], "offering type not found")
    return result | project(rows)


def rebuild(source):
    """Local, line-numbered result texts only. No network or publication of raw pages."""
    for degree in (AB, BSE):
        key = "ab" if degree == AB else "bse"
        index_text = (source / f"{key}.txt").read_text(encoding="utf8")
        require(MENU[degree] in index_text and "Undergraduate Announcement 2026 - 2027" in index_text,
                "index version")
        for m in re.finditer(r"^L(\d+):\s+\* 【(\d+)†([^】]+)】", index_text, re.M):
            num, _, title = m.groups()
            if int(num) >= 55 and (degree, title) in catalog():
                raw = (source / key / f"{num}.txt").read_text(encoding="utf8")
                yield from_text(raw, degree, title, int(num))
