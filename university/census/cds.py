"""Common Data Set B1 and I1(A). Distinct from IPEDS and from course assignments."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from http.client import HTTPException
import io
import json
from pathlib import Path
import re
import time
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from zipfile import ZipFile

from .source import read


COLUMNS = (
    "undergraduates_full_time", "undergraduates_part_time",
    "undergraduates", "graduates", "students_total",
    "instructional_full_time", "instructional_part_time", "instructional_total",
)
CACHE = Path("tmp/census/cds")
LIMIT = 16 * 1024 * 1024


def fetch(path, url):
    if path.exists():
        if path.stat().st_size > LIMIT:
            raise ValueError(f"文件过大 {path.name}")
        return path.read_bytes()
    for attempt in range(3):
        try:
            req = Request(url, headers={"User-Agent": "Public-academic-statistics/1.0"})
            with urlopen(req, timeout=35) as response:
                raw = response.read(LIMIT + 1)
            if len(raw) > LIMIT:
                raise ValueError("文件超出下载限制")
            return raw
        except (URLError, TimeoutError, ConnectionError, HTTPException):
            if attempt == 2:
                raise
            time.sleep(attempt + 1)


def workbook(raw):
    # Google Sheets rewrites the exported ZIP even when the cells do not
    # change. Lock all labels, dates and numeric inputs used in extraction.
    import openpyxl
    with ZipFile(io.BytesIO(raw)) as archive:
        if sum(e.file_size for e in archive.infolist()) > 64 * 1024 * 1024:
            raise ValueError("工作簿过大")
    book = openpyxl.load_workbook(io.BytesIO(raw), data_only=True, read_only=True, keep_links=False)
    try:
        b = {c.coordinate: c.value for row in book["CDS-B"].iter_rows(max_row=53, max_col=5)
             for c in row if c.value is not None}
        i = {c.coordinate: c.value for row in book["CDS-I"].iter_rows(max_row=21, max_col=11)
             for c in row if c.value is not None}
    finally:
        book.close()
    if ("2025" not in b["B4"] or "Fall 2025" not in i["B3"] or i["B21"] != "A"
            or "instructional faculty" not in i["C21"].lower()):
        raise ValueError("年度或职工行标签变更")
    cells = ("B4 B18 C18 D18 E18 B26 C26 D26 E26 B51 C51 B52 C52 B53 C53".split(),
             "B3 B21 C21 I21 J21 K21".split())
    signature = [[table[k] for k in keys] for table, keys in zip([b, i], cells)]
    digest = sha256(json.dumps(signature, ensure_ascii=False).encode()).hexdigest()

    def count(number):
        if type(number) not in (int, float) or int(number) != number or number < 0:
            raise ValueError("CDS 计数无效")
        return int(number)

    counts = [sum(count(b[c + row]) for c in "CDE") for row in ("18", "26")]
    counts += [count(b[k]) for k in ("C51", "C52", "C53")]
    counts += [count(i[k]) for k in ("I21", "J21", "K21")]
    return counts, digest


def numbers(line):
    return [int(v.replace(",", "")) for v in re.findall(r"(?<![\w])\d[\d,]*", line)]


def selection(lines, pattern, *, continuation=False):
    matches = [j for j, line in enumerate(lines) if re.search(pattern, line, re.I)]
    if len(matches) != 1:
        raise ValueError(f"CDS 未找到唯一匹配行 {pattern}")
    index = matches[0]
    cells = numbers(lines[index])
    if not cells and continuation:
        cells = numbers(lines[index + 1])
    if not cells:
        raise ValueError(f"CDS 空行 {pattern}")
    return cells


def parse_rows(mode, attendance, totals, staff):
    if mode in ("pair", "sum_column"):
        parts = []
        for key in ("Full", "Part"):
            vals = selection(attendance, "^Total undergraduate " + key + "-Time", continuation=True)
            if mode == "sum_column":
                if sum(vals[:-1]) != vals[-1]:
                    raise ValueError("CDS 列合计不一致")
                parts.append(vals[-1])
            else:
                if len(vals) not in (2, 3):
                    raise ValueError("CDS 本科状态列数异常")
                parts.append(sum(vals))
    elif mode in ("across", "four"):
        # Two older PDF fonts extract the printed prefix "Total" as "7RWDO".
        key = r"^(?:Total|7RWDO) undergraduate students\b" if mode == "across" else r"^Total Undergraduates "
        values = selection(attendance, key)
        if mode == "across" and any(s.startswith("7RWDO Undergraduate Students") for s in attendance):
            values = values[1:]
        width = 3 if mode == "across" else 4
        if len(values) != 2 * width:
            raise ValueError("CDS 并排状态列数量异常")
        parts = [sum(values[:width]), sum(values[width:])]
    else:
        raise ValueError("未知版式")
    if mode == "four":
        counts = selection(totals, "^Total all undergraduates:", continuation=True)
    else:
        counts = []
        for label in ("Total all undergraduates", "Total all graduate", "Grand total all students"):
            [num] = selection(totals, "^" + label)
            counts.append(num)
    members = selection(staff, r"^(?:A\.? )?Total (?:number of instructional faculty|[0-9])")
    if len(counts) != 3 or len(members) != 3:
        raise ValueError("CDS 合计或教学人员列数异常")
    return parts + counts + members


def pdf_counts(raws, src):
    import pymupdf

    def lines(raw, page):
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            text = doc[page - 1].get_text(sort=True)
            return [" ".join(s.split()) for s in text.splitlines() if s.strip()]

    return parse_rows(src["layout"], lines(raws[0], src["B1_attendance_page"]),
                      lines(raws[0], src["B1_totals_page"]), lines(raws[-1], src["I1_page"]))


def inputs(cache, item):
    files = []
    suffix = "xlsx" if item["layout"] == "xlsx" else "pdf"
    for idx, entry in enumerate(item["files"]):
        name = item["school_id"] + f"-{idx}.{suffix}"
        path = cache / name
        raw = fetch(path, entry["url"])
        if sha256(raw).hexdigest() != entry["sha256"]:
            if suffix != "xlsx" or workbook(raw)[1] != entry.get("cells_sha256"):
                raise ValueError(f"源文件已变更，需复核 {name}")
            print("Workbook regenerated, selected cells verified: " + name)
        if not path.exists():
            path.write_bytes(raw)
        files.append(raw)
    return files


def extract(cache, sources):
    cache.mkdir(parents=True, exist_ok=True)
    # Downloads can overlap. Parse one document at a time in the main thread.
    result = []
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = [pool.submit(inputs, cache, src) for src in sources]
        for source, job in zip(sources, jobs):
            try:
                raws = job.result()
                if source["layout"] == "xlsx":
                    counts, digest = workbook(raws[0])
                    if digest != source["files"][0]["cells_sha256"]:
                        raise ValueError("工作簿单元格校验不一致")
                else:
                    counts = pdf_counts(raws, source)
                result.append(dict(school_id=source["school_id"], edition=source["edition"],
                                   **dict(zip(COLUMNS, counts))))
            except Exception as error:
                raise ValueError(source["school_id"] + " " + str(error)) from error
    validate(result, sources)
    return result


def validate(rows, sources):
    allowed = {r["school_id"]: r["host"].removeprefix("www.") for r in read("crosswalk.json")}
    ids = {r["school_id"] for r in sources}
    if not ids or len(ids) != len(sources) or not ids <= set(allowed):
        raise ValueError("CDS 清单异常")
    if ids != {r["school_id"] for r in rows} or len(ids) != len(rows):
        raise ValueError("CDS 记录丢失或重复")
    for s in sources:
        school = s["school_id"]
        official = urlsplit(s["publisher"])
        if official.scheme != "https" or not any(official.hostname == d or official.hostname.endswith("." + d)
                                                for d in (school, allowed[school])):
            raise ValueError(f"CDS 校方入口异常 {school}")
        if not s["files"] or s["edition"] != "2025–26":
            raise ValueError(f"CDS 版本异常 {school}")
        for entry in s["files"]:
            if not re.fullmatch("[a-f0-9]{64}", entry["sha256"]) or not entry["url"].startswith("https://"):
                raise ValueError("CDS 来源异常")
    for row in rows:
        values = [row[k] for k in COLUMNS]
        if any(type(v) is not int or v < 0 for v in values) or row["edition"] != "2025–26":
            raise ValueError("CDS 计数或版本异常")
        full, part, ug, grad, total, staff_ft, staff_pt, staff_all = values
        if full + part != ug or ug + grad != total or staff_ft + staff_pt != staff_all:
            raise ValueError(f"CDS 数量不平衡 {row['school_id']}")
    return len(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("verify", "replay"))
    parser.add_argument("--cache", type=Path, default=CACHE)
    args = parser.parse_args()
    source, published = read("cds_sources.json"), read("cds.json")
    count = validate(published, source)
    if args.mode == "replay" and extract(args.cache, source) != published:
        raise ValueError("CDS 原表与发布快照不一致")
    print(json.dumps(dict(schools=count, attendance_checked=count,
                          enrollment_checked=count, staff_checked=count)))


if __name__ == "__main__":
    main()
