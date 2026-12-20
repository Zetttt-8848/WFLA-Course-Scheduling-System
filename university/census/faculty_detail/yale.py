"""Yale OIR W054 and W055, primary appointments. No faculty rosters."""
from __future__ import annotations

import csv
from html.parser import HTMLParser
from http.cookiejar import CookieJar
import io
import re
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPCookieProcessor, Request

from .common import check, digest, get, numeric, source_record

ROOT = "https://oir.yale.edu/data-browser/faculty-staff/"
URLS = {"W054": ROOT + "faculty-staff-headcounts/university-faculty-rank-and-department-w054",
        "W055": ROOT + "faculty-headcounts/faculty-headcount-school-and-rank-w055"}
HEADERS = {
    "W054": ["Year", "School", "Division", "Detail", "LadderStatus", "TenureStatus", "Headcount"],
    "W055": ["Faculty", "Division", "Detail", "LadderStatus", "TenureStatus", "Year", "Headcount"],
}
COLUMNS = [
    ["Ladder", "Tenured"], ["Ladder", "Term"], ["Ladder", "Continuing"],
    ["Non-Ladder", "Instructional"], ["Non-Ladder", "Research"],
    ["Visiting", "Instructional"], ["Visiting", "Research"],
]
YEARS = ["2024-25", "2025-26", "2026-27"]
ENGINEERING = "School of Engineering and Applied Sciences"
FAS = "Faculty of Arts & Sciences (FAS)"


class Documents(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = {}

    def handle_starttag(self, tag, attrs):
        link = dict(attrs).get("href") or ""
        if tag == "a" and re.match(r"https://yaleedu\.sharepoint\.com/:[bx]:/s/OIRPublic/", link):
            kind = "PDF" if "/:b:/" in link else "CSV"
            check(kind not in self.urls, "Unexpected extra public link")
            self.urls[kind] = link + ("&" if "?" in link else "?") + "download=1"


def download(path):
    # Public guest redirects may set temporary cookies. Never import local browser state.
    for attempt in range(3):
        try:
            client = build_opener(HTTPCookieProcessor(CookieJar()))
            req = Request(path, headers={"User-Agent": "University aggregate research/1.0"})
            with client.open(req, timeout=35) as response:
                raw = response.read(2_000_001)
            check(0 < len(raw) <= 2_000_000, "Yale download size")
            return raw
        except OSError as exc:
            if attempt == 2 or (isinstance(exc, HTTPError) and exc.code < 500):
                raise


def extract(raw, code):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    check(reader.fieldnames == HEADERS[code], "Yale CSV headers")
    result = {year: {} for year in YEARS}
    for row in reader:
        entity = row["School"] if code == "W054" else row["Faculty"]
        key = (entity, row["Division"], row["Detail"])
        label = [row["LadderStatus"], row["TenureStatus"]]
        check(None not in row and entity and row["Year"] in YEARS and label in COLUMNS and
              row["Headcount"].isdigit(), "Yale dimensions")
        idx = COLUMNS.index(label)
        cells = result[row["Year"]].setdefault(key, [None] * len(COLUMNS))
        check(cells[idx] is None, "Yale repeated cell")
        cells[idx] = int(row["Headcount"])
    return {year: [[*k, *r] for k, r in sorted(units.items())] for year, units in result.items()}


def pdf_totals(raw, code):
    import pymupdf
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        note = " ".join(doc[-1].get_text().split())
        check("primary appointment" in note and "leave without salary" in note
              and "OIR " + code in note and "11/2026" in note, "Yale methodology changed")
        control = {}
        for i, year in enumerate(reversed(YEARS)):
            page = " ".join(doc[i].get_text().split())
            if code == "W054":
                # The selected year in this PDF is marked by the filled radio-button glyph.
                ending = r"Total ([\d, ]+) Year .*?\ueccb" + re.escape(year)
            else:
                ending = r"University Total ([\d, ]+) Year " + re.escape(year)
            found = re.findall(ending, page)
            check(len(found) == 1, "Yale PDF year or total changed")
            values = [int(n.replace(",", "")) for n in found[0].split()]
            check(len(values) == (4 if code == "W054" else 11), "Yale PDF columns")
            control[year] = values
    return control


def group(row, code):
    school, division, detail = row[:3]
    if school == ENGINEERING:
        division = ""
    elif school == FAS and code == "W054" and division == "Interdisciplinary Studies and Centers":
        division = "Other Yale College" if detail == "Yale College" else detail
    return school, division


def aggregate(rows, code):
    groups = {}
    check(len(rows) == len({tuple(row[:3]) for row in rows}), "Repeated reporting unit")
    for row in rows:
        check(len(row) == 3 + len(COLUMNS) and row[0] and all(isinstance(v, str) for v in row[:3])
              and any(v is not None for v in row[3:])
              and all(v is None or (type(v) is int and v >= 0) for v in row[3:]), "Invalid Yale figures")
        groups.setdefault(group(row, code), []).append(row[3:])
    return {k: [numeric(c) for c in zip(*arr)] for k, arr in groups.items()}


def reconcile(depts, schools, totals, detailed):
    a = aggregate(depts, "W054")
    b = aggregate(schools, "W055")
    check(a == b, "W054 and W055 do not reconcile")
    values = [numeric(c) for c in zip(*a.values())]
    checks = [sum(values[:3]), sum(values[3:5]), sum(values[5:]), sum(values)]
    check(checks == totals and detailed == [
        *values[:3], checks[0], *values[3:5], checks[1], *values[5:], checks[2], checks[3]
    ], "Yale university totals disagree")
    unpaid = [r for r in schools if "(Yale Appointees, non-Employees)" in r[0]]
    check(len(unpaid) == 3 and all(r[2] == "(Yale Appointees, non-Employees)" for r in unpaid),
          "Yale non-employee disclosure changed")
    return {"W054_units": len(depts), "W055_units": len(schools), "matched_groups": len(a),
            "tenure_columns": values, "non_employee_appointees": sum(numeric(r[3:]) for r in unpaid),
            "total_including_nonemployees": checks[-1]}


def collect():
    sources, facts = {}, {}
    for code, url in URLS.items():
        pages = Documents()
        pages.feed(get(url).decode("utf8"))
        check(set(pages.urls) == {"PDF", "CSV"}, "Official Yale downloads changed")
        for fmt in ("CSV", "PDF"):
            raw = download(pages.urls[fmt])
            key = code + "-" + fmt
            vals = facts[key] = extract(raw, code) if fmt == "CSV" else pdf_totals(raw, code)
            sources[key] = dict(source_record(url, raw, vals), selector="Download as " + fmt)
    data = {"school_id": "yale.edu", "edition": "2026-11",
            "unit": "primary faculty appointments, full and part time, including non-employees",
            "row_keys": ["School (W055: Faculty)", "Division", "Detail"], "columns": COLUMNS,
            "sources": sources, "facts": facts, "reconciliation": {}}
    for period in YEARS:
        data["reconciliation"][period] = reconcile(
            *(facts[k][period] for k in ("W054-CSV", "W055-CSV", "W054-PDF", "W055-PDF")))
    validate(data)
    return data


def validate(data):
    check(data["school_id"] == "yale.edu" and data["columns"] == COLUMNS and
          data["edition"] == "2026-11" and len(data["facts"]) == len(data["sources"]) == 4,
          "Yale dimensions")
    for code, url in URLS.items():
        for fmt in ("CSV", "PDF"):
            key = code + "-" + fmt
            rec = data["sources"][key]
            check(rec["url"] == url and rec["selector"] == "Download as " + fmt
                  and set(data["facts"][key]) == set(YEARS)
                  and rec["selected_sha256"] == digest(data["facts"][key]), key)
    result = []
    for year in YEARS:
        counts = reconcile(*(data["facts"][k][year] for k in
                             ("W054-CSV", "W055-CSV", "W054-PDF", "W055-PDF")))
        check(counts == data["reconciliation"][year], "Yale census reconciliation")
        result.append({"term": year, "units": counts["W054_units"], "appointment_groups": 7,
                       "non_employee_appointees": counts["non_employee_appointees"],
                       "includes_nonemployees": True})
    return result
