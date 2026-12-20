"""Frozen staff-detail tables. python -B -m university.census.faculty_report --help"""
from __future__ import annotations

import argparse
import sys
from collections import Counter
from datetime import date
from pathlib import Path

from .faculty_detail import archive, inspect, uc
from .faculty_detail.common import check, numeric, read

TARGETS = sorted({"bu.edu", "gatech.edu", "illinois.edu", "mit.edu", "rice.edu",
                  "stanford.edu", "yale.edu", *uc.CAMPUSES})
UC_CONTROL = "ucop.edu"
ROLE = "分项"
CONTROL = "校验项"
TOTAL = "原表合计"
SCOPE = {
    "bu.edu": "教学与研究岗位，11 月末工资名册，排除海外。职级只列全职，FTE 为雇用比例。",
    "gatech.edu": "Academic Faculty。披露表与 Fact Book 同年有差，分别保留。",
    "illinois.edu": "归属单位计人头，支付单位计岗位 FTE。Faculty 含 Postdoc，部门仅七个。",
    "mit.edu": "10 月教授归属有重叠，分项减共享人数。教学人员含荣休等。原件哈希未知。",
    "rice.edu": "2023-11-01 初步统计。教学 FTE 含部分教学研究服务混合岗，图表合计有差。",
    "stanford.edu": "9 月 1 日主要任职。单位归属可能重复。Professoriate 含医疗系列和部分 Fellow。",
    "yale.edu": "按主要任职计，含非雇员及兼职。2025–26 起无薪休假口径有变。教学类别含荣休。",
    **{k: f"{v} 地点，不限医疗等类型。人头按主要任职，FTE 累计各岗位。"
       for k, v in uc.CAMPUSES.items()},
}
FIELDS = {
    "school_id": "school_id", "term": "统计期", "value": "数值", "unit": "单位",
    "table": "分表", "entity": "单位或行名", "column": "原列或指标", "role": "行列属性",
    "division": "分部", "detail": "明细", "missing": "空白原因", "source": "来源编号",
    "locator": "表格位置", "url": "校方来源",
}
DIFF = {
    "school_id": "school_id", "term": "统计期", "check": "比较对象", "detail": "核对项",
    "observed": "左值", "reference": "右值", "delta": "左减右", "unit": "单位",
    "note": "解释", "url": "左侧来源", "other": "右侧来源",
}
COUNTS = "人"
FTE = "FTE"


def value(n, scale):
    if n is None:
        return None
    return n / scale if scale != 1 else n


class Report:
    def __init__(self):
        self.cells = []
        self.differences = []
        self.sources = {}
        self.terms = {school: [r["term"] for r in inspect(school)["tables"]] for school in TARGETS}
        # The inventory normalizes the "FY " prefix. Preserve original PDF/CSV labels here.
        self.terms["illinois.edu"] = ["FY " + t.removeprefix("FY").strip()
                                     for t in self.terms["illinois.edu"]]

    def source(self, name, meta, label, path):
        check(name not in self.sources, f"Repeated citation: {name}")
        self.sources[name] = (label, path, date.fromisoformat(meta["accessed_utc"]), meta["url"],
                              meta["observed_sha256"], meta.get("selected_sha256"))

    def cell(self, school, term, table, entity, column, count, source, locator, *,
             division=None, detail=None, unit=COUNTS, scale=1, role=ROLE, reason=None):
        check(type(count) is int or (count is None and reason), (school, term, entity, column))
        self.cells.append(dict(
            school_id=school, term=term, table=table, entity=entity, division=division or None,
            detail=detail or None, column=column, value=value(count, scale), unit=unit, role=role,
            missing=reason if count is None else None, source=source, locator=locator,
            url=self.sources[source][3]))

    def compare(self, school, term, title, detail, lhs, rhs, source, other=None, *,
                unit=COUNTS, scale=1, note=None):
        delta = lhs - rhs if lhs is not None and rhs is not None else None
        check(delta == 0 or note, (school, term, title, detail, delta))
        self.differences.append(dict(
            school_id=school, term=term, check=title, detail=detail, observed=value(lhs, scale),
            reference=value(rhs, scale), delta=value(delta, scale), unit=unit,
            note=note or "一致", url=self.sources[source][3], other=self.sources[other or source][3]))

    def verify(self):
        seen = set()
        counts = Counter()
        for row in self.cells:
            key = tuple(row[k] for k in ("school_id", "term", "table", "entity", "division", "detail", "column"))
            check(key not in seen, key)
            seen.add(key)
            check(set(row) == FIELDS.keys() and row["url"].startswith("https://"), "Missing metadata")
            check((row["value"] is None) == bool(row["missing"]), "Missing status")
            counts[row["source"]] += 1
        check(set(counts) == set(self.sources), "Unlinked source")
        expected = {(s, t) for s, terms in self.terms.items() for t in terms}
        actual = {(r["school_id"], r["term"]) for r in self.cells if r["school_id"] != UC_CONTROL}
        check(actual == expected, "Study institutions or periods differ")
        check(all(set(row) == DIFF.keys() for row in self.differences), "Missing check fields")
        return counts


def illinois(r, d):
    extras = read("../margin_sources.json")
    for key in ("group0", "rank0", "ui_units"):
        meta = extras[key]
        r.source("IL-" + key, dict(meta, accessed_utc=meta["checked_utc"]),
                 "DAIR 归属人数对照", "margin_sources.json")
    for year, tables in d["facts"].items():
        for name, table in tables.items():
            kwargs = {} if name == "home_college" else {"scale": 100, "unit": FTE}
            title = {"home_college": "归属学院或行政单位", "pay_college": "支付学院或行政单位",
                     "pay_department": "支付部门样本"}[name]
            for i, (entity, row) in enumerate(sorted(table["rows"].items())):
                for j, (column, n) in enumerate(zip(d["columns"], row, strict=True)):
                    last = column == "Faculty"
                    if name == "pay_department":
                        key = f"dept-{i}" if last else f"dept-rank-{i}"
                    elif name == "pay_college":
                        key = "fte-college" if last else f"FTE-{j}"
                    else:
                        key = "ui_units" if last else f"Headcount-{j}"
                    r.cell("illinois.edu", year, title, entity, column, n, "IL-" + key,
                           name + " × Rank/Classification", role=TOTAL if last else ROLE,
                           reason="该查询未返回此单位与分类组合", **kwargs)
                r.compare("illinois.edu", year, title + "分类和与行合计", entity, numeric(row[:-1]),
                          row[-1], "IL-" + key, **kwargs)
            if table["reported"] is None:
                # No department-wide denominator was returned. Do not invent an entire empty row.
                continue
            for j, (column, n) in enumerate(zip(d["columns"], table["reported"], strict=True)):
                if name == "home_college":
                    key = "group0" if column == "Faculty" else "rank0"
                else:
                    key = "fte-total" if column == "Faculty" else "fte-rank"
                r.cell("illinois.edu", year, title, "All", column, n, "IL-" + key,
                       "Faculty / All", role=TOTAL, reason="未返回此分类", **kwargs)
                summed = numeric(row[j] for row in table["rows"].values())
                r.compare("illinois.edu", year, title + "分项和与校方合计", column, summed, n,
                          "IL-" + key, **kwargs)


def gatech(r, d):
    s, y = "gatech.edu", d["term"]
    other = next(x for x in read("../gatech.json") if x["term"] == "Fall 2025")
    r.source("GT-FactBook", {"url": other["url"], "accessed_utc": other["extracted_utc"],
                            "observed_sha256": other["pdf_sha256"]}, "Fact Book 2025", "gatech.json")
    for panel, units in d["facts"].items():
        is_rank = panel == "tenured_or_track"
        title = "Tenured/Tenure-Track" if is_rank else "Academic Faculty"
        for name, vals in units.items():
            total = name == "Institute Total"
            labels = d["columns"] if is_rank else ["Institute Total"]
            if is_rank:
                old = other["tenure"]["totals"] if total else other["tenure"]["units"][name]
                prior = [old[k] for k in [*labels[:-1], "total"]]
            else:
                vals = [vals]
                prior = [other["faculty"]["total"] if total else other["faculty"]["units"][name]["total"]]
            for col, current, prev in zip(labels, vals, prior, strict=True):
                for src, val, pos in (("GT-source", current, "披露表 3" if is_rank else "披露表 1、2 末列"),
                                      ("GT-FactBook", prev, "PDF p.43" if is_rank else "PDF p.42")):
                    r.cell(s, y, title + (" · 对照" if src == "GT-FactBook" else ""),
                           name, col, val, src, pos, reason="原表未单列此职级",
                           role=TOTAL if total else CONTROL if src == "GT-FactBook"
                           else TOTAL if is_rank and col == labels[-1] else ROLE)
                r.compare(s, y, title + " 披露表与 Fact Book", name + " / " + col, current, prev,
                          "GT-source", "GT-FactBook", note="原表有空白，未作差" if None in (current, prev)
                          else "同季来源差额未调平" if current != prev else None)


def mit(r, d):
    for y, f in d["facts"].items():
        s, src = "mit.edu", "MIT-" + y
        p = d["sources"][y]["pdf_page"]
        for name, n in zip(d["school_columns"], f["school_counts"], strict=True):
            r.cell(s, y, "学院归属", name, "Number", n, src, f"PDF p.{p}", unit="归属项")
        for name, n in zip(d["staff_columns"], f["instructional_staff"], strict=True):
            r.cell(s, y, "教学人员", name, "Number", n, src, f"PDF p.{p}", role=TOTAL if name == "Total" else ROLE)
        shared, professors = f["engineering_and_computing_shared"], f["reported_professors"]
        r.cell(s, y, "学院交叉", "Engineering / Computing", "Shared", shared, src,
               f"PDF p.{p} 脚注", role=CONTROL)
        r.cell(s, y, "教授总量", "Professoriate", "Faculty (professors of all ranks)", professors,
               src, f"PDF p.{p-1}", role=TOTAL)
        r.compare(s, y, "学院归属和与独立教授人数", "未经去重", sum(f["school_counts"]), professors, src,
                  unit="归属项", note="差额等于工程与计算共享人数")
        r.compare(s, y, "按脚注扣除共享与全校教授", "去重人数", sum(f["school_counts"]) - shared, professors, src)
        r.compare(s, y, "三个教授职级与全校教授", "教授", sum(f["instructional_staff"][:3]), professors, src)
        r.compare(s, y, "教学人员分项与总量", "含教授", sum(f["instructional_staff"][:-1]),
                  f["instructional_staff"][-1], src)


def rice(r, d):
    src, y, s = "Rice-source", d["term"], "rice.edu"
    opts = {"unit": FTE, "scale": 10}
    for name, row in d["facts"].items():
        for col, n in zip(d["columns"], row, strict=True):
            r.cell(s, y, "Instructional Faculty", name, col, n, src, "PDF p.21 柱状图",
                   role=TOTAL if col == "bar_total" else ROLE, reason="图中未标数值", **opts)
        r.compare(s, y, "可见分段和与柱顶值", name, numeric(row[:2]), row[-1], src,
                  note="未标值不补零" if None in row else None, **opts)
    ref = d["balance"]["reported_tenths"]
    r.cell(s, y, "Instructional Faculty", "Total", "Headline", ref, src, "PDF p.21 页眉", role=TOTAL, **opts)
    r.compare(s, y, "柱顶和与页眉", "初步统计", sum(row[-1] for row in d["facts"].values()), ref,
              src, note="差额未调平，校方标明初步统计", **opts)


def bu(r, d):
    s = "bu.edu"
    for y, f in d["facts"].items():
        src = "BU-" + y
        for row, counts in f["by_school"].items():
            for col, n in zip(d["by_school_columns"], counts, strict=True):
                r.cell(s, y, "学院任职", row, col, n, src, "PDF p.1 Instructional and Research Faculty",
                       unit=FTE if col == "FTE" else COUNTS, reason="原表空白或破折号",
                       role=TOTAL if row == "TOTAL" or col == "Faculty" else ROLE)
        for key, title in (("by_campus", "校区任职"), ("full_time_by_rank", "全职职级")):
            for metric, row in f[key].items():
                for campus, n in zip(d["campus_columns"], row, strict=True):
                    r.cell(s, y, title, metric, campus, n, src,
                           "PDF p.2 A" if key == "by_campus" else "PDF p.2 B",
                           unit=FTE if metric == "FTE" else COUNTS, reason="海外栏未列值",
                           role=TOTAL if campus == "TOTAL" or metric in ("TOTAL", "Faculty") else ROLE)
        for j, col in enumerate(d["by_school_columns"]):
            parts = sum(row[j] for name, row in f["by_school"].items() if name != "TOTAL" and row[j] is not None)
            total = f["by_school"]["TOTAL"][j]
            row = f["by_campus"][col]
            unit = FTE if col == "FTE" else COUNTS
            for label, n in (("学院和", parts), ("两校区和", numeric(row[:3])), ("第 2 页总计", row[-1])):
                r.compare(s, y, label + "与第 1 页总计", col, n, total, src, unit=unit,
                          note="原表注明 FTE 舍入" if col == "FTE" and n != total else None)
        r.compare(s, y, "全职职级和与全职总计", "全校",
                  sum(row[-1] for name, row in f["full_time_by_rank"].items() if name != "TOTAL"),
                  f["by_campus"]["Full-Time"][-1], src)


def yale(r, d):
    s = "yale.edu"
    labels = [" / ".join(col) for col in d["columns"]]
    summary = ["Ladder", "Non-Ladder", "Visiting", "Total"]
    detail = [*labels[:3], "Ladder", *labels[3:5], "Non-Ladder", *labels[5:], "Visiting", "Total"]
    for i, y in enumerate(sorted(d["reconciliation"], reverse=True), 1):
        for code, pdf_labels in (("W054", summary), ("W055", detail)):
            prefix = "Yale-" + code
            rows = d["facts"][code + "-CSV"][y]
            for name, div, level, *counts in rows:
                for col, n in zip(labels, counts, strict=True):
                    r.cell(s, y, code + " 按主要任职", name, col, n, prefix + "-CSV",
                           code + " CSV Headcount", division=div, detail=level,
                           role=CONTROL if code == "W055" else ROLE, reason="原表未列该岗位组合")
            totals = d["facts"][code + "-PDF"][y]
            for col, n in zip(pdf_labels, totals, strict=True):
                r.cell(s, y, code + " 全校合计", "University Total", col, n, prefix + "-PDF",
                       f"{code} PDF p.{i}", role=TOTAL)
            r.compare(s, y, code + " 可见分类和与校级总计", "含非雇员",
                      sum(numeric(row[3:]) for row in rows), totals[-1], prefix + "-CSV", prefix + "-PDF")
        for j, col in enumerate(labels):
            a, b = [sum(row[j+3] for row in d["facts"][code + "-CSV"][y] if row[j+3] is not None)
                    for code in ("W054", "W055")]
            r.compare(s, y, "W054 与 W055 职类合计", col, a, b, "Yale-W054-CSV", "Yale-W055-CSV")


def stanford(r, d):
    s = "stanford.edu"
    for key in ("school", "tenure"):
        src = "ST-" + key
        branch = key == "school"
        for y, row in d["facts"][key].items():
            for col, n in zip(d["columns"][key], row, strict=True):
                r.cell(s, y, "学院归属" if branch else "任职类别", "Professoriate", col, n, src,
                       "PDF p.1 Headcount Trends", unit="归属项" if branch and col != "Total" else COUNTS,
                       role=TOTAL if col == "Total" else ROLE, reason="该学年该列未列示")
            r.compare(s, y, "学院和与独立人数" if branch else "任职类别和与独立人数", "Professoriate",
                      numeric(row[:-1]), row[-1], src, unit="归属项" if branch else COUNTS,
                      note="原表允许跨院归属" if branch else None)
            if branch:
                r.compare(s, y, "两表去重总量", "Professoriate", row[-1],
                          d["facts"]["tenure"][y][-1], src, "ST-tenure")


def uc_system(r, d):
    campuses = {v: k for k, v in d["locations"].items()}
    y = d["term"]
    for metric, table in d["facts"].items():
        opts = {"scale": 10, "unit": FTE} if metric == "FTE" else {}
        prefix = "UC-" + metric + "-"
        for location, counts in table.items():
            school = campuses.get(location, UC_CONTROL)
            for j, (col, n) in enumerate(zip(d["columns"], counts, strict=True)):
                r.cell(school, y, "Location · " + metric, location, col, n, prefix + str(j),
                       "PDF p.1 Location / Faculty", reason="该地点与类别未显示",
                       role=CONTROL if school == UC_CONTROL else TOTAL if j == 3 else ROLE, **opts)
            r.compare(school, y, "地点分项和与 Faculty 合计", location, numeric(counts[:-1]),
                      counts[-1], prefix + "0", prefix + "3",
                      note="地点无报告值" if counts[-1] is None else None, **opts)
        for j, (col, n) in enumerate(zip(d["columns"], table[uc.TOTAL], strict=True)):
            observed = numeric(row[j] for location, row in table.items() if location != uc.TOTAL)
            r.compare(UC_CONTROL, y, "全地点和与系统值", col, observed, n, prefix + str(j), **opts)
            if j < 3:
                r.cell(UC_CONTROL, y, "系统 CSV · " + metric, "Grand Total", col, n,
                       prefix + "control", "CSV · October 2026 / Academic", role=CONTROL, **opts)


def build():
    r = Report()
    providers = {
        "bu.edu": ("BU", bu), "gatech.edu": ("GT", gatech), "illinois.edu": ("IL", illinois),
        "mit.edu": ("MIT", mit), "rice.edu": ("Rice", rice), "stanford.edu": ("ST", stanford),
        "yale.edu": ("Yale", yale), "berkeley.edu": ("UC", uc_system),
    }
    for school, (code, populate) in providers.items():
        path = archive(school)
        data = read(path)
        for k, meta in (data.get("sources") or {"source": data["source"]}).items():
            label = meta.get("selector") or meta.get("edition") or k
            r.source(code + "-" + k, meta, str(label), "faculty_detail/" + path)
        populate(r, data)
    r.cells.sort(key=lambda x: (x["school_id"] == UC_CONTROL, x["school_id"], x["term"]))
    r.verify()
    return r


def observations():
    """Return numeric values in persons, school affiliations or physical FTE, with URLs and nulls."""
    yield from build().cells


def as_sheets(r):
    count = r.verify()
    names = {x["school_id"]: x["name"] for x in read("../institutions.json")}
    schools = [["school_id", "机构", "首期", "末期", "期数", "有数格", "空白格", "统计范围及限制", "实际本科授课人数"]]
    for key in TARGETS:
        obs = [row for row in r.cells if row["school_id"] == key]
        n = sum(x["value"] is not None for x in obs)
        dates = sorted(r.terms[key])
        schools.append([key, names[key], dates[0], dates[-1], len(dates), n, len(obs) - n, SCOPE[key], "未知"])
    return {
        "筛选说明": [
            ["主题", "使用方法", "适用边界"],
            ["选择", "在人员长表按 school_id、统计期、分表过滤，再筛单位和职级。",
             "统计期保留原学年、财年或统计月。不能跨期相加。"],
            ["计量", "人是任职人头，归属项可重复，FTE 是全时当量。分校统计范围见逐校概览。",
             "均无法单独确认本科实际授课人数、空闲时段、课程需求或容量。"],
            ["核对", "对照行、原表合计和分项分别标记。校验表的差额为左减右。跨多来源求和时链接指向代表分项。",
             "单位或日期不同的表不得重加。全职职级与全部任职、主要任职与支付单位不能直接逐人对照。"],
            ["空白", "数值空白保留来源缺项，明示零仍为数值。单位下的分部或明细空白只表示未分层。",
             "Illinois 七个支付部门没有学院外的全体部门对照，不补合计。"],
            ["加州大学", "ucop.edu 表示五校之外的地点与系统校验项，只在长表保留一份。",
             "这些对照项不增加研究学校数，五校数据按地点统计。"],
            ["来源", "每行的校方来源都可点击。来源索引可查文件与所选事实的 SHA-256、核读日期和原表键。",
             "MIT 原件字节哈希缺失。早期对照表未另存选格哈希。重放要求见 faculty_detail/README.md。"],
        ],
        "逐校概览": schools,
        "人员长表": [list(FIELDS.values()), *([x[k] for k in FIELDS] for x in r.cells)],
        "合计与差额": [list(DIFF.values()), *([x[k] for k in DIFF] for x in r.differences)],
        "来源索引": [["来源编号", "长表格数", "原表键或版次", "仓库文件", "查阅日 UTC", "校方来源",
                    "原件 SHA-256", "所选事实 SHA-256"],
                   *([k, count[k], *v] for k, v in sorted(r.sources.items()))],
    }


def export(path):
    from ..reports import export_book
    r = build()
    export_book(path, as_sheets(r))
    return {"institutions": len(r.terms), "positions": len(r.cells),
            "numeric": sum(x["value"] is not None for x in r.cells), "checks": len(r.differences),
            "sources": len(r.sources)}


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, default=Path("output/research/faculty_detail.xlsx"))
    cli.add_argument("--check", action="store_true", help="Verify without writing a workbook")
    args = cli.parse_args()
    if args.check:
        print({k: len(v)-1 for k, v in as_sheets(build()).items()})
    else:
        print(export(args.output))


if __name__ == "__main__":
    main()
