"""Read only public, pinned GSS Support worksheet and field definitions."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from ..common import check, get, source_record

SOURCE = "https://ncses.nsf.gov/826/assets/0/files/graduate_students_postdocs_{}.zip"
LEVELS = ("", "ma_", "dr_")
METRICS = ("tot", "ta", "ra")
MODES = ("fel", "trn", "ra", "ta", "ots")
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def _col(cell):
    return cell.attrib["r"].rstrip("0123456789")


def _support(data):
    """Stream the sheet. Some versions declare >1M rows although only ~13k are populated."""
    with ZipFile(BytesIO(data)) as book:
        workbook = ET.fromstring(book.read("xl/workbook.xml"))
        sheet = workbook.find(f".//{NS}sheet[@name='Support']")
        check(sheet is not None, "Support sheet missing")
        refs = ET.fromstring(book.read("xl/_rels/workbook.xml.rels"))
        [file] = [r.get("Target") for r in refs if r.get("Id") == sheet.get(RID)]
        key = "xl/" + file
        check(key.startswith("xl/worksheets/") and book.getinfo(key).file_size < 160_000_000, key)
        text = ["".join(si.itertext()) for si in ET.fromstring(book.read("xl/sharedStrings.xml"))]
        needed = {"UNITID", "school_id", "year", "institution_id", "Institution_Name", "full_school_name",
                  "school_type_code", "gss_code", "hdg_code"}
        for level in LEVELS:
            for field in (*MODES, "tot"):
                needed.add(level + "ft_" + field + "_all_v")
        with book.open(key) as f:
            headings = None
            for _, row in ET.iterparse(f):
                if row.tag != NS + "row":
                    continue
                cols = {}
                for cell in row:
                    letter = _col(cell)
                    if headings is not None and letter not in headings:
                        continue
                    value = cell.findtext(NS + "v")
                    if value is not None:
                        cols[letter] = text[int(value)] if cell.get("t") == "s" else value
                    elif cell.get("t") == "inlineStr":
                        cols[letter] = "".join(cell.itertext())
                row.clear()
                if headings is None:
                    headings = {k: v for k, v in cols.items() if v in needed}
                    check(len(headings) == len(needed) and set(headings.values()) == needed, "Missing headers")
                elif cols:
                    check(cols.keys() == headings.keys(), "Omitted field in Support worksheet")
                    yield {headings[k]: v for k, v in cols.items()}


def _counts(row):
    result = []
    for prefix in LEVELS:
        values = {k: int(row[prefix + "ft_" + k + "_all_v"]) for k in (*MODES, "tot")}
        check(all(v >= 0 for v in values.values()) and values["tot"] == sum(values[k] for k in MODES),
              "All mechanisms must reconcile")
        result.extend(values[k] for k in METRICS)
    check(all(result[i] == result[i+3] + result[i+6] for i in range(3)), "Degree mismatch")
    return result


def _extract(data, year, units):
    seen, schools, institutions = set(), {}, set()
    selected, totals = [], Counter()
    for row in _support(data):
        check(row["year"] == str(year), "Year")
        unit, inst, sid = (int(row[k]) for k in ("UNITID", "institution_id", "school_id"))
        code = row["gss_code"]
        info = [unit, inst, row["Institution_Name"], row["full_school_name"], row["school_type_code"]]
        check((sid, code) not in seen and schools.setdefault(sid, info) == info, "Duplicate field or school")
        seen.add((sid, code))
        institutions.add(inst)
        values = _counts(row)
        totals.update(dict(enumerate(values)))
        if unit in units and int(row["hdg_code"]) in (1, 2):
            selected.append([sid, code, *values[:2]])
        elif unit in units:
            check(int(row["hdg_code"]) == 3 and values[0] == 0, "Unexpected postdoc-only record")
    national = {"institutions": len(institutions), "schools": len(schools), "records": len(seen),
                "support": [totals[k] for k in range(9)]}
    included = {r[0] for r in selected}
    lookups = {str(s): v for s, v in sorted(schools.items()) if s in included}
    return national, lookups, sorted(selected)


def _fields(raw):
    import pymupdf

    names = {}
    with pymupdf.open(stream=raw, filetype="pdf") as pdf:
        for page in pdf:
            txt = page.get_text()
            if "gss degree program (field of study) code" not in txt.lower():
                continue
            for line in txt.splitlines():
                m = re.fullmatch(r"(\d{3})\s+(.+)", line.strip())
                if m:
                    key, title = m.groups()
                    check(key not in names, "Duplicate GSS label")
                    if key == "416" and title.endswith("topicsa"):
                        title = title[:-1]
                    names[key] = " ".join(title.split())
    return dict(sorted(names.items()))


PINS = {
    2024: ("d316b9b8daddcf5d9e865a00bbe1524bc7467c060b155fc27c05b867bc008f24", "gss-puf-user-guide.pdf"),
    2025: ("653bcc8be52e01620c9d600b5260d6812ede51ec1020173d81be9275264045eb", "2025_GSS_User_Guide_rev.pdf"),
}


def extract(year, units):
    url = SOURCE.format(year)
    raw = get(url, maximum=24_000_000)
    expected, guide = PINS[year]
    check(sha256(raw).hexdigest() == expected, "NCSES source changed. Check release and methods.")
    with ZipFile(BytesIO(raw)) as archive:
        labels = _fields(archive.read(guide))
        national, schools, rows = _extract(archive.read(f"gss{year}_Code.xlsx"), year, units)
    check(all(r[1] in labels for r in rows), "GSS labels missing " + str({r[1] for r in rows} - labels.keys()))
    facts = {"year": year, "national": national, "schools": schools, "fields": {r[1]: labels[r[1]] for r in rows}, "rows": rows}
    return facts, source_record(url, raw, facts)


NATIONAL_URL = "https://ncses.nsf.gov/pubs/nsf27303/assets/data-tables/tables/nsf27303-tab001-013.xlsx"
NATIONAL_PIN = "67432ad8a2967145ed06b95d450e01e76faad75395887ed531eea3174ec9d95b"


def published():
    import openpyxl

    raw = get(NATIONAL_URL)
    check(sha256(raw).hexdigest() == NATIONAL_PIN, "NCSES 27-303 Table 1-13 revised")
    with BytesIO(raw) as f:
        book = openpyxl.load_workbook(f, read_only=True, data_only=True)
        rows = list(book.active.iter_rows(values_only=True))
        book.close()
    check(rows[0][0] == "Table 1-13", "National table heading")
    check([rows[3][k] for k in (1, 6, 4)] == ["Total", "Teaching assistantships", "Research assistantships"]
          and rows[60][0] == "Master's students" and rows[70][0] == "Doctoral students", "National labels")
    result = {}
    for yr, n in ((2024, 59), (2025, 60)):
        group = [rows[n - 1 + step] for step in (0, 10, 20)]
        check(all(row[0] == yr for row in group), "National reporting year")
        result[str(yr)] = [int(row[col]) for row in group for col in (1, 6, 4)]
    return result, source_record(NATIONAL_URL, raw, result)
