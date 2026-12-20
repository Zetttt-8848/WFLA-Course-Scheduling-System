"""Read the two Georgia Tech Fact Books. Re-extraction alone needs PyMuPDF."""
from __future__ import annotations

import hashlib
from pathlib import Path
import re
from urllib.request import urlopen

from .source import read

BOOKS = {
    2024: ("2024_FactBook_Final-Rev2.pdf",
           "bcd0e4aba663063c3b04aab4518b2670ba22ff3165aa476e25ad000638fb264b"),
    2025: ("2025_FactBook_Final.pdf",
           "6be83115dc7cb76b970c78c1d8cfc70e1679b26ffcfc19d420e73896acb343bc"),
}
URL = "https://irp.gatech.edu/sites/default/files/FactBook/"
COLLEGES = [
    "College of Computing", "College of Design", "College of Engineering",
    "College of Sciences", "Ivan Allen College", "Scheller College of Business",
]
CLASSES = ["Freshman", "Sophomore", "Junior", "Senior", "Dual Enrollment",
           "Special Undergraduate"]
RANKS = ["Regents Professor", "Professor", "Associate Professor", "Assistant Professor"]


def enrollment(doc):
    # Include only last fall column of each table. Require the full sequence
    # of annual cells before picking the rightmost total.
    def last_column(page, labels, size):
        text = " ".join(doc[page - 1].get_text().split())
        result = {}
        for label in labels:
            name, key = label if isinstance(label, tuple) else (label, label)
            found = re.search(re.escape(name) + r"\**((?: [0-9,]+){" + str(size) + r"})(?![0-9,])", text)
            if not found:
                raise ValueError(f"GT p.{page} 缺失 {name}")
            result[key] = int(found[1].split()[-1].replace(",", ""))
            text = text[found.end():]
        return result

    classes = last_column(11, [*CLASSES, ("Total", "undergraduates"), "Masters", "Ph.D.",
                               "Special Graduate", ("Total", "graduates"), "Institute Total"], 9)
    colleges = last_column(13, [*COLLEGES, "Special/Non-Degree Seeking", "Institute Total"], 10)
    if classes["undergraduates"] != colleges.pop("Institute Total"):
        raise ValueError("两张表本科人数不同")
    return dict(students_total=classes["Institute Total"], graduates=classes["graduates"],
                undergraduates=classes["undergraduates"], by_college=colleges,
                by_standing={name: classes[name] for name in CLASSES})


def lines(page, low, high):
    rows = []
    for word in sorted(page.get_text("words"), key=lambda w: w[1]):
        if low < word[1] < high:
            if not rows or word[1] - rows[-1][0][1] > 2:
                rows.append([])
            rows[-1].append(word)
    return [sorted(row) for row in rows]


def text_in(row, left, right):
    return " ".join(w[4] for w in row if left <= w[0] < right)


def faculty(doc):
    # PDF p.42, printed p.39. Total column only. Column 1 is a merged
    # grouping label. Do not attribute a college-level row to a department.
    units, current = {}, None
    for row in lines(doc[41], 86, 706):
        label = text_in(row, 0, 180)
        department = text_in(row, 180, 375)
        number = int(text_in(row, 471, 550).replace(",", ""))
        if label == "Institute Total":
            institute = number
        else:
            if label:
                if label in units:
                    raise ValueError("GT 重复学院")
                current = units[label] = dict(departments={})
            if department in ("Total", "Other Academic Areas Total"):
                current["total"] = number
            elif not department or department in current["departments"]:
                raise ValueError("GT 机构行标识无效")
            else:
                current["departments"][department] = number
    return dict(total=institute, units=units)


def tenure(doc):
    # PDF p.43, printed p.40. Empty rank cells remain null.
    units = {}
    for row in lines(doc[42], 403, 518):
        name = text_in(row, 0, 230)
        counts = {}
        for label, left in zip(RANKS + ["total"], (230, 285, 345, 405, 465)):
            cell = text_in(row, left, left + 55)
            counts[label] = int(cell.replace(",", "")) if cell else None
        if name in units:
            raise ValueError("GT 重复职级行")
        units[name] = counts
    return dict(totals=units.pop("Institute Total"), units=units)


def make_snapshot(cache):
    import pymupdf  # Optional dependency for replay only.

    results = []
    cache.mkdir(parents=True, exist_ok=True)
    for year, (name, digest) in BOOKS.items():
        file = cache / f"GT{year}.pdf"
        if not file.exists():
            with urlopen(URL + name, timeout=45) as r:
                raw = r.read(12_000_000)
            if hashlib.sha256(raw).hexdigest() != digest:
                raise ValueError("Georgia Tech 下载版本变更")
            file.write_bytes(raw)
        if hashlib.sha256(file.read_bytes()).hexdigest() != digest:
            raise ValueError(f"GT {year} 文件版本不符")
        with pymupdf.open(file) as doc:
            results.append(dict(
                school_id="gatech.edu", term=f"Fall {year}", extracted_utc="2026-12-20",
                url=URL + name, pdf_sha256=digest, pdf_pages=dict(
                    by_standing=11, by_college=13, faculty=42, tenure=43),
                enrollment=enrollment(doc), faculty=faculty(doc), tenure=tenure(doc),
            ))
    validate(results)
    return results


def validate(results):
    def check(a, b, field):
        if a != b:
            raise ValueError(f"GT {field} {a} != {b}")

    def total(values):
        cells = [v for v in values if v is not None]
        if not cells or any(type(v) is not int or v < 0 for v in cells):
            raise ValueError("GT 人数为空或格式错误")
        return sum(cells)

    check([r["term"] for r in results], [f"Fall {y}" for y in BOOKS], "term")
    for year, item in zip(BOOKS, results):
        check(item["school_id"], "gatech.edu", "school")
        check(item["pdf_sha256"], BOOKS[year][1], "pdf")
        e, f, t = item["enrollment"], item["faculty"], item["tenure"]
        check(set(e["by_standing"]), set(CLASSES), "classes")
        check(set(e["by_college"]), {*COLLEGES, "Special/Non-Degree Seeking"}, "colleges")
        check(total(e["by_college"].values()), e["undergraduates"], "colleges")
        check(total(e["by_standing"].values()), e["undergraduates"], "classes")
        check(e["undergraduates"] + e["graduates"], e["students_total"], "students")
        check(set(t["units"]), {*COLLEGES, "College of Lifetime Learning"}, "tenure")
        check(set(f["units"]), {*t["units"], "Other Academic Areas"}, "faculty")
        for college, group in f["units"].items():
            if college != "Other Academic Areas":
                check(total(group["departments"].values()), group["total"], college)
        check(total(g["total"] for g in f["units"].values()), f["total"], "faculty")
        for college, row in t["units"].items():
            check(total(row[k] for k in RANKS), row["total"], college)
            if row["total"] > f["units"][college]["total"]:
                raise ValueError(f"GT 终身教职口径异常 {college}")
        for k in [*RANKS, "total"]:
            check(total(r[k] for r in t["units"].values()), t["totals"][k], k)
    ipeds = next(r for r in read("institutions.json") if r["school_id"] == "gatech.edu")
    fall = results[0]["enrollment"]
    check([fall[k] - ipeds[k] for k in ("undergraduates", "graduates", "students_total")],
          [1, -1, 0], "IPEDS 2024 本科与研究生相差一人，分别保留")


if __name__ == "__main__":
    if make_snapshot(Path("tmp/census")) != read("gatech.json"):
        raise SystemExit("Georgia Tech 快照与原始表格有差异")
    print("Georgia Tech 2024 and 2025 verified")
