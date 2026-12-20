"""Extract visible requirement predicates and curriculum examples on selected Berkeley catalog pages."""
from __future__ import annotations

import re
from urllib.parse import urljoin

from ...plans.parse import columns, text
from ...requirements.leaf.tables import tags
from ...verify import require
from ..native import document
from .maps import CATALOG, tokens

STAGE = re.compile(r"(?:Freshman|Sophomore|Junior|Senior|(?:First|Second|Third|Fourth) Year)", re.I)
QUANTITY = re.compile(r"Complete at least (\d+) (of the following courses|courses in the following course sets):")
EXACT = {
    "Complete ALL of the following Requirement Sets:": "all_sets",
    "Complete ALL of the following Courses:": "all_courses",
    "Complete ANY of the following Courses:": "any_courses",
}


def overview(raw, code):
    url = CATALOG + code
    doc = document(raw)
    heads = doc.xpath("//h1")
    require(len(heads) == 2 and text(heads[0]) == "UC Berkeley", "unknown catalog layout")
    degree = next(text(h.getparent()).removeprefix("Program Type ") for h in doc.xpath("//h3")
                  if text(h) == "Program Type")
    require(degree in {"Bachelor of Arts", "Bachelor of Science"}, "non-bachelor program")
    links = {text(a): urljoin(url, a.get("href")) for a in doc.xpath('//a[starts-with(@href,"/programs/")]')
             if text(a) in {"Requirements", "Plan of Study"}}
    require("Requirements" in links and all(u.startswith(url + "/") for u in links.values()), "catalog link")
    return {"label": text(heads[1]), "degree": degree, "code": code, "links": links}


def condition(raw):
    if not raw:
        return None
    if raw in EXACT:
        return [EXACT[raw], None]
    if m := QUANTITY.fullmatch(raw):
        return ["min_courses" if m[2].startswith("of") else "min_courses_in_sets", int(m[1])]
    if m := re.fullmatch(r"Earn at least (\d+) credits from the following:", raw):
        return ["min_credits", int(m[1])]
    return ["review", None]


def requirements(raw):
    doc = document(raw)
    blocks = []
    for i, block in enumerate(doc.xpath('//section[contains(@class,"req-block")]'), 1):
        title = text(block.xpath('.//*[@class="req-block__heading"]')[0])
        require(0 < len(title) < 105, "review block title")
        items = []
        for j, rule in enumerate(block.xpath('.//*[@class="req-rule"]'), 1):
            label = text(rule.xpath('.//*[@class="req-rule__name"]')[0])
            condition_node = rule.xpath('.//*[@class="req-rule__condition"]')
            require(len(condition_node) == 1, "check nested policy")
            selector = condition(text(condition_node[0]))
            names = label if 0 < len(label) <= 64 and not label.endswith(".") else None
            slots = rule.xpath('.//*[@class="req-courses"]')
            require(all(not text(n) for n in slots), "course list markup changed")
            items.append([j, names, selector, len(slots), tags(label)])
        blocks.append({"block": i, "title": title, "rules": items})
    require(sum(len(b["rules"]) for b in blocks) == len(doc.xpath('//*[@class="req-rule"]')),
            "orphan requirement row")
    return blocks


def interval(raw):
    if not raw:
        return None
    match = re.fullmatch(r"(\d+)(?:\s*[-–]\s*(\d+))?", raw)
    return [int(match[1]), int(match[2] or match[1])] if match else None


def checksum(total, values):
    target = interval(total)
    pieces = [interval(v) for v in values]
    if not target or not pieces or not all(pieces):
        return "unavailable"
    return "equal" if [sum(x[i] for x in pieces) for i in (0, 1)] == target else "difference"


def plan(table, i, code):
    rows = table.xpath(".//tr")
    years = []
    stages = []
    total = None
    periods = []
    # The CS form prints an additional leading empty body column but no leading term header.
    offset = int(code == "A5201U")
    for n, row in enumerate(rows, 1):
        raw = text(row)
        if not raw:
            continue
        if STAGE.fullmatch(raw):
            years.append(raw)
            periods = []
            continue
        if raw.startswith("Fall Units"):
            terms = [text(c) for c in row if text(c)]
            require(terms in (["Fall", "Units", "Spring", "Units"],
                              ["Fall", "Units", "Spring", "Units", "Summer", "Units"]), "new header")
            require(years and not periods, "missing stage")
            periods = [{"year": years[-1], "term": t, "header": n, "cells": [], "subtotal": None}
                       for t in terms[::2]]
            stages.extend(periods)
            continue
        if raw.startswith("Total Units:"):
            total = raw.removeprefix("Total Units:").strip()
            continue
        require(periods and not total, "unexpected body row")
        cells = dict(columns(row.xpath("./td|./th")))
        if re.fullmatch(r"[\d\s.\-–]+", raw):
            for j, p in enumerate(periods):
                p["subtotal"] = text(cells.get(2*j+1)) or None
            continue
        require(not offset or not text(cells.get(0)), "CS alignment changed")
        for j, p in enumerate(periods):
            col = 2*j + offset
            label = text(cells.get(col))
            qty = text(cells.get(col + 1)) or None
            require(not qty or label, "unmatched units")
            require(not qty or interval(qty), "inspect unit cell format")
            if not label:
                continue
            flags = tags(label)
            if label.lower() == "or":
                flags.append("or_delimiter")
            if "[" in label:
                flags.append("brackets")
            p["cells"].append([n, col+1, qty, tokens(label), flags])
    require(stages, "missing plan periods")
    prev = table.getprevious()
    hint = bool(prev is not None and isinstance(prev.tag, str) and "transfer" in text(prev).lower())
    return {"table": i, "periods": stages, "total": total, "preceding_transfer_marker": hint,
            "check": checksum(total, [p["subtotal"] for p in stages])}


def plans(raw, code):
    return [plan(t, i, code) for i, t in enumerate(document(raw).xpath("//table"), 1)]
