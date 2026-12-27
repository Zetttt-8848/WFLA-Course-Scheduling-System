"""Reproject CMU tables with heading, branch and admissions context."""
from __future__ import annotations

import re

from ...model import digest
from ...verify import require
from .. import fetch
from . import source as src, languages

YEAR = ["FIRST-YEAR", "SECOND-YEAR", "THIRD-YEAR", "FOURTH-YEAR"]
CODE = re.compile(r"\b\d\d-\d{3}\b")
MUSIC = {"voice": "Vocal Performance", "piano": "Piano Performance", "strings": "Instrumental Performance",
         "winds": "Instrumental Performance"}
OTHER = {"irps": "International Relations and Politics", "stats": "Statistics",
         "neuro": "Biological Sciences: Neuroscience Track"}
TITLES = {**MUSIC, **OTHER, **languages.TITLES}
DISPLAY = {
    "voice": "voicetextcontainer", "piano": "pianotextcontainer", "strings": "stringinstrumentstextcontainer",
    "winds": "woodwindbrassandpercussioninstrumentstextcontainer",
}
CATEGORIES = {
    "First-Year Writing Course": "writing", "Chamber Music": "chamber", "Major Studio": "studio",
    "Performance Elective": "performance", "General Studies Course": "general", "Elective": "elective",
    "Music Support Courses": "support", "Music Support Course": "support",
    "Music Support Course in Analysis": "analysis", "Production: Performance (Opera 2 or 3)": "opera_2_3",
    "Production: Performance (Opera 1 or 2)": "opera_1_2",
    "Global, Cultural, & Diverse Perspectives": "gcd", "Global, Cultural, & Diverse Perspectives Course": "gcd",
    "Global, Cultural, and Diverse Perspectives Course": "gcd",
    "Language Course*": "language", "Disciplinary Perspectives: Humanities": "humanities",
    "IRPS Elective": "irps_elective", "First-Year Writing": "writing", "General Education": "general",
    "Grand Challenge Seminar": "seminar", "CMU/WSP or STUDY ABROAD*": "off_campus", "Explore": "explore",
    "Intermediate Data Analysis course": "intermediate_analysis", "Course toward concentration": "concentration",
    "36-3xx or 36-4xx Advanced Data Analysis Elective": "advanced_analysis",
    "36-46x Special Topics course": "special_topics", "36-46x Special Topics": "special_topics",
}
BUCKETS = {
    "Major Studio": "studio", "Languages": "languages", "Ensemble": "ensemble",
    "Production & Production Crew": "production", "Convocation": "convocation",
    "Vocal Coaching": "coaching", "Voice Studio Performance Class": "voice_studio",
    "Other Music Courses": "other_music", "Mandatory CMU Courses (Core@CMU, First-Year Writing, GCD)": "cmu",
    "Electives": "electives", "Music Support": "music_support", "Chamber Music": "chamber",
    "General Studies": "general",
}


def clean(node):
    return " ".join(node.text_content().split())


def heading(tab):
    match = re.fullmatch(r"(\w+-YEAR) (FALL|SPRING) \((\d+) UNITS\)", clean(tab.getprevious()).upper())
    require(match, "missing year heading")
    return {"year": YEAR.index(match[1])+1, "season": match[2].lower(), "stated": int(match[3])}


def rows(table):
    return [[clean(c) for c in row.xpath("./td")] for row in table.xpath(".//tr[td]")]


def music(doc, page):
    """Convert 32 single-term course lists, retaining the original heading versus subtotal."""
    tables = doc.xpath('//div[contains(@id,"textcontainer")]//table[contains(@class,"sc_courselist")]')
    summaries = doc.xpath('//div[contains(@id,"textcontainer")]//table[contains(@class,"sc_2coltable")]')
    require(len(summaries) == 5 and len(tables) == len(page["tables"]) == 32, "music table shape")
    plans = []
    for i, (key, container) in enumerate(DISPLAY.items()):
        title, minimum = rows(summaries[0])[i]
        totals = {BUCKETS[label]: int(value) for label, value in rows(summaries[i+1])}
        plan = {"id": key, "key": key, "name": title, "terms": [], "minimum": int(minimum), "buckets": totals}
        for j in range(i*8, (i+1)*8):
            declared = page["tables"][j]
            table = tables[j]
            require(declared["tab"] == container and declared["table"] == j+1, "music tab mismatch")
            slots, subtotal = [], None
            special = dict(declared.get("wildcards", []))
            for pos, (line, cells) in enumerate(zip(declared["rows"], rows(table), strict=True), 1):
                n, tag, form, codes, units, marks, _ = line
                require(n == pos, "unordered table")
                if tag == "total":
                    subtotal = int(units)
                    continue
                require(tag == "code" and CODE.findall(cells[0]) == codes, "music slot drift")
                if "or_previous" in marks:
                    require(slots and codes and units is None and slots[-1]["codes"], "unmatched option")
                    slots[-1]["codes"].extend(codes)
                    slots[-1]["rows"].append(n)
                    slots[-1]["kind"] = "one_of"
                    continue
                slot = {"rows": [n], "units": int(units), "codes": codes.copy(), "kind": "single"}
                if n in special:
                    require(not codes and cells[0] in special[n], "course wildcard")
                    slot.update(kind="category", area=CATEGORIES[cells[1]], pattern=cells[0])
                slots.append(slot)
            plan["terms"].append({**heading(table), "table": j+1, "subtotal": subtotal, "items": slots})
        plans.append(plan)
    return plans


def grid_items(table, col):
    values = [(i, clean(row.xpath("./td")[col-1])) for i, row in enumerate(table.xpath(".//tr"), 1)
              if len(row.xpath("./td")) >= col]
    out = []
    for idx, (n, value) in enumerate(values):
        if not value or value == "-----":
            continue
        if value == "One of the following two courses:":
            branches = values[idx+1:idx+3]
            require([CODE.findall(v) for _, v in branches] == [["15-110"], ["15-112"]], "programming choice")
            out.append({"rows": [n]+[j for j, _ in branches], "codes": ["15-110", "15-112"],
                        "kind": "one_of", "units": None})
            continue
        if out and n in out[-1]["rows"]:
            continue
        codes = CODE.findall(value)
        if len(codes) > 1:
            require(codes == ["84-226", "84-275"] and " or " in value, "new alternative")
        slot = {"rows": [n], "units": None, "codes": codes, "kind": "one_of" if len(codes) > 1 else "single"}
        if not codes:
            slot.update(kind="category", area=CATEGORIES[value])
            if "36-" in value:
                slot["patterns"] = re.findall(r"36-[\dx]{3}", value)
        out.append(slot)
    return out


def grids(key, doc, page):
    tabs = doc.xpath('//table[contains(@class,"sc_plangrid")]')
    require(len(tabs) == len(page["plans"]) == (2 if key == "irps" else 4), "grid count")
    plans = []
    for j, (table, meta) in enumerate(zip(tabs, page["plans"], strict=True)):
        if j % 2 == 0:
            pid = "irps" if key == "irps" else f"stats_{j//2+1}"
            if key == "stats":
                require(clean(table.getprevious()) == f"Schedule {j//2+1}", "schedule title")
            plans.append({"key": key, "id": pid, "name": page["source"]["label"], "terms": []})
        for col, period in enumerate(meta["periods"], 1):
            slots = grid_items(table, col)
            # The earlier hyperlink-only extraction can omit a printed alternative.
            previous = {code for cell in period["cells"] for code in cell[4]}
            current = {code for slot in slots for code in slot["codes"]}
            require(previous <= current and current-previous <= {"84-275"}, "unexpected code-set difference")
            plans[-1]["terms"].append({"table": j+1, "column": col, "year": YEAR.index(period["year"].upper())+1,
                                       "season": period["term"].lower(), "items": slots, "stated": None,
                                       "subtotal": None})
    return plans


def anchors(raw, directory):
    from lxml import html
    facts = {}
    for k, url in {**src.ADMISSIONS, "cmist": src.CMIST, "cfa": src.CFA, "lcal": src.LCAL}.items():
        data = fetch.load(raw, url)
        node = html.fromstring(data)
        text = clean(node)
        facts[k] = {"url": url, "sha256": digest(data)}
        if k == "cmist":
            require("Prior to Summer 2023" in text and "International Relations and Politics (IRP)" in text,
                    "name change missing")
        if k == "cfa":
            require(all(v in text for v in MUSIC.values()), "music specialties")
        if k == "lcal":
            require(all(v in text for v in languages.CONTINUING.values()), "admissions language matrix")
        if k in src.ADMISSIONS:
            found = {}
            for key in (MUSIC.keys() if k == "music" else [k]):
                path, frag = directory[key]["url"].split("#")
                require(path == url, "admissions target")
                block, = node.xpath('//details[@id=$a]', a=frag)
                title, = [clean(h) for h in block.xpath('.//h2|.//h3')]
                require(title == ("Statistics and Data Science" if k == "stats" else TITLES[key]), "admission title")
                found[frag] = title
            facts[k]["anchors"] = found
    return facts


def project(raw, cache, directory):
    from lxml import html
    current = src.catalog()
    plans = []
    anchors_by_school = anchors(raw, directory)
    data = {"supporting": anchors_by_school, "catalog": {}, "historical": []}
    for k, page in current.items():
        payload = fetch.load(cache, page["url"])
        require(digest(payload) == page["sha256"], f"reassess updated {k} catalog")
        doc = html.fromstring(payload)
        data["catalog"][k] = {q: page[q] for q in ("url", "accessed", "sha256")}
        if k == "music":
            plans.extend(music(doc, page))
        elif k in ("irps", "stats"):
            plans.extend(grids(k, doc, page))
        elif k == "languages":
            data["matrix"] = languages.catalog_matrix(doc)
        elif k == "neuro":
            block, = doc.xpath('//div[@id="optionstextcontainer"]//table[last()]')
            require("At least TWO (2)" in clean(block) and "no more than 9 units at the 100-level" in clean(block),
                    "neuro block")
    data["plans"] = plans
    data["historical"] = [languages.pdf_projection(raw, k) for k in src.PDFS]
    return data
