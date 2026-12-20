"""MIT Registrar year-of-study cross-tabulations. Only the first table is in scope."""
from __future__ import annotations

import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.request import urlopen

from .source import read

REGISTRAR = "https://registrar.mit.edu/"
PATHS = {
    "primary": "statistics-reports/enrollment-statistics-year",
    "secondary": "stats-reports/double-major",
    "check": "stats-reports/majors-count",
}
PREFIX_2024 = {"primary": "", "secondary": "enrollment-second-major-",
               "check": "undergraduate-majors-count-"}
YEARS = {"primary": ("2", "3", "4", "5"), "secondary": ("2", "3", "4")}


def url(year, kind):
    prefix = PREFIX_2024[kind] if year == 2024 else ""
    suffix = f"/{prefix}{year}-{year + 1}" if year != 2026 else ""
    return REGISTRAR + PATHS[kind] + suffix


class FirstTable(HTMLParser):
    def __init__(self):
        super().__init__()
        self.index = 0
        self.rows = []
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.index += 1
        if self.index == 1:
            if tag == "tr":
                self.rows.append([])
            if tag in ("td", "th"):
                self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag == "table":
            self.index += 1
        if tag in ("td", "th") and self.cell is not None:
            self.rows[-1].append(" ".join("".join(self.cell).split()))
            self.cell = None


def parse_html(raw, year):
    body = raw.decode("utf-8")
    title = re.search(r"(?is)<h1\b.*?</h1>", body)
    if not title or f"{year}-{year + 1}" not in title[0]:
        raise ValueError("MIT 页面已换学年，请核查归档地址")
    table = FirstTable()
    table.feed(body)
    return table.rows


def amount(cell):
    if cell == "-":
        return None
    if not re.fullmatch(r"\d+(?:,\d{3})*(?:\.5)?", cell):
        raise ValueError(f"MIT 表格数字异常 {cell}")
    return float(cell.replace(",", "")) if "." in cell else int(cell.replace(",", ""))


def program(label):
    title, code = label.rstrip("*").rsplit(",", 1)
    return title.strip(), code.strip().removesuffix(" (Internship)")


def primary_or_secondary(rows, kind):
    years = YEARS[kind]
    size = len(years)
    if tuple(rows[1][1:1 + size]) != years:
        raise ValueError("MIT 年级列变更")
    records, repeats, school = {}, [], None
    for i, row in enumerate(rows, 1):
        if not row or not row[0]:
            continue
        label = row[0]
        if label.isupper():
            school = label.rstrip("*")
        elif label == "Grand Total":
            totals = dict(zip(years, map(amount, row[1:1 + size])))
            total = amount(row[1 + size])
        elif label == "First Year":
            totals_first = amount(row[1 + size])
        elif label == "Undesignated Sophomores":
            undesignated = amount(row[1 + size])
        elif "," in label and row[1 + size] != "-":
            title, code = program(label)
            values = dict(zip(years, map(amount, row[1:1 + size])))
            item = dict(code=code, title=title, school=school, by_year=values,
                        total=amount(row[1 + size]), source_row=i, duplicate_rows=[])
            if label.endswith("*"):
                repeats.append(item)
            elif code in records:
                raise ValueError(f"MIT 重复主行 {code}")
            else:
                records[code] = item
    for alias in repeats:
        original = records[alias["code"]]
        if alias["by_year"] != original["by_year"] or alias["total"] != original["total"]:
            raise ValueError("MIT 联办专业重复行不一致")
        original["duplicate_rows"].append(dict(school=alias["school"], source_row=alias["source_row"]))
    result = dict(total=total, by_year=totals, programs=list(records.values()))
    if kind == "primary":
        result["by_year"] = {"1": totals_first, **totals}
        result["undesignated_sophomores"] = undesignated
        result["graduates"] = amount(rows[-1][-2])
        result["students_total"] = amount(rows[-1][-1])
    return result


def totals_only(rows):
    """Independent check via the registrar's 50:50 joint-major table."""
    numbers = {}
    for row in rows:
        if not row or not row[0] or row[0].isupper() or "," not in row[0]:
            continue
        _, code = program(row[0])
        values = list(map(amount, row[1:4]))
        if sum(x for x in values[:2] if x is not None) != values[2]:
            raise ValueError(f"MIT 专业登记按主副专业加总失败 {code}")
        pair = numbers.setdefault(code, [None, None])
        for i in (0, 1):
            if values[i] is not None:
                pair[i] = values[i] if pair[i] is None else pair[i] + values[i]
    if rows[-1][0] != "Grand Total":
        raise ValueError("MIT 专业表缺少总计")
    return dict(totals=list(map(amount, rows[-1][1:4])), program_totals=numbers)


def make_snapshot(cache):
    result = []
    for year in (2024, 2025, 2026):
        item = dict(school_id="mit.edu", term=f"Fall {year}", extracted_utc="2026-12-20", sources={})
        for kind in PATHS:
            path = cache / f"mit_{kind}_{year}.html"
            if not path.exists():
                cache.mkdir(parents=True, exist_ok=True)
                with urlopen(url(year, kind), timeout=30) as r:
                    raw = r.read(4_000_000)
                parse_html(raw, year)
                path.write_bytes(raw)
            rows = parse_html(path.read_bytes(), year)
            digest = hashlib.sha256(json.dumps(rows, ensure_ascii=False).encode()).hexdigest()
            item["sources"][kind] = dict(url=url(year, kind), table=1, table_sha256=digest)
            item[kind] = totals_only(rows) if kind == "check" else primary_or_secondary(rows, kind)
        result.append(item)
    validate(result)
    return result


def family(code):
    # Registrar lists XXIV together in the yearly table, but may split it
    # between XXIV-1 and XXIV-2 elsewhere. Never assign class standing to a split.
    return "XXIV" if code in ("XXIV-1", "XXIV-2") else code


def validate(snapshot):
    def same(a, b, name):
        if a != b:
            raise ValueError(f"MIT {name} {a} != {b}")

    same([item["term"] for item in snapshot], [f"Fall {y}" for y in (2024, 2025, 2026)], "term")
    for item in snapshot:
        same(item["school_id"], "mit.edu", "school")
        p, s = item["primary"], item["secondary"]
        same(p["total"] + p["graduates"], p["students_total"], "students")
        same([p["total"], s["total"], p["total"] + s["total"]], item["check"]["totals"], "majors")
        for i, kind in enumerate(YEARS):
            section = item[kind]
            records = section["programs"]
            same(len(records), len({r["code"] for r in records}), "code")
            standing = section["by_year"]
            same(sum(x for x in standing.values() if x is not None), section["total"], "classes")
            for y in YEARS[kind]:
                known = [r["by_year"][y] for r in records if r["by_year"][y] is not None]
                if y == "2" and kind == "primary":
                    known.append(section["undesignated_sophomores"])
                same(sum(known) if known else None, standing[y], y)
            expected, observed = {}, {}
            for code, pair in item["check"]["program_totals"].items():
                if pair[i] is not None:
                    key = family(code)
                    expected[key] = expected.get(key, 0) + pair[i]
            for r in records:
                cells = [v for v in r["by_year"].values() if v is not None]
                if not all(type(v) is int and v >= 0 for v in cells):
                    raise ValueError("无效年级人数")
                same(sum(cells), r["total"], r["code"])
                key = family(r["code"])
                observed[key] = observed.get(key, 0) + r["total"]
            same(expected, observed, kind)
    ipeds = next(r for r in read("institutions.json") if r["school_id"] == "mit.edu")
    primary = snapshot[0]["primary"]
    same((primary["total"], primary["graduates"], primary["students_total"]),
         (ipeds["undergraduates"], ipeds["graduates"], ipeds["students_total"]), "IPEDS 2024")


if __name__ == "__main__":
    data = make_snapshot(Path("tmp/census"))
    if data != read("mit_enrollment.json"):
        raise SystemExit("MIT 快照与原始表格有差异，需复核学年与版本")
    print("MIT 2024-2026 verified")
