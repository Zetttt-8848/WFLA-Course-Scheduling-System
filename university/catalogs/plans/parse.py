"""Read published CourseLeaf plan grids, preserving native year and term labels.

Only public course-code links, credit values, table positions and short structural
labels leave the parser. Alternative markers are observations, never authorization
to substitute a course. No course prose, instructor or student data are retained.
"""
from __future__ import annotations

from collections import Counter
from decimal import Decimal, InvalidOperation
import re

from ..model import clean

LABEL = re.compile(r"[A-Z0-9][A-Z0-9 &./_+\-']{0,43}\s+[A-Z]*\d[A-Z0-9.:/\-]*", re.I)
YEAR = re.compile(r"\b(?:year|freshm[ae]n|sophomore|junior|senior)\b", re.I)
TERM = re.compile(r"\b(?:fall|winter|spring|summer|semester|term|quarter|autumn)\b", re.I)


def text(tag):
    return clean(" ".join(tag.itertext())) if tag is not None else ""


def classes(tag):
    return set(tag.get("class", "").split())


def value(tag):
    """Retain ranges or variable credits without inventing a scalar credit value."""
    raw = text(tag)
    if not raw:
        return None
    if re.fullmatch(r"[\d.½¼¾,\-–— +/]+", raw):
        return raw
    return "variable" if re.search("var|TBD", raw, re.I) else "unparsed"


def location(tag, class_name):
    return class_name in classes(tag)


def course_cell(node):
    anchors = [x for x in node.iter("a") if "code" in classes(x)]
    labels = [clean(x.get("title") or text(x)) for x in anchors]
    codes = [s for s in labels if LABEL.fullmatch(s)]
    words = text(node)
    if len(codes) != len(labels):
        relation = "review"
    elif not codes:
        relation = "uncoded"
    elif len(codes) == 1:
        relation = "one"
    else:
        # Avoid counting the '&' in a subject such as I&C SCI as a conjunction.
        residue = words
        for anchor in anchors:
            residue = residue.replace(text(anchor), " ", 1)
        has_or = bool(re.search(r"\bor\b", residue, re.I))
        has_and = bool(re.search(r"\band\b|&", residue, re.I))
        if has_or and not has_and:
            relation = "or_marker"
        elif has_and and not has_or:
            relation = "and_marker"
        else:
            relation = "review"
    return [relation, codes]


def flags(cells):
    """Observable markers are context. No program requirement is inferred from them."""
    words = " ".join(text(t) for t in cells)
    signs = []
    if any(t.xpath(".//sup") for t in cells):
        signs.append("footnote")
    for key, pattern in (("optional", r"\b(?:optional|recommended,? but not required)\b"),
                         ("recommended", r"\brecommended\b"),
                         ("elective", r"\belectives?\b"),
                         ("general", r"\b(?:general education|gen ed|general ed)\b"),
                         ("choice", r"\b(?:select|choose|or|one of)\b")):
        if re.search(pattern, words, re.I):
            signs.append(key)
    return signs


def reconcile(printed, credits, optional=()):
    """Check only explicitly numeric totals without substituting zero for a blank."""
    try:
        expected = Decimal(printed)
        parts = [Decimal(x) for x in credits]
    except (TypeError, InvalidOperation):
        return "unavailable"
    if not parts:
        return "unavailable"
    if sum(parts) == expected:
        return "equal"
    if optional and sum(v for i, v in enumerate(parts) if i not in optional) == expected:
        return "equal_without_optional"
    return "difference"


def columns(nodes):
    start = 0
    for node in nodes:
        yield start, node
        start += int(node.get("colspan", "1"))


def plan_grid(table, index, section, *, illinois=False):
    """Use one-based HTML row indices, with term columns located by colspan."""
    year = term = None
    spans = []
    buckets = []
    issues = Counter()
    unit = None
    total = None

    def new_period(label):
        block = {"year": year, "term": label, "subtotal": None, "cells": []}
        buckets.append(block)
        return block

    if illinois:
        h3 = table.xpath("preceding::h3[1]")
        year = text(h3[0]) if h3 and YEAR.search(text(h3[0])) else None
        caption = table.find("caption")
        term = text(caption) if caption is not None and TERM.search(text(caption)) else None
        spans = [(0, new_period(term))]
    for row_number, row in enumerate(table.xpath(".//tr"), 1):
        tags = classes(row)
        header = row.xpath("./th")
        cells = row.xpath("./td")
        if header:
            for th in header:
                if "hourscol" in classes(th) and text(th):
                    unit = text(th)
        if "plangridyear" in tags:
            label = text(header[0]) if header else ""
            # Some bulletins call an ordinal semester a 'year' in HTML.
            if TERM.search(label) and not YEAR.search(label):
                year, term = None, label
                spans = [(0, new_period(term))]
            else:
                year = label or None
                term = None
                spans = []
            continue
        if "plangridterm" in tags:
            spans = [(pos, new_period(text(th) or None)) for pos, th in columns(header)
                     if "hourscol" not in classes(th)]
            continue
        if "plangridtotal" in tags:
            if cells and location(cells[-1], "hourscol"):
                total = value(cells[-1])
            else:
                match = re.search(r"(?:Hours|Credits|Units)\s+([\d.\-–]+)$", text(row), re.I)
                total = match[1] if match else None
            continue
        if not cells:
            continue
        if not spans:
            spans = [(0, new_period(term))]
        if "plangridsum" in tags:
            for pos, cell in columns(cells):
                if location(cell, "hourscol"):
                    bucket = next(b for start, b in reversed(spans) if start <= pos)
                    bucket["subtotal"] = value(cell)
            continue
        for i, (pos, cell) in enumerate(columns(cells)):
            if not location(cell, "codecol") or not text(cell):
                continue
            if {"areaheader", "areasubheader"} & classes(cell):
                if cell.xpath(".//a"):
                    issues["label_with_link"] += 1
                continue
            candidates = [b for start, b in spans if start <= pos]
            if not candidates:
                issues["column_without_term"] += 1
                continue
            block = candidates[-1]
            if not (block["year"] or block["term"]):
                issues["unlabeled_period"] += 1
            credit = None
            local = [cell]
            for sibling in cells[i + 1:]:
                if "codecol" in classes(sibling):
                    break
                if "hourscol" in classes(sibling):
                    credit = value(sibling)
                    break
                local.append(sibling)
            if credit == "unparsed":
                issues["unparsed_credit"] += 1
            relation, codes = course_cell(cell)
            block["cells"].append([row_number, pos + 1, credit, relation, codes, flags(local)])
    result = {
        "section": section, "table": index, "unit": unit, "total": total,
        "periods": [x for x in buckets if x["cells"]], "issues": dict(issues),
    }
    for b in result["periods"]:
        optional = [i for i, cell in enumerate(b["cells"]) if "optional" in cell[5]]
        b["check"] = reconcile(b["subtotal"], [cell[2] for cell in b["cells"]], optional)
    result["check"] = reconcile(total, [b["subtotal"] for b in result["periods"]])
    return result


def parse(raw, school):
    from lxml import html
    tree = html.fromstring(raw.decode("utf-8"))
    tables = tree.xpath('//table[contains(concat(" ",normalize-space(@class)," ")," sc_plangrid ")]')
    result = []
    for index, table in enumerate(tables, 1):
        container = next((a.get("id") for a in table.iterancestors()
                          if a.get("id", "").endswith("textcontainer")), None)
        result.append(plan_grid(table, index, container, illinois=school == "illinois.edu"))
    return result
