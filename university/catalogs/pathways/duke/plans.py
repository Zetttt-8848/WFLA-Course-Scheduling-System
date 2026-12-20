"""Duke HTML term tables with separate year, term, entry cohort and source provenance."""
from __future__ import annotations

import re

from ...plans.parse import text
from ...verify import require
from .locators import URLS

YEARS = ("First Year", "Second Year", "Third Year", "Fourth Year")
CLASSES = ("First Year", "Sophomore Year", "Junior Year", "Senior Year")
SEASONS = ("fall", "spring")
REFERENCE = re.compile(r"\b(Academic Writing|Writing|[A-Z]{1,10}(?:/[A-Z]{2,8})?|Chem|Physics|Phy|Math|Bio)\s*"
                       r"(\d{2,3}(?:[A-Z]{1,3}| L\b)?(?:-\d)?)(?![\w])")
ROLES = {"elective": "elective", "design": "design", "life science": "life_science", "core class": "area_core",
         "statistics course": "stats", "abroad": "abroad", "humanities": "humanities", "advanced": "advanced",
         "concentration": "concentration", "ensemble": "ensemble", "applied lessons": "applied_lessons",
         "capstone": "capstone", "general elective": "general", "ssh/la": "ssh_la"}


def slot(value, n):
    labels = [subject.upper() + " " + number.replace(" ", "") for subject, number in REFERENCE.findall(value)]
    if value.startswith("One of CS 310"):
        labels = ["CS " + code for code in re.findall(r"\d{3}", value)]
    if value.startswith("W101/120"):
        labels = ["W 101", "W 120"]
    if value == "Writing 101/120":
        labels = ["WRITING 101", "WRITING 120"]
    lower = value.lower()
    roles = sorted({name for clue, name in ROLES.items() if clue in lower})
    out = {"line": n, "labels": labels}
    if roles:
        out["roles"] = roles
    if not value:
        out["relation"] = "empty"
    elif not labels:
        require(roles, "missing category")
        out["relation"] = "unresolved_category"
    elif "or" in lower.split() or "or," in lower or lower.startswith("one of"):
        out["relation"] = "one_of" if len(labels) > 1 else "alternative_review"
        if ", COMPSCI" in value:
            out["relation"] = "mixed_review"
    elif len(labels) > 1:
        out["relation"] = "slash_review" if "101/120" in value else "grouped"
    else:
        out["relation"] = "single"
    if "recommended" in lower:
        out["recommendation_in_row"] = True
    if "bio ap=5" in lower:
        out["ap_bio_5_option"] = "BIO 203L"
    if "ap cs credit" in lower:
        out["ap_cs_option"] = "CS 201"
        if "eap cs" in lower:
            out["ap_typo_review"] = True
    if "elective & cs elective" in lower:
        out["dual_role_review"] = True
    for season in SEASONS:
        if "[" + season + " only]" in lower:
            out["season_only"] = season
    if "before junior year" in lower:
        out["before_year"] = 3
    if "or take senior year fall" in lower:
        out["alternate_term"] = [4, "fall"]
    return out


def term(year, header, tab, row, col, entries):
    found = re.fullmatch(r"(Fall|Spring)(?: Semester| (\d{4}))?", header, re.I)
    require(found, "term header")
    items = [slot(s, j) for j, s in enumerate(entries, 1)]
    require(items, "empty term")
    return {"year": year, "season": found[1].lower(), "calendar_year": int(found[2]) if found[2] else None,
            "table": tab, "row": row, "column": col, "items": items}


def bme(roots):
    d = roots("x4")
    tables = d.xpath(".//table")
    require(len(tables) == 7, "biomedical tables")
    for index, tb in enumerate(tables, 1):
        partner = text(tb.xpath("preceding::h2[1]")[0])
        title = text(tb.xpath("preceding::h3[1]")[0])
        entry = degree = None
        if partner == "Computer Science":
            match = re.fullmatch(r"(BA|BS) in Computer Science & Matriculated (2018-2020|2021)", title)
            require(match, "CS partner cohort")
            degree, entry = match.groups()
        rows = tb.xpath(".//tr")
        require(len(rows) == 12, "BME structure")
        terms = []
        for k, label in enumerate(CLASSES):
            require(text(rows[k * 3]) == label, "BME year")
            for n, head in enumerate(rows[k * 3 + 1].xpath("./td")):
                data = rows[k * 3 + 2].xpath("./td")[n]
                terms.append(term(k + 1, text(head), index, k * 3 + 3, n + 1,
                                  [text(li) for li in data.xpath(".//li")]))
        yield {"ref": "x4", "partner": partner, "partner_degree": degree, "matriculation": entry,
               "terms": terms}


def cee(roots):
    for ref, offset, path in [("t10", 0, "environmental_water"), ("t10", 4, "structural_mechanics"),
                              ("t11", 0, None), ("t12", 0, None)]:
        d = roots(ref)
        terms = []
        for j in range(4):
            tb = d.xpath(".//table")[offset + j]
            headers = tb.xpath("preceding::h3[1]|preceding::h4[1]")
            require(text(headers[-1]) == YEARS[j], "CEE year")
            for n, heading in enumerate(tb.xpath(".//tr")[0].xpath("./th")):
                entries = [text(row.xpath("./td")[n]) for row in tb.xpath(".//tr")[1:]]
                terms.append(term(j + 1, text(heading), offset + j + 1, 2, n + 1, entries))
        obj = {"ref": ref, "track": path, "terms": terms}
        if ref == "t12":
            obj["partner"] = "Biomedical Engineering"
        else:
            require("For the Class of 2029" in text(d), "CEE class")
            obj.update(class_of=2029, calendar_conflict=terms[-1]["calendar_year"] != 2029)
        yield obj


def mech(roots):
    typical, exchange = roots("t14").xpath(".//table")
    for tab, tb, first in ((1, typical, 1), (2, exchange, 3)):
        rows = tb.xpath(".//tr")
        terms = []
        for j in range(0, len(rows), 2):
            heads = rows[j].xpath("./th")
            year = first + j // 2
            require(text(heads[0]) == YEARS[year - 1], "ME year")
            for n, col in enumerate(rows[j + 1].xpath("./td")):
                terms.append(term(year, text(heads[n + 1]), tab, j + 2, n + 1,
                                  [text(item) for item in col.xpath(".//li")]))
        yield {"ref": "t14", "track": "typical" if first == 1 else "abroad_fragment", "terms": terms}
    terms = []
    for year, tb in enumerate(roots("t15").xpath(".//table"), 1):
        require(text(tb.xpath("preceding::h4[1]")[0]) == YEARS[year - 1], "ME joint year")
        heads, values = tb.xpath(".//tr")
        for n, td in enumerate(values.xpath("./td")):
            # A double line break separates courses, single breaks may split titles.
            entries = [[]]
            if td.text:
                entries[0].append(td.text)
            for child in td:
                if child.tag == "br" and entries[-1] and child.getprevious() is not None \
                        and child.getprevious().tag == "br":
                    entries.append([])
                if child.tag not in ("br", "sup"):
                    entries[-1].append(text(child))
                if child.tail and child.tail.strip():
                    entries[-1].append(child.tail)
            terms.append(term(year, text(heads.xpath("./th")[n]), year, 2, n + 1,
                              [" ".join(parts).strip() for parts in entries if parts]))
    yield {"ref": "t15", "partner": "Biomedical Engineering", "terms": terms}


def linguistics(roots):
    tables = roots("t4").xpath(".//table")
    for index, tb in enumerate(tables[1:], 2):
        terms = []
        track = text(tb.xpath("preceding::h5[1]")[0]).removeprefix("For Students in ")
        require(track in {"Cognitive Neurolinguistics", "Sociolinguistics"}, "IDM specialization")
        rows = tb.xpath(".//tr")
        headers = rows[0].xpath("./th")
        for year, tr in enumerate(rows[1:], 1):
            columns = tr.xpath("./td")
            require(text(columns[0]) == CLASSES[year - 1], "IDM year")
            for n, data in enumerate(columns[1:], 1):
                terms.append(term(year, text(headers[n]), index, year + 1, n + 1,
                                  [text(li) for li in data.xpath(".//li")]))
        yield {"ref": "t4", "track": track, "terms": terms}


def music(roots):
    rows = roots("x33-2").xpath(".//table//tr")
    terms = []
    for j, tr in enumerate(rows[1:]):
        cells = tr.xpath("./td|./th")
        if not j % 2:
            require(text(cells[0]) == CLASSES[j // 2], "music year")
        season, value = text(cells[-1]).split(":", 1)
        terms.append(term(j // 2 + 1, season, 1, j + 2, 2, [value.strip()]))
    yield {"ref": "x33-2", "track": "performance", "terms": terms}


def build(root, ids):
    for select in (bme, cee, mech, linguistics, music):
        for p in select(root):
            ref = p["ref"]
            p["program_id"] = ids[ref]
            p["url"] = URLS[ref]
            p["scope"] = "full" if len(p["terms"]) == 8 else "partial"
            yield p
