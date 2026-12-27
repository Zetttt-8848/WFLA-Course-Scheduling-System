"""Bind the frozen review to the Artifact Tool layout and verify the released workbook.

The JS design owns the sheets, layout, formulas, filter tables and styles. The
offline binding step supplies native URL relationships and replays the approved
values without a second JS runtime. No website is consulted during this step.
"""

from __future__ import annotations

import argparse
from datetime import datetime
from io import BytesIO
from pathlib import Path
import string
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from .atlas import AREAS, HERE, build, verify

RELEASE = HERE / "campus-atlas.xlsx"
X = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
P = "{http://schemas.openxmlformats.org/package/2006/relationships}"
NAMES = ("Campuses", "Sources", "Observations")
TABLES = ("A6:M47", "A1:G203", "A1:L204")
PANES = ("B7", "B2", "C2")
HEADERS = (
    ("Institution", "School key", "URLs", "Notes", *AREAS, "Location", "学校", "UNITID",
     "Fall 2026 calendar scope"),
    ("School key", "Areas", "Page or section", "Source key", "Notes", "Reviewed", "Original URL"),
    ("School key", "Area", "Observation 原页观察", "Scope 适用范围", "Section or table",
     "Unverified detail 待核条件", "Source category", "Reviewed", "Source key", "Recorded page title",
     "Edition note", "Review method"),
)


def require(condition, why):
    if not condition:
        raise ValueError(why)


def expected(report):
    """Independent values and formula text for every populated position."""
    verify(report)
    day = datetime.fromisoformat(report["checked"])
    schools, sources, notes = (report[k] for k in ("campuses", "sources", "observations"))
    rows = [{}, {}, {}]
    formulas = [{}, {}, {}]
    links = [{}, {}, {}]

    def row(tab, j, values):
        for col, value in zip(string.ascii_uppercase, values):
            if value is not None:
                rows[tab][f"{col}{j}"] = value

    for tab, header in enumerate(HEADERS):
        row(tab, 6 if tab == 0 else 1, header)
    row(0, 2, ("University scheduling sources", day))
    row(0, 3, ("Counts refer to this review. A zero under Measures means no extra registration "
               "study was included for that school.",))
    row(0, 4, ("Course requests and resources remain unlinked. Campus-wide feasibility is unknown. "
               "Select a source key on Observations to open the university page.",))
    row(0, 5, ("Institutions in this review", len(schools), len(sources), len(notes),
               *(sum(n["area"] == a for n in notes) for a in AREAS)))
    formulas[0]["B5"] = "=COUNTA(B7:B47)"
    for col in "CDEFGHI":
        formulas[0][f"{col}5"] = f"=SUM({col}7:{col}47)"
    for j, school in enumerate(schools, 7):
        row(0, j, (school["name"], school["school_id"], school["sources"], school["notes"],
                   *(school["counts"][a] for a in AREAS), f"{school['city']}, {school['state']}",
                   school["cn"], school["unitid"], school["term_scope"]))
        formulas[0][f"C{j}"] = f"=COUNTIFS('Sources'!$A$2:$A$203,$B{j})"
        ref = f"'Observations'!$A$2:$A$204,$B{j}"
        formulas[0][f"D{j}"] = f"=COUNTIFS({ref})"
        for col in "EFGHI":
            formulas[0][f"{col}{j}"] = f"=COUNTIFS({ref},'Observations'!$B$2:$B$204,{col}$6)"
    for j, page in enumerate(sources, 2):
        row(1, j, (page["school_id"], ", ".join(page["areas"]), page["label"], page["source_id"],
                   len(page["areas"]), day, page["url"]))
        formulas[1][f"E{j}"] = f"=COUNTIFS('Observations'!$I$2:$I$204,D{j})"
        links[1][f"G{j}"] = page["url"]
    for j, note in enumerate(notes, 2):
        row(2, j, (note["school_id"], note["area"], note["finding"], note["scope"], note["locator"],
                   note["follow_up"], note["tag"], day, note["source_id"], note["page_title"],
                   note["as_of"], note["method"]))
        links[2][f"I{j}"] = note["url"]
    return rows, formulas, links


def _members(payload):
    with ZipFile(BytesIO(payload)) as z:
        manifest = {"xl/workbook.xml", "xl/styles.xml", "xl/theme/theme1.xml", "xl/sharedStrings.xml",
                    "_rels/.rels", "xl/_rels/workbook.xml.rels", "[Content_Types].xml"}
        for n in range(1, 4):
            manifest.update((f"xl/worksheets/sheet{n}.xml", f"xl/worksheets/_rels/sheet{n}.xml.rels",
                             f"xl/tables/table{n}.xml"))
        require(len(z.namelist()) == len(manifest) and set(z.namelist()) == manifest,
                "Unexpected XLSX component or duplicate archive entry")
        return {name: z.read(name) for name in manifest}


def audit(payload, report, *, design=False):
    """Read with a separate Excel parser, including cached results and native external links."""
    from openpyxl import load_workbook

    files = _members(payload)
    rows, formulas, links = expected(report)
    book = load_workbook(BytesIO(payload))
    values = load_workbook(BytesIO(payload), data_only=True)
    require(tuple(book.sheetnames) == NAMES and not book.defined_names, "Sheet or name mismatch")
    for i, sheet in enumerate(book):
        require(sheet.freeze_panes == PANES[i] and sheet.sheet_state == "visible"
                and sheet.sheet_view.showGridLines is False, f"Unexpected sheet view, {sheet.title}")
        require([t.ref for t in sheet.tables.values()] == [TABLES[i]], "Filter table range changed")
        require(not sheet.merged_cells and not any(r.hidden for r in sheet.row_dimensions.values())
                and not any(c.hidden for c in sheet.column_dimensions.values()), "Hidden or merged records")
        found, found_formulas, found_links = {}, {}, {}
        for cells in sheet.rows:
            for cell in cells:
                addr = cell.coordinate
                require(cell.data_type != "e" and cell.comment is None, f"Error or note in {sheet.title}!{addr}")
                if cell.data_type == "f":
                    found_formulas[addr] = cell.value
                if cell.hyperlink:
                    found_links[addr] = cell.hyperlink.target
                if cell.value is not None:
                    found[addr] = values[sheet.title][addr].value
                if isinstance(rows[i].get(addr), datetime):
                    require(cell.is_date and cell.number_format == "yyyy-mm-dd", "Date format changed")
        for actual, target, label in ((found, rows[i], "values"), (found_formulas, formulas[i], "formulas"),
                                      (found_links, {} if design else links[i], "links")):
            if actual != target:
                cells = sorted(k for k in actual.keys() | target.keys() if actual.get(k) != target.get(k))
                raise ValueError(f"Unexpected {label} on {sheet.title} at {cells[:3]}")
    external = []
    for path, content in files.items():
        if path.endswith(".rels"):
            for rel in ET.fromstring(content):
                if rel.get("TargetMode") == "External":
                    require(rel.get("Type") == R + "/hyperlink", "Only native hyperlinks may be external")
                    external.append(rel.get("Target"))
    require(sorted(external) == ([] if design else sorted(v for group in links for v in group.values())),
            "Unaccounted external target")
    return {"cells": sum(map(len, rows)), "formulas": sum(map(len, formulas)),
            "links": len(external), "distinct_urls": len(set(external))}


def _annotate(sheet, rels, links):
    """The JS export has no native deep-link setter. Keep both the URL and the readable source key."""
    current = sheet.find(X + "hyperlinks")
    if current is not None:
        sheet.remove(current)
    for child in list(rels):
        if child.get("Type") == R + "/hyperlink":
            rels.remove(child)
    if links:
        group = ET.Element(X + "hyperlinks")
        margin = sheet.find(X + "pageMargins")
        sheet.insert(list(sheet).index(margin), group)
        for ref, target in links.items():
            rid = "Source" + ref
            ET.SubElement(group, X + "hyperlink", {"ref": ref, "{" + R + "}id": rid})
            ET.SubElement(rels, P + "Relationship", Id=rid, Type=R + "/hyperlink",
                          TargetMode="External", Target=target)


def replay(template, report, *, design=False):
    """Rebind every exported value, including formula caches. Preserve the JS-authored layout."""
    audit(template, report, design=design)
    files = _members(template)
    rows, _, links = expected(report)
    for i in range(3):
        page = f"xl/worksheets/sheet{i + 1}.xml"
        rel = f"xl/worksheets/_rels/sheet{i + 1}.xml.rels"
        sheet, rels = (ET.fromstring(files[path]) for path in (page, rel))
        _annotate(sheet, rels, links[i])
        for c in sheet.iter(X + "c"):
            addr = c.get("r")
            value = c.find(X + "v")
            if value is not None:
                c.remove(value)
            if addr in rows[i]:
                raw = rows[i][addr]
                text = raw.isoformat(timespec="milliseconds") + "Z" if isinstance(raw, datetime) else str(raw)
                ET.SubElement(c, X + "v").text = text
        for path, xml in ((page, sheet), (rel, rels)):
            files[path] = ET.tostring(xml, encoding="utf-8", xml_declaration=True)
    output = BytesIO()
    with ZipFile(output, "w") as z:
        for name, content in sorted(files.items()):
            z.writestr(ZipInfo(name, date_time=(2026, 12, 27, 0, 0, 0)), content, compress_type=ZIP_DEFLATED)
    artifact = output.getvalue()
    audit(artifact, report)
    return artifact


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--template", type=Path, default=RELEASE)
    cli.add_argument("--design", action="store_true", help="Input is the unlinked JS design export")
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    report = build()
    raw = args.template.read_bytes()
    if args.output:
        require(args.template.resolve() != args.output.resolve(), "Preserve the input template")
        raw = replay(raw, report, design=args.design)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(raw)
    print(audit(raw, report, design=args.design and not args.output))


if __name__ == "__main__":
    main()
