"""Check the published workbook, including negative fixtures with intact cached values."""
from io import BytesIO
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

import pytest

from .workbook import RELEASE, X, _parts, audit, bind, expected


def test_published_book_and_offline_replay():
    released = RELEASE.read_bytes()
    assert audit(released) == {
        "sheets": 10, "filters": 10, "rows": 1624, "cells": 23413,
        "formulas": 1625, "links": 1624, "urls": 504,
    }
    assert audit(bind(released)) == audit(released)


def test_two_cse_and_psych_links_and_missing_values():
    cells, _, urls = expected()
    # Duplicate abbreviations can be distinct directory units on the same date.
    for name in ("CSE", "Psych"):
        refs = [p for p, v in cells[1].items() if p[0] == "C" and v == name and cells[1]["A"+p[1:]] == "2014-05-02"]
        assert len(refs) == len({urls[1][p] for p in refs}) == 2
    assert cells[4]["M5"] == cells[4]["N5"] == 0
    assert "M11" not in cells[4] and all(f"N{j}" not in cells[4] for j in range(377, 501))
    assert cells[6]["M8"] == 30_020
    assert [sum(cells[8][c+str(n)] for n in range(5, 10)) for c in "GHI"] == [156, 36, 90]


def tamper(which):
    parts = _parts(RELEASE.read_bytes())
    number = {"count": 1, "formula": 9, "blank": 5, "repeat": 3, "caption": 8,
              "url": 2, "filter": 7, "hidden": 2}[which]
    name = f"xl/worksheets/sheet{number}.xml"
    if which == "url":
        name = f"xl/worksheets/_rels/sheet{number}.xml.rels"
    if which == "filter":
        name = f"xl/tables/table{number}.xml"
    root = ET.fromstring(parts[name])
    if which == "url":
        a, b = list(root)[1:3]
        a.attrib["Target"], b.attrib["Target"] = b.attrib["Target"], a.attrib["Target"]
    elif which == "filter":
        root.find(X+"autoFilter").set("ref", "A4:M7")
    elif which == "hidden":
        root.find(f"{X}sheetData/{X}row[@r='5']").set("hidden", "1")
    elif which == "repeat":
        row = root.find(f"{X}sheetData/{X}row[@r='6']")
        row.append(row[0])
    else:
        ref = {"count": "B5", "formula": "I6", "blank": "M11", "caption": "A1"}[which]
        c = root.find(f".//{X}c[@r='{ref}']")
        if which == "formula":
            c.find(X+"f").text = "40"
        elif which == "blank":
            ET.SubElement(c, X+"v").text = "0"
        else:
            c.find(X+"v").text = "10721" if which == "count" else "Changed"
    parts[name] = ET.tostring(root)
    file = BytesIO()
    with ZipFile(file, "w", compression=ZIP_DEFLATED) as out:
        for part, data in parts.items():
            out.writestr(part, data)
    return file.getvalue()


@pytest.mark.parametrize("which,reason", [
    ("formula", "Different expressions"), ("blank", "Different content"),
    ("caption", "Changed guide"), ("url", "Different sources"),
    ("repeat", "repeated cell"), ("filter", "Unfiltered table"),
    ("hidden", "Hidden record"), ("count", "Different content"),
])
def test_refuse_modified_sheet(which, reason):
    with pytest.raises(ValueError, match=reason):
        audit(tamper(which))
