"""Program tables and published plan grids for three different catalog layouts."""
from __future__ import annotations

from collections import Counter
import re
from urllib.parse import urljoin

from ...model import clean
from ...plans.parse import classes, columns, flags, reconcile, text
from ...requirements.leaf.grids import extract
from ...requirements.leaf.tables import EDITION, context_rows, course_table, linked, tab
from ...verify import require
from ..native import document
from .directory import CMU, INDEX, UT

CMU_NUMBER = re.compile(r"(?:\d{2}(?:/\d{2})?-\d{3}(?:/(?:\d{2}-)?\d{3})?)")
CMU_WILDCARD = re.compile(r"\b[0-9xX]{2}-[0-9xX]{3}\b")
TOTAL_HOURS = re.compile(r"Total (?:Hours? Required|Required Hours?)\s*:\s*(\d+)", re.I)


def cmu_codes(doc):
    # Supply a synthetic subject only inside the local DOM. All stored numbers use
    # the native hyphen and any original unresolved slash, including 42/86-631.
    for a in doc.xpath('//a[contains(concat(" ",normalize-space(@class)," ")," code ")]'):
        token = clean(a.get("title") or text(a))
        if CMU_NUMBER.fullmatch(token):
            a.set("title", "CMU " + token)


def numbers(codes):
    result = [c.removeprefix("CMU ") for c in codes]
    require(all(CMU_NUMBER.fullmatch(c) for c in result), "unexpected CMU identifier")
    return result


def placeholders(cell):
    return [v for v in CMU_WILDCARD.findall(text(cell)) if "x" in v.lower()]


def cmu_table(table, native):
    trs = native.xpath(".//tr")
    patterns = []
    ambiguous = set()
    for row in table["rows"]:
        i = row[0]
        row[3] = numbers(row[3])
        keys = placeholders(trs[i-1].xpath("./td")[0])
        if keys:
            patterns.append([i, keys])
        if row[1] == "code" and (keys or any("/" in code for code in row[3])):
            row[2] = "review"
            ambiguous.add(i)
    for group in table["groups"]:
        if ambiguous.intersection(group[2]):
            group[3] = False
    if patterns:
        table["wildcards"] = patterns


def cmu_grid(table, index, issues):
    """CMU prints multiple years as horizontal columns, with no per-cell unit column."""
    trs = table.xpath(".//tr")
    require("plangridyears" in classes(trs[0]) and "plangridterms" in classes(trs[1]),
            "unknown CMU plan shape")
    years = []
    for pos, th in columns(trs[0].xpath("./th")):
        require(pos == len(years) and re.fullmatch(r"(First|Second|Third|Fourth)-Year", text(th)),
                "unexpected year")
        years.extend([text(th)] * int(th.get("colspan", "1")))
    terms = [text(th) for th in trs[1].xpath("./th")]
    require(len(years) == len(terms) and set(terms) <= {"Fall", "Spring", "Summer"}, "CMU terms")
    periods = [{"year": y, "term": t, "subtotal": None, "check": "unavailable", "cells": []}
               for y, t in zip(years, terms)]
    patterns = []
    for i, tr in enumerate(trs[2:], 3):
        for j, td in columns(tr.xpath("./td")):
            if not text(td):
                continue
            require(j < len(periods) and td.get("colspan", "1") == "1", "ambiguous plan column")
            tokens, anchors = linked(td, issues)
            codes = numbers(tokens)
            keys = placeholders(td)
            if keys:
                patterns.append([i, j + 1, keys])
            mark = "uncoded" if not anchors else "review"
            if len(anchors) == len(codes) == 1 and "/" not in codes[0] and not keys:
                mark = "one"
            signs = flags([td])
            if "*" in text(td) and "footnote" not in signs:
                signs.append("footnote")
            periods[j]["cells"].append([i, j + 1, None, mark, codes, signs])
    return {"table": index, "section": tab(table), "periods": periods, "unit": None,
            "total": None, "check": "unavailable", "wildcards": patterns}


def hours(doc):
    totals = []
    for i, h in enumerate(doc.xpath("//h2"), 1):
        if match := TOTAL_HOURS.fullmatch(text(h)):
            totals.append([i, match[1]])
    return totals


def hour_checks(headers, grids):
    return [reconcile(headers[0][1], [g["total"]]) if len(headers) == 1 else "unavailable"
            for g in grids]


def parse(school, raw):
    """Emit identifiers, quantities, structural markers and official navigation labels only."""
    require(EDITION.search(raw.decode("utf-8")), "catalog edition must be reviewed")
    doc = document(raw)
    result = {}
    issues = Counter()
    if school == CMU:
        cmu_codes(doc)
        result["navigation"] = [[text(a), urljoin(INDEX[school], a.get("href"))]
                                for a in doc.xpath('//*[contains(@id,"breadcrumb")]//a[@href]')
                                if a.get("href") not in {"/", "/schools-colleges/", "/intercollegeprograms/"}]
    if school == UT:
        require("Undergraduate, 2026-2028" in text(doc), "UT undergraduate edition")
    tables = []
    for i, t in enumerate(doc.xpath('//table[@class="sc_courselist"]'), 1):
        item = course_table(t, i, issues)
        if school == CMU:
            cmu_table(item, t)
        tables.append(item)
    context = context_rows(doc, issues)
    if school == CMU:
        for block in context:
            for row in block["rows"]:
                row[2] = numbers(row[2])
        grids = [cmu_grid(t, i, issues) for i, t in enumerate(doc.xpath('//table[@class="sc_plangrid"]'), 1)]
    else:
        grids = extract(raw)
    if school == UT:
        result["required_hours"] = hours(doc)
        result["hours_checks"] = hour_checks(result["required_hours"], grids)
    return {**result, "tables": tables, "plans": grids, "context": context, "issues": dict(issues)}
