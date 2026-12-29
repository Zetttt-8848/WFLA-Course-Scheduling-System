"""Read the optional XLSX as OOXML. No spreadsheet library or network is required."""

from __future__ import annotations

import argparse
from decimal import Decimal, ROUND_HALF_UP
import json
from string import ascii_uppercase
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from . import read
from .audit import check, digest, verify


TABS = ("Sections", "Faculty", "Majors", "Core", "Sizes")


def expected(data, sources):
    def prefix(r):
        term = r["term"].replace("2021-22-visit-term-unspecified", "2021–22 visit, term unknown")
        return [sources[r["source"]]["school_id"], term]

    def refs(r, field):
        source = sources[r["source"]]
        return [source["locators"][field], source["landing_url"]]

    sections, faculty, majors, core, sizes = [], [], [], [], []
    for r in data["skills"]:
        sections.append(prefix(r) + [r["cells"], r["numeric"], r["sum_printed_sizes"],
                                     r["stated_total"], r["residual"], len(r["repeated"])] + refs(r, "skills"))
        for g in r["groups"]:
            first = prefix(r) + [g["page"], g["group"], g["table"]]
            url = sources[r["source"]]["landing_url"]
            for size in sorted(map(int, g["sizes"])):
                n = g["sizes"][str(size)]
                sizes.append(first + [size, n, n, size * n, url])
            if g["dashes"]:
                sizes.append(first + [None, g["dashes"], None, None, url])
    for r in data["faculty"]:
        for title, value in r["ranks"].items():
            flags = r["flagged_full_reduction"] or {}
            faculty.append(prefix(r) + ["Full-time roster", title, value, flags.get(title)] + refs(r, "faculty"))
    for r in data["program_faculty"]:
        faculty.append(prefix(r) + [r["meaning"], r["area"], r["faculty"], None] + refs(r, "program_faculty"))
    for r in data["adjunct"]:
        school = sources[r["source"]]["school_id"]
        if "printed_rows" in r:
            for term, n in zip(r["terms"], r["printed_rows"]):
                faculty.append([school, term, "Adjunct list", "Printed rows, including repeats", n, None]
                               + refs(r, "adjunct"))
        elif "planned" in r:
            faculty.append([school, r["terms"][0], "Planned", "Adjunct and part-time", r["planned"], None]
                           + refs(r, "adjunct"))
        else:
            faculty.append([school, "Spring 2023 to Spring 2024", "Combined report",
                            "Adjunct faculty, three terms", r["combined_as_reported"], None] + refs(r, "adjunct"))
    for r in data["majors"]:
        for program, n in r["programs"].items():
            majors.append(prefix(r) + ["Program or unit", program, None, n] + refs(r, "majors"))
            for track, value in r["tracks"].get(program, {}).items():
                majors.append(prefix(r) + ["Track", program, track, value] + refs(r, "majors"))
    for r in data["shares"]:
        if r["source"] == "uf":
            den = r["denominator"]
            share = Decimal(r["percent_tenths"]) / 1000
            nearest = (share * den).quantize(Decimal(1), rounding=ROUND_HALF_UP)
            core.append([r["term"], r["basis"], den, share, nearest,
                         "Yes" if r["compatible_if_integer"] else "No"] + refs(r, "shares"))
    return (sections, faculty, majors, core, sizes)


def audit(path):
    verify()
    data = expected(read("facts.json"), read("sources.json"))
    formulas = {}
    with ZipFile(path) as z:
        check(z.testzip() is None, "XLSX CRC")
        check(len(set(z.namelist())) == len(z.namelist()), "duplicate ZIP entries")
        for part in z.namelist():
            check(part.endswith((".xml", ".rels")) and "externalLinks" not in part, "unexpected payload")
            if part.endswith(".rels"):
                check(b'TargetMode="External"' not in z.read(part), "external file relationship")
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        sheets = wb.findall(".//{*}sheet")
        check(tuple(s.get("name") for s in sheets) == TABS
              and all(s.get("state", "visible") == "visible" for s in sheets), "sheet list")
        strings = ["".join(v.itertext()) for v in ET.fromstring(z.read("xl/sharedStrings.xml"))]
        for i, (tab, rows) in enumerate(zip(TABS, data), 1):
            sh = ET.fromstring(z.read(f"xl/worksheets/sheet{i}.xml"))
            table = ET.fromstring(z.read(f"xl/tables/table{i}.xml"))
            width = len(rows[0])
            desired = f"A5:{ascii_uppercase[width - 1]}{len(rows) + 5}"
            check(table.get("ref") == desired and table.find("{*}autoFilter").get("ref") == desired,
                  tab + " filter")
            if len(rows) > 18:
                pane = sh.find(".//{*}pane")
                check(pane is not None and pane.get("ySplit") == "5" and pane.get("state") == "frozen",
                      tab + " header")
            check(all(row.get("hidden", "0") == "0" for row in sh.iter()), "hidden content")
            check(sh.find(".//{*}sheetView").get("showGridLines") == "0", "gridlines")
            expected_cells = {ascii_uppercase[j] + str(n): v
                              for n, row in enumerate(rows, 6) for j, v in enumerate(row)}
            seen = set()
            for c in sh.iterfind(".//{*}c"):
                addr, value, kind = c.get("r"), c.findtext("{*}v"), c.get("t", "n")
                check(kind in ("n", "s", "str"), "unexpected or error cell")
                check(addr not in seen, "duplicate cell")
                seen.add(addr)
                formula = c.findtext("{*}f")
                if formula is not None:
                    formulas[f"{tab}!{addr}"] = formula
                if value is not None and kind == "s":
                    value = strings[int(value)]
                elif value is not None and kind == "n":
                    value = Decimal(value)
                if int(addr[1:]) < 6:
                    continue
                check(addr in expected_cells and value == expected_cells.pop(addr), f"{tab}!{addr} value")
            check(all(v is None for v in expected_cells.values()), tab + " missing cell")
    check(digest(formulas) == "1e16d862f359b3c3a723482b0392438261d56445254ac04017f320ca0c834652",
          "formulas changed")
    return dict(tables=len(data), rows=sum(map(len, data)), formulas=len(formulas))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xlsx")
    print(json.dumps(audit(parser.parse_args().xlsx)))
