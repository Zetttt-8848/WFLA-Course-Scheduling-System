"""Reconstruct the Irvine workbook cells and bind only reviewed UCI sources.

The Javascript exporter produces all values, formulas and cached answers. This
checker needs only the Python runtime and the project's reviewed aggregates.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from string import ascii_uppercase as COL
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from ..atlas_book import R, X, _annotate, require
from .archive import load
from .source import HERE, PAGES

RELEASE = HERE / "irvine.xlsx"
NAMES = "Quarter Subjects Units Types Queues Rules Links Changes Reserve Sources".split()
VIEWS = "B5 D5 C5 C5 D5 D5 B5 C5 B5 B5".split()
ENDS = "L8 O500 L72 J44 P500 N500 M8 P7 I9 E16".split()
# Hand-reviewed titles, column labels and explanatory prose on Sources.
GUIDE = "499811998b7fd08a591b6b9ed1cd0d72b0d2eedcfe8258edcddeee7442ab540e"
FIELDS = "codes lower upper recreation other own requests below tba_any"
RID = "{" + R + "}id"


def take(d, fields):
    return [d[key] for key in fields.split()]


def expected():
    """Compute every data cell, arithmetic result and its source independently."""
    study = load()
    dates = study["archive"]
    cells, formulas, urls = ([{} for _ in NAMES] for _ in range(3))

    def emit(i, n, values, url, col="A"):
        require(len(values) == COL.index(ENDS[i][0])+1, "Unexpected field count")
        for key, v in zip(COL, values):
            ref = f"{key}{n}"
            if isinstance(v, tuple):
                formulas[i][ref], v = v
            if v is not None:
                require(ref not in cells[i], f"Duplicate {NAMES[i]} {ref}")
                cells[i][ref] = v
        urls[i][f"{col}{n}"] = url

    subject, unit, kind = 5, 5, 5
    for n, obs in enumerate(dates, 5):
        date, index = obs["date"], obs["directory"]
        overall = obs["total"]
        rolls = []
        for col, measure in zip("FGHOIJKLMN", "codes lower upper ug recreation other own requests below tba_any".split(),
                                strict=True):
            tally = sum(r[measure] for r in obs["by_page"])
            require(tally == overall[measure], "Subject-level difference")
            rolls.append((f"=SUMIF('Subjects'!$A$5:$A$500,$A{n},'Subjects'!${col}$5:${col}$500)", tally))
        delta = overall["codes"] - sum(take(overall, "ug recreation other"))
        require(delta == 0, "Quarter reconciliation")
        emit(0, n, [date, *rolls, (f"=B{n}-E{n}-F{n}-G{n}", delta)], index)

        for p, r in zip(PAGES, obs["by_page"], strict=True):
            j = subject
            url = index + p.stem + ".html"
            key = [date, p.ordinal, p.abbreviation]
            require(r["lower"] + r["upper"] == r["ug"], "UG reconciliation")
            emit(1, j, [*key, p.subject, p.unit, *take(r, FIELDS), (f"=G{j}+H{j}", r["ug"])], url, "C")
            statuses = r["ug"] - sum(take(r, "open full waiting new_only"))
            queues = r["ug"] - sum(take(r, "queue_visible queue_off queue_na"))
            require(statuses == queues == 0, "Visibility reconciliation")
            emit(4, j, [*key, *take(r, "ug open full waiting new_only queue_visible queue_nonzero"
                                      " queue_off queue_na wl_sum nor_sum"),
                        (f"=D{j}-SUM(E{j}:H{j})", statuses), (f"=D{j}-I{j}-K{j}-L{j}", queues)], url, "C")
            emit(5, j, [*key, *take(r, "ug marked grades grad_rule major permission prerequisite shared"
                                      " max_zero max_999 own_above_max")], url, "C")
            subject += 1

        for label, r in obs["by_unit"].items():
            total = sum(data["ug"] for data, p in zip(obs["by_page"], PAGES, strict=True) if p.unit == label)
            require(total == r["lower"] + r["upper"], "Unit reconciliation")
            emit(2, unit, [date, label, *take(r, FIELDS), (f"=D{unit}+E{unit}", total)], index)
            unit += 1
        for label, r in obs["by_type"].items():
            emit(3, kind, [date, label, *take(r, "ug zero_units own requests below shared marked tba_any")], index)
            kind += 1

        groups = obs["links"]["undergraduate"]
        flags = groups["declared_flags"]
        difference = groups["aligned_repeated_sum"] - groups["aligned_once_sum"]
        emit(6, n, [date, overall["shared"], *take(groups, "ug_incoming_only closed across_units missing_references"),
                    *(flags.get(k, 0) for k in ("peer_mismatch", "different_cap", "enrollment_residual")),
                    *take(groups, "aligned_max aligned_repeated_sum aligned_once_sum"),
                    (f"=K{n}-L{n}", difference)], index)

    pairs = zip(dates[:-1], dates[1:], study["changes"], strict=True)
    for n, (a, b, v) in enumerate(pairs, 5):
        keep = v["stable"] + v["reassigned"]
        left = a["total"]["ug"] - keep - v["earlier_only"]
        right = b["total"]["ug"] - keep - v["later_only"]
        require(left == right == 0, "Interval reconciliation")
        emit(7, n, [a["date"], b["date"], *take(v, "earlier_codes later_codes stable earlier_only later_only"
            " reassigned clock room clock_or_room cap restrictions requests_down"),
            (f"=C{n}-E{n}-F{n}-H{n}", left), (f"=D{n}-E{n}-G{n}-H{n}", right)], b["directory"], "B")

    feb = study["reservations"]["february"]
    model = study["reservations"]["model"]
    require(feb["max_histogram"] == {"20": 12} and feb["held_each"] == 10, "Reserve example changed")
    sums = [0, 0, 0]
    for n, (status, used, count) in enumerate(feb["by_status_enrollment"], 5):
        # For each possible number of incoming students already enrolled,
        # count ordinary positions under this example's reserve assumption.
        counts = [0 if status == "NewOnly" else min(20-used, max(0, 10-(used-new))) * count
                  for new in range(used+1)]
        gap = (20-used) * count
        emit(8, n, [dates[2]["date"], status, used, count, 20, 10, (f"=(E{n}-C{n})*D{n}", gap),
            (f'=IF(B{n}="NewOnly",0,MAX(0,E{n}-C{n}-F{n})*D{n})', min(counts)),
            (f'=IF(B{n}="NewOnly",0,MIN(E{n}-C{n},E{n}-F{n})*D{n})', max(counts))],
            dates[2]["directory"] + "Uni_Stu_08.html")
        sums = [s + v for s, v in zip(sums, (gap, min(counts), max(counts)), strict=True)]
    require(sums == [feb["max_sum"] - feb["enrollments"], model["continuing_min"], model["continuing_max"]],
            "Reserve limits")
    refs = [*take(study["sources"], "master numbering glossary calendar"), *(d["directory"] for d in dates),
            dates[3]["directory"] + "CampRec_85.html", dates[2]["directory"] + "CBEMS_77.html",
            dates[2]["directory"] + "Uni_Stu_08.html", dates[3]["directory"] + "Uni_Stu_08.html"]
    for n, link in enumerate(refs, 5):
        urls[9][f"E{n}"] = cells[9][f"E{n}"] = link
    return cells, formulas, urls


def _parts(binary):
    members = {"xl/workbook.xml", "xl/styles.xml", "xl/theme/theme1.xml", "xl/sharedStrings.xml",
               "_rels/.rels", "xl/_rels/workbook.xml.rels", "[Content_Types].xml"}
    for i in range(1, len(NAMES)+1):
        members.update((f"xl/worksheets/sheet{i}.xml", f"xl/worksheets/_rels/sheet{i}.xml.rels",
                        f"xl/tables/table{i}.xml"))
    with ZipFile(BytesIO(binary)) as book:
        require(sorted(book.namelist()) == sorted(members), "Unexpected or duplicate file")
        return {k: book.read(k) for k in sorted(members)}


def _read_cells(sheet, i):
    fixed, data, formulas = {}, {}, {}
    seen = set()
    for row in sheet.find(X + "sheetData"):
        for cell in row:
            p = cell.get("r")
            require(p not in seen and re.fullmatch("[A-Z]" + row.get("r"), p), "Changed or repeated cell")
            seen.add(p)
            require(all(x.tag in {X+"f", X+"v"} for x in cell)
                    and len({x.tag for x in cell}) == len(cell), "Unexpected cell body")
            form = cell.find(X+"f")
            if form is not None:
                require(not form.attrib and form.text, "Invalid formula")
                formulas[p] = "=" + form.text
            value = cell.findtext(X+"v")
            field = cell.get("t", "n")
            require(field in {"n", "str"}, "Unexpected Excel error or value type")
            if value is None:
                require(form is None, "Missing formula cache")
                continue
            if field == "n":
                require(re.fullmatch(r"0|[1-9][0-9]*", value), "Nonintegral or negative count")
                value = int(value)
            if int(p[1:]) <= 4 or (i == 9 and p[0] != "E"):
                fixed[p] = value
            else:
                data[p] = value
    return fixed, data, formulas


def _check_view(sheet, table, refs, i, fixed):
    name = NAMES[i]
    pane = sheet.find(f"{X}sheetViews/{X}sheetView")
    split = pane.find(X+"pane")
    require(pane.get("showGridLines") == "0" and split.get("topLeftCell") == VIEWS[i]
            and split.get("state") == "frozen" and split.get("ySplit") == "4"
            and split.get("xSplit") == str(COL.index(VIEWS[i][0])), f"Unexpected view on {name}")
    require(all(e.get("hidden", "0") == "0" for e in sheet.iter())
            and sheet.find(X+"mergeCells") is None, "Hidden record or merge")
    table_id, = sheet.find(X+"tableParts")
    pos = i+1
    target = refs[table_id.get(RID)]
    require(target.get("Target") == f"/xl/tables/table{pos}.xml" and target.get("Type") == R+"/table",
            "Unexpected table relationship")
    ref = "A4:" + ENDS[i]
    filt = table.find(X+"autoFilter")
    require(table.get("ref") == filt.get("ref") == ref and table.get("name") == "Uci"+name
            and len(filt) == 0, f"Unfiltered table required on {name}")
    cols = table.find(X+"tableColumns")
    labels = [fixed[k+"4"] for k in COL[:COL.index(ENDS[i][0])+1]]
    require([c.get("name") for c in cols] == labels and all(len(c) == 0 for c in cols),
            "Filter names or column formulas changed")
    expected = {4: "K5:K500", 5: "N5:N500", 6: "F5:I8"}.get(i)
    rules = sheet.findall(X+"conditionalFormatting")
    require([r.get("sqref") for r in rules] == ([expected] if expected else []), "Changed flagged range")
    for rule in rules:
        item, = rule
        require(item.get("operator") == "greaterThan" and item.findtext(X+"formula") == "0",
                "Changed warning threshold")


def audit(binary, *, design=False):
    """Check visible data, links, cached answers, explanatory notes and all ten filters."""
    parts = _parts(binary)
    cells, expr, urls = expected()
    pages = ET.fromstring(parts["xl/workbook.xml"])
    books = {e.get("Id"): e.get("Target") for e in ET.fromstring(parts["xl/_rels/workbook.xml.rels"])}
    by_name = list(pages.find(X+"sheets"))
    require([s.get("name") for s in by_name] == NAMES and pages.find(X+"definedNames") is None,
            "Unexpected sheets or named range")
    require(all(s.get("state", "visible") == "visible" and
                books.get(s.get(RID)) == f"/xl/worksheets/sheet{i}.xml" for i, s in enumerate(by_name, 1)),
            "Changed sheet relationship")
    require(len(ET.fromstring(parts["xl/sharedStrings.xml"])) == 0, "Unreferenced text")
    fixed = []
    external = []
    for path, body in parts.items():
        if path.endswith(".rels"):
            for item in ET.fromstring(body):
                if item.get("TargetMode") == "External":
                    require(item.get("Type") == R+"/hyperlink", "Unexpected external connection")
                    external.append(item.get("Target"))
    for i, name in enumerate(NAMES):
        j = i+1
        sheet = ET.fromstring(parts[f"xl/worksheets/sheet{j}.xml"])
        table = ET.fromstring(parts[f"xl/tables/table{j}.xml"])
        rels = ET.fromstring(parts[f"xl/worksheets/_rels/sheet{j}.xml.rels"])
        targets = {r.get("Id"): r for r in rels}
        require(len(targets) == len(rels), "Duplicate relationship")
        notes, values, formulas = _read_cells(sheet, i)
        _check_view(sheet, table, targets, i, notes)
        fixed.append(notes)
        links = {}
        for node in sheet.iter(X+"hyperlink"):
            p = node.get("ref")
            require(p not in links and node.attrib == {"ref": p, RID: "Source"+p}, "Ambiguous link")
            item = targets[node.get(RID)]
            require(item.get("TargetMode") == "External", "Internal link")
            links[p] = item.get("Target")
        for key, got, want in (("content", values, cells[i]), ("expressions", formulas, expr[i]),
                               ("sources", links, {} if design else urls[i])):
            if got != want:
                diff = sorted(p for p in got.keys() | want.keys() if got.get(p) != want.get(p))
                raise ValueError(f"Different {key} in {name} at {diff[:6]}")
    require(sha256(json.dumps(fixed, ensure_ascii=False, sort_keys=True).encode()).hexdigest() == GUIDE,
            "Changed guide or heading")
    require(sorted(external) == ([] if design else sorted(link for tab in urls for link in tab.values())),
            "Unreferenced source")
    return dict(sheets=len(NAMES), filters=len(ENDS), rows=sum(int(x[1:])-4 for x in ENDS),
                cells=sum(map(len, cells))+sum(map(len, fixed)), formulas=sum(map(len, expr)),
                links=len(external), urls=len(set(external)))


def bind(binary, *, design=False):
    """Add only native link metadata and normalize the packaging of the reviewed design."""
    audit(binary, design=design)
    parts = _parts(binary)
    for i, destinations in enumerate(expected()[2], 1):
        sheet_path = f"xl/worksheets/sheet{i}.xml"
        rel_path = f"xl/worksheets/_rels/sheet{i}.xml.rels"
        sheet = ET.fromstring(parts[sheet_path])
        rels = ET.fromstring(parts[rel_path])
        _annotate(sheet, rels, destinations)
        for name, elem in ((sheet_path, sheet), (rel_path, rels)):
            parts[name] = ET.tostring(elem, encoding="utf-8", xml_declaration=True)
    out = BytesIO()
    with ZipFile(out, "w") as book:
        for path, payload in sorted(parts.items()):
            info = ZipInfo(path, date_time=(2026, 12, 29, 0, 0, 0))
            book.writestr(info, payload, compress_type=ZIP_DEFLATED)
    result = out.getvalue()
    audit(result)
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--design", type=Path, help="Use the output of book.mjs with unbound source cells")
    cli.add_argument("--out", type=Path, help="Write a separate checked copy to a new file")
    args = cli.parse_args()
    payload = (args.design or RELEASE).read_bytes()
    if args.design or args.out:
        payload = bind(payload, design=bool(args.design))
    print(audit(payload), sha256(payload).hexdigest())
    if args.out:
        args.out.parent.mkdir(exist_ok=True, parents=True)
        with args.out.open("xb") as file:
            file.write(payload)


if __name__ == "__main__":
    main()
