"""Extract course assertions from numbered public university page and document excerpts."""
from __future__ import annotations

import re
from ...model import read_rows
from ...verify import require

URLS = {
    "early": "https://education.virginia.edu/academics/programs/early-childhood-education-bsed-bachelor-science-education",
    "elementary": "https://education.virginia.edu/academics/programs/elementary-education-bsed-bachelor-science-education",
    "esl": "https://education.virginia.edu/academics/programs/english-second-language-bsed-bachelor-science-education",
    "kinesiology": "https://education.virginia.edu/academics/programs/kinesiology-bsed-bachelor-science-education",
    "secondary": "https://education.virginia.edu/academics/programs/secondary-education-bsed-bachelor-science-education",
    "special": "https://education.virginia.edu/academics/programs/special-education-bsed-bachelor-science-education",
    "speech": "https://education.virginia.edu/academics/programs/speech-communication-disorders-bsed-bachelor-science-education",
    "youth": "https://education.virginia.edu/academics/programs/youth-social-innovation-bsed-bachelor-science-education",
    "transfer": "https://education.virginia.edu/documents/bsedspeechcommunicationdisorderstransferguide2026-2027",
    "admission": "https://education.virginia.edu/admission/undergraduate-admission/admission-current-uva-undergrads"
}
NAMES = {
    "early": "Early Childhood Education",
    "elementary": "Elementary Education",
    "esl": "English as a Second Language Education",
    "kinesiology": "Kinesiology",
    "secondary": "Secondary Education",
    "special": "Special Education",
    "speech": "Speech Communication Disorders",
    "youth": "Youth and Social Innovation",
}
TEACHING = ("early", "elementary", "esl", "secondary", "special")
COURSE = re.compile(r"\b(?:EDIS|EDLF|EDHS|PSYC|MATH) \d{4}\b")
TERM = re.compile(r"^(Third|Fourth)[- ]Year: (Fall|Spring)$")
START = {"early": 139, "elementary": 139, "esl": 145, "secondary": 204, "special": 139}
TRACKS = ("science", "english", "mathematics", "social_studies")
CREDIT_LINES = {"early": 104, "elementary": 104, "esl": 104, "secondary": 104, "special": 104,
                "speech": 102, "youth": 102, "kinesiology": 109}


def read_index(path):
    items = read_rows(path)
    require(len(items) == len(URLS) and {k for k, _ in items} == URLS.keys(), "incomplete index")
    pages = {}
    for key, doc in items:
        require(doc["url"] == URLS[key], "unexpected source")
        text = {i: " ".join(line.split()) for i, page, line in doc["rows"]}
        require(len(text) == len(doc["rows"]), "duplicate locator")
        if key in CREDIT_LINES:
            require(text[CREDIT_LINES[key]] == "120", "review degree units")
        pages[key] = text
    return pages


def _line(page, pattern):
    positions = [n for n, t in page.items() if re.search(pattern, t, re.I)]
    require(len(positions) == 1, f"recheck support for {pattern!r}")
    return positions[0]


def _track(key, line, text):
    if key != "secondary" or line < 241:
        return None
    if "Science" in text:
        return "science"
    if "English" in text:
        return "english"
    if "Mathematics" in text:
        return "mathematics"
    if "Social Studies" in text:
        return "social_studies"
    raise ValueError(f"review secondary branch at line {line}")


def _slot(key, pos, txt, conditional, rules):
    codes = COURSE.findall(txt)
    require(codes, "unknown course prefix")
    attributes = []
    if "EDIS 2800" in codes:
        attributes.append("earlier_if_second_year_entry")
    if conditional:
        attributes.append("if_not_already_completed")
    if "another approved" in txt:
        attributes.append("other_approved_substitute")
    if "may substitute" in txt:
        attributes.append("substitutes")
    limits = None
    if conditional and key in {"secondary", "esl"}:
        limits = ["fall", "spring"]
    if "practicum" in txt:
        attributes.append("practicum")
    n = re.search(r"(\d+)[- ]credits?", txt, re.I)
    units = int(n[1]) if n else None
    unit_line = pos if n else None
    if codes[0].startswith("EDIS 486") or codes[0].startswith("EDIS 488"):
        phase = 1 if codes[0].startswith("EDIS 486") else 2
        attributes.append(f"internship_{phase}")
        if key == "secondary":
            unit_line = 251 if phase == 1 else 270
            units = int(re.search(r"(\d+)-credit", rules[unit_line])[1])
        require(units == (6 if phase == 1 else 12), "placement units")
    if len(codes) > 1:
        require(" or " in txt, "ambiguous conjunction")
    return {"line": pos, "slot": pos, "codes": codes, "kind": "one_of" if len(codes) > 1 else "course",
            "track": _track(key, pos, txt), "flags": attributes, "season_options": limits,
            "units": [units, units] if units is not None else None, "units_line": unit_line}


def teaching(pages, key):
    page = pages[key]
    terms = []
    conditional = False
    for n, t in sorted(page.items()):
        if n < START[key]:
            continue
        if m := TERM.fullmatch(t):
            terms.append({"year": 3 if m[1] == "Third" else 4, "season": m[2].lower(),
                          "header_line": n, "items": []})
            conditional = False
        elif t.startswith("Students who have not completed"):
            conditional = True
        elif re.match(r"^\* E(?:DIS|DLF) \d", t):
            terms[-1]["items"].append(_slot(key, n, t, conditional, page))
    require([(t["year"], t["season"]) for t in terms] ==
            [(3, "fall"), (3, "spring"), (4, "fall"), (4, "spring")], "four terms expected")
    entry = _line(page, "first semester of the major")
    conditional_line = _line(page, "Students who have not completed")
    prereq = _line(page, "prior to fourth-year")
    flexible = _line(page, "can be completed during the fall or spring") if key in {"esl", "secondary"} else None
    first = _line(page, "^For Internship I,")
    last = _line(page, "^In Internship II,")
    days = re.search(r"(two|three) days per week", page[first])
    require(days and "mid-August" in page[first] and "end of November" in page[first], "fieldwork interval")
    require(all(p in page[last] for p in ("contract hours every day", "first week of January", "end of April",
                                          "may not take additional coursework")), "review final semester")
    constraints = {
        "entry_exception": {"line": entry, "if_entry_year": 2, "course": "EDIS 2800", "when": "first_major_term"},
        "already_completed_line": conditional_line, "flexible_line": flexible,
        "before_year_4": {"line": prereq, "licensure_modules": True, "take_praxis": True},
        "fall_site": {"line": first, "days_per_week": {"two": 2, "three": 3}[days[1]],
                      "weekdays": None, "start": "mid_august", "end": "late_november"},
        "spring_site": {"line": last, "every_contract_day": True, "hours": None, "start": "first_week_january",
                        "end": "late_april", "additional_coursework_allowed": False}}
    return {"key": key, "terms": terms, "conditions": constraints}


def speech_transfer(pages):
    page = pages["transfer"]
    require("2026-2027" in page[80] and "3rd year" in page[142], "wrong transfer guide")
    core = []
    for pos, terms in ((16, [1, 2]), (20, [1]), (22, [1]), (28, [2]), (33, [2]), (36, [1, 3]), (75, [4])):
        match = re.search(r"(EDHS \d{4}) (\d+)", page[pos])
        require(match and match[2] == "3", "core credit")
        core.append({"code": match[1], "line": pos, "transfer_semesters": terms,
                     "suggested": "Recommended" in page[pos], "units": 3})
    prereqs = COURSE.findall(page[77]+" "+page[78])
    require(prereqs == ["EDHS 4030", "EDHS 4040", "EDHS 4050"], "prerequisites")
    special = COURSE.findall(" ".join(page[n] for n in range(41, 46)))
    development = COURSE.findall(" ".join(page[n] for n in range(55, 63)))
    require(len(special) == 8 and len(development) == 10 and "PSYC 4110" in development, "transfer menus")
    require("fall or spring" in page[16] and "1st or 3rd semester (fall)" in page[36] and
            "2nd semester (spring)" in page[33] and "4th semester (spring)" in page[76], "season labels")
    return {"key": "transfer", "scope": "VCCS_AS_health_sciences", "term_basis": "relative_to_transfer",
            "seasons": ["fall", "spring", "fall", "spring"], "season_lines": [16, 33, 36, 76],
            "pre_transfer": {"lines": [127, 144], "credit_range": [60, 62],
                             "competitive_junior_transferable": [54, 60], "competitive_gpa_minimum": 3,
                             "example_equivalence": ["EDU 250", "EDIS 3020"],
                             "nontransferable": ["MTH 161", "MTH 162", "MTH 167"]},
            "catalogue_year": "2026-27", "core": core,
            "prior": {"course": "EDHS 4150", "requires_all": prereqs, "lines": [75, 78]},
            "second_writing": {"line": 87, "semester": 4, "units": 3, "example": "PSYC 4110", "alternatives": True},
            "menus": [{"category": "special_populations", "minimum": 12, "labels": special, "lines": [41, 50]},
                      {"category": "developmental", "minimum": 12, "labels": development,
                       "maximum": {"EDHS 4993": 3}, "slash_group_review": development[:3], "lines": [55, 68]}],
            "elective_units": 15, "post_transfer_minimum": 60, "minimum_each_term": 12, "credit_lines": [94, 98],
            "needs_evenings": True, "access_lines": [179, 180],
            "catalogue_anchor": "first_community_college_term_after_high_school", "anchor_lines": [176, 177]}


def extract(path):
    pages = read_index(path)
    return [teaching(pages, key) for key in TEACHING], speech_transfer(pages)
