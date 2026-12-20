"""Disjoint source regions, degree labels, explicitly stated counts and elective references."""
from __future__ import annotations

import re

from ...plans.parse import text
from ...verify import require
from .locators import RECORDS, URLS

SCHOOL = "duke.edu"
CODE = re.compile(r"\b([A-Z]{2,12}(?:/[A-Z]{2,12})?|Chem|Math|Physics|Biology|Bio|Econ|English|Evanth|Biochem|Pharm|"
                  r"French|Italian|History|Neuro|Spanish|Linguistics|Neurosci|Statistics|German|Neuroscience|Economics)"
                  r"\s?(\d{3}[A-Z]{0,3}(?:-[1-9])?)(?!\w)")
TOTALS = {
    "0": (10, "10 Courses"), "x1": (11, "11 courses"), "2": (10, "10 Courses"),
    "x3": (10, "10 courses in Biology"), "6": (10, "10 Courses"), "11": (10, "total of ten courses"),
    "x12": (10, "10 Course Credits"), "19": (10, "10 Courses"), "20": (10, "10 Courses"),
    "21": (10, "10 one-credit courses"), "25": (14, "minimum of 14 courses"),
    "t0": (14, "14 courses"), "t2": (14, "minimum of 14 courses"), "t3": (14, "minimum of 14 courses"),
    "t4": (14, "minimum of 14 courses"), "t5": (14, "minimum of 14 courses"),
    "t6": (14, "minimum of 14 courses"), "27": (10, "10 Courses"), "t14": (34, "completion of 34 courses"),
    "x32": (10, "requires ten courses"), "x35": (10, "10 courses"), "x40": (10, "10 Courses"),
    "42": (10, "10 courses"), "43": (10, "10 Courses"), "x44": (10, "10 Courses"), "45": (10, "10 Courses")}
DEGREES = {"x5": "BS", "x5-1": "BA", "x7": "BS_with_concentration", "x7-1": "BS",
           "x7-2": "AB_with_concentration", "x7-3": "AB", "x14": "BS",
           "x14-1": "BS_financial_economics", "x14-2": "AB", "x33-2": "performance",
           "x36-1": "BS", "x36-2": "BA", "ab": "AB", "bs": "BS"}


def body(raw, ref):
    from lxml import html

    root = html.fromstring(raw.decode("utf-8"))
    for node in root.xpath('//script|//style|//noscript|//nav|//footer|//form|//svg|//header|'
                           '//*[contains(@class,"breadcrumb")]'):
        if node.getparent() is not None:
            node.getparent().remove(node)
    if ref in {"17", "29", "t9"}:
        return root
    results = root.xpath('//main|//*[@role="main"]')
    require(len(results) == 1, "unexpected body")
    return results[0]


def region(ref, root):
    if ref in {"17", "29", "t9"}:
        return " ".join(text(n) for n in root.xpath('//div[contains(@class,"field--name-field-text")]'))
    return text(root).split("Sidebar Navigation")[0].split("Undergraduate Contacts")[0].split("Cookie Consent")[0]


def labels(raw):
    result = []
    for m in CODE.finditer(raw):
        tail = raw[m.end():m.end()+15].lower()
        if m[1] in {"OR", "AND"} or re.match(r"[\s\-–]+level\b|\s*(?:\+|or above|and above|or higher|-\d{3})", tail):
            continue
        subject = "ECON" if m[1] == "Economics" else m[1].upper()
        value = subject + " " + m[2]
        if value not in result:
            result.append(value)
    return result


def variants(name, ref, root):
    raw = region(ref, root)
    out = []

    def add(s, track=None, cohort=None, count=None, *, locator="major", note=None):
        require(s.strip(), "missing source region")
        if ref in TOTALS:
            count, phrase = TOTALS[ref]
            require(phrase.lower() in s.lower(), "course count " + ref)
        out.append({"ref": ref, "url": URLS[ref], "scope": locator, "track": track or DEGREES.get(ref),
                    "cohort": cohort, "course_count": count, "note": note,
                    "labels": [] if ref in {"x4", "t12", "t15", "1"} else labels(s)})

    def between(start, stop=None):
        a = raw.index(start) if start else 0
        b = raw.index(stop, a + 1) if stop else len(raw)
        return raw[a:b]

    if ref == "9":
        tr, = [r for r in root.xpath(".//table//tr") if text(r).startswith("Bachelor of Arts: " + name)]
        add(text(tr), "BA", locator="credential_row")
    elif ref == "t8":
        for col, degree in enumerate(("BS", "AB")):
            add(" ".join(text(tb.xpath(".//td")[col]) for tb in root.xpath(".//table")), degree,
                locator="math_column_" + str(col + 1))
    elif ref == "17":
        split = "A.B. in Environmental Sciences & Policy"
        if name == "Environmental Sciences":
            s = between("B.S.in Environmental Sciences", split)
            require("17-18 courses" in s, "BS environmental range")
            add(s, "BS", count=[17, 18])
        else:
            s = between(split, "Minor in Environmental Sciences")
            require("14-15 courses" in s, "AB environmental range")
            add(s, "AB", count=[14, 15])
    elif ref == "t9":
        for degree, first, last, qty, marker in (
            ("BS", "B.S. in Earth & Climate", "A.B. in Earth & Climate", 16, "minimum of sixteen courses"),
            ("AB", "A.B. in Earth & Climate", "Minor The minor", 14, "minimum of fourteen courses")):
            s = between(first, last)
            require(marker in s, "earth count")
            add(s, degree, count=qty)
    elif ref == "29":
        add(between("A.B. in Marine Science", "B.S. in Marine Science"), "AB")
        add(between("B.S. in Marine Science", "Minor in Marine Science"), "BS")
    elif ref == "x34":
        heads = list(re.finditer(r"Psychology (AB|BS) – (New Curriculum Begins Fall 2026 and Forward|"
                                r"Matriculated Summer 2020 and Spring 2026|Matriculated Summer 2018 to Spring 2020)", raw))
        require(len(heads) == 6, "psychology cohorts")
        for j, head in enumerate(heads):
            end = heads[j+1].start() if j < 5 else raw.index("Interdepartmental Major in Psychology")
            qty = int(re.search(r"\((\d+)\) courses in psychology", raw[head.end():end])[1])
            if j == 5:
                require("required credits to 16" in raw[head.end():end], "PSY optional reduction")
            add(raw[head.end():end], head[1],
                ["from_2026_fall", "summer_2020_and_spring_2026_heading", "summer_2018_to_spring_2020"][j//2],
                qty, note="opt_out_to_16" if j == 5 else None)
    elif ref == "x34-1":
        heads = ["Neuroscience BS - pre-2025", "Neuroscience BS-new curriculum", "Neuroscience AB - pre-2025",
                 "Neuroscience AB- new curriculum", "Minor in Neuroscience-pre-2025"]
        for j in range(4):
            s = between(heads[j], heads[j+1])
            info = re.search(r"(\d+) Neuroscience Courses\s*/\s*(\d+) Co-requisites", s, re.I)
            require(info, "neuroscience counts")
            add(s, "AB" if j >= 2 else "BS", "new_includes_2025_fall" if j % 2 else "pre_2025",
                int(info[1]), note="additional_corequisites_" + info[2])
    elif ref == "t7":
        heads = list(re.finditer(r"Bachelor of (Science|Arts) for students who matriculated (in|prior to) Fall 2024", raw))
        require(len(heads) == 4, "statistics cohorts")
        for j, head in enumerate(heads):
            s = raw[head.start():heads[j+1].start()] if j < 3 else raw[head.start():]
            add(s, "BS" if head[1] == "Science" else "BA", "from_fall_2024" if j < 2 else "before_fall_2024",
                note="new_option_available" if j >= 2 else None)
    elif ref in {"x4", "t12", "t15"}:
        add(raw, locator="joint_plan_only")
    elif ref == "1":
        add(raw, locator="index_only")
    else:
        limits = {"0": (None, "Minor Requirement: 5"), "2": (None, "Requirements for the Minors"),
                  "11": ("Major Requirements A total", "Major Requirements IDM"),
                  "20": (None, "Requirements for the Minor"), "21": (None, "Minor 5 one-credit"),
                  "27": (None, "Italian and European Studies Track"), "x32": (None, "Requirements for the Minor"),
                  "x35": (None, "Minor Requirements 5")}
        s = between(*limits[ref]) if ref in limits else raw
        cohort = {"x36-1": "as_of_spring_2019", "x36-2": "as_of_spring_2019",
                  "x14-2": "beginning_fall_2022", "20": "2024_25_and_earlier_options",
                  "x40": "fall_2024_boundary_review"}.get(ref)
        add(s, cohort=cohort, locator="admissions_faq" if ref == "x39" else "major")
    return out


def page(name, pid, root):
    return {"program_id": pid, "name": name, "variants": [v for ref in RECORDS[name]
                                                         for v in variants(name, ref, root(ref))]}


def listed(v):
    return len(v["labels"]) >= 2
