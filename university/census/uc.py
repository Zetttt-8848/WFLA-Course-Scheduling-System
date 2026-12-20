"""Reconcile the UC campus table to the independent residence breakdown."""
from __future__ import annotations

import argparse
from hashlib import sha256
import io
import json
from pathlib import Path

from .cds import fetch, selection
from .source import read


CAMPUSES = {
    "Berkeley": "berkeley.edu", "Davis": "ucdavis.edu", "Irvine": "uci.edu",
    "Los Angeles": "ucla.edu", "San Diego": "ucsd.edu",
}
COLUMNS = ("undergraduates", "graduates", "students_total")
RESIDENCY = ("ca_resident", "nonresident_domestic", "nonresident_international")
LABELS = ("Undergraduate", "Graduate", "Total")


def get(cache, name, src):
    suffix = ".xlsx" if name == "residency" else ".pdf"
    file = cache / (name + suffix)
    raw = fetch(file, src["url"])
    if sha256(raw).hexdigest() != src["sha256"]:
        raise ValueError(f"UC 统计表版本变更 {name}")
    if not file.exists():
        file.write_bytes(raw)
    return raw


def campus_counts(raw, pages):
    import pymupdf
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        counts = {}
        for j, page in enumerate(pages):
            text = doc[page - 1].get_text(sort=True)
            lines = [" ".join(s.split()) for s in text.splitlines() if s.strip()]
            rows = [selection(lines, f"^{label} fall enrollment ") for label in LABELS]
            # San Francisco has no undergraduate entry. Leave it absent.
            if j == 1:
                if len(rows[0]) != 4:
                    raise ValueError("旧金山校区本科单元发生变化")
                rows[0].insert(2, None)
            if any(len(cells) != 5 for cells in rows):
                raise ValueError("UC 人数表版式发生变化")
            names = (["Berkeley", "Davis", "Irvine", "Los Angeles", "Merced"] if j == 0
                     else ["Riverside", "San Diego", "San Francisco", "Santa Barbara", "Santa Cruz"])
            for k, campus in enumerate(names):
                vals = [row[k] for row in rows]
                if campus != "San Francisco" and sum(vals[:2]) != vals[2]:
                    raise ValueError(f"UC 校区总数不平衡 {campus}")
                counts[campus] = dict(zip(COLUMNS, vals))
    return counts


def residency_counts(raw, sheet):
    import openpyxl
    workbook = openpyxl.load_workbook(io.BytesIO(raw), data_only=True, read_only=True, keep_links=False)
    try:
        rows = list(workbook[sheet].iter_rows(max_row=20, max_col=11, values_only=True))
    finally:
        workbook.close()
    if rows[2][8:] != (2024, 2024, 2024) or rows[3][7] != "Campus Location":
        raise ValueError("UC 校区细分表年份或表头发生变化")
    residency = {r[7]: dict(zip(RESIDENCY, r[8:])) for r in rows[4:13]}
    system = {r[0]: r[1] for r in rows[18:20]}
    for i, key in enumerate(RESIDENCY):
        if sum(item[key] for item in residency.values()) != rows[18][2 + i]:
            raise ValueError(f"UC 居住类别总数不平衡 {key}")
    return residency, system


def extract(cache):
    cache.mkdir(parents=True, exist_ok=True)
    sources = read("uc_sources.json")
    residence, system = residency_counts(get(cache, "residency", sources["residency"]),
                                         sources["residency"]["sheet"])
    result = []
    for year in (2024, 2025):
        source = sources[str(year)]
        counts = campus_counts(get(cache, str(year), source), source["pages"])
        if sum(row["undergraduates"] for row in counts.values()
               if row["undergraduates"] is not None) != system[year]:
            raise ValueError(f"UC 报告年和秋季人数不匹配 {year}")
        for name, domain in CAMPUSES.items():
            result.append(dict(school_id=domain, campus=name, fall_year=year,
                               extracted_utc="2026-12-20", **counts[name],
                               residency=residence[name] if year == 2024 else None))
    return result


def comparisons(rows):
    by_year = {2024: ("IPEDS", read("institutions.json")), 2025: ("CDS", read("cds.json"))}
    expected = {(y, d) for y in by_year for d in CAMPUSES.values()}
    if len(rows) != len(expected):
        raise ValueError("UC 校区学期记录数异常")
    result = []
    for row in rows:
        year, school = row["fall_year"], row["school_id"]
        if (year, school) not in expected or CAMPUSES[row["campus"]] != school:
            raise ValueError("UC 校区或学期不匹配")
        expected.remove((year, school))
        vals = [row[c] for c in COLUMNS]
        if any(type(v) is not int or v < 0 for v in vals) or vals[0] + vals[1] != vals[2]:
            raise ValueError("UC 本研总数不平衡")
        if year == 2024:
            r = row["residency"]
            if (set(r) != set(RESIDENCY) or any(type(v) is not int or v < 0 for v in r.values())
                    or sum(r.values()) != vals[0]):
                raise ValueError("UC 居住人数不平衡")
        elif row["residency"] is not None:
            raise ValueError("未获取该年校区居住细分")
        label, data = by_year[year]
        other = next((x for x in data if x["school_id"] == school), None)
        result.append(dict(school_id=school, fall_year=year, compared_with=label,
                           uc_minus_comparison=({k: row[k] - other[k] for k in COLUMNS}
                                                if other else None)))
    return result


def verify(rows, comparison):
    if comparisons(rows) != comparison:
        raise ValueError("UC 跨来源差异表与明细不一致")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("mode", choices=("verify", "replay"))
    cli.add_argument("--cache", type=Path, default=Path("tmp/census/uc"))
    args = cli.parse_args()
    rows = read("uc.json")
    verify(rows, read("uc_differences.json"))
    if args.mode == "replay" and extract(args.cache) != rows:
        raise ValueError("UC 内容与快照不一致")
    print(json.dumps(dict(campuses=len(CAMPUSES), campus_terms=len(rows))))
