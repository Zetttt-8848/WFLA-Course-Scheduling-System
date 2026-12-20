"""Portable long tables of Penn, UCLA and Dartmouth population margins."""
from __future__ import annotations

import argparse
from datetime import date
from decimal import Decimal
from pathlib import Path
import sys

from ..common import check, digest
from ..common import read as archived
from . import dartmouth as dt
from . import penn as pa
from . import ucla_profile as la
from .audit import read

P, U, D = "upenn.edu", "ucla.edu", "dartmouth.edu"
SOURCES = {P: ("Penn", pa), U: ("UCLA", la), D: ("Dartmouth", dt)}
REF = ["来源编号", "公开数据"]


def sources():
    facts = {}
    rows = [["学校", "来源编号", "文件", "选择", "查阅日 UTC", "原件 SHA-256", "所选值 SHA-256", "公开数据"]]
    for school, (prefix, module) in SOURCES.items():
        data = read(module.FILE)
        module.validate(data)
        facts[school] = data["facts"]
        for key, source in data["sources"].items():
            rows.append([school, prefix + "/" + key, module.FILE, key, date.fromisoformat(source["accessed_utc"]),
                         source["observed_sha256"], source["selected_sha256"], source["url"]])
    references = {}
    for school, path in ((P, "cds_extension"), (U, "cds")):
        item, = [r for r in archived("../" + path + ".json") if r["school_id"] == school]
        info, = [r for r in archived("../" + path + "_sources.json") if r["school_id"] == school]
        raw, = info["files"]
        key = SOURCES[school][0] + "/CDS"
        references[key] = item
        rows.append([school, key, path + ".json", item["edition"], date.fromisoformat(info["extracted_utc"]),
                     raw["sha256"], digest(item), raw["url"]])
    report = archived("../uc_sources.json")
    for item in archived("../uc.json"):
        if item["school_id"] != U:
            continue
        year = str(item["fall_year"])
        raw = report[year]
        key = "UCLA/UCOP" + year
        references[key] = item
        rows.append([U, key, "uc.json", raw["table"] + " " + year, date.fromisoformat(item["extracted_utc"]),
                     raw["sha256"], digest(item), raw["url"]])
    return facts, references, rows


def src(school, key):
    prefix, module = SOURCES[school]
    return [prefix + "/" + key, module.URLS[key]]


def staff(facts):
    rows = [["学校", "统计期", "数值", "单位", "学院或范围", "原分类", "口径或空白原因", *REF]]
    p = facts[P]
    for name, value in p["university"]["faculty"].items():
        note = "单列，不属于教师合计" if name == "academic_support_staff" else "校级事实表"
        rows.append([P, "2025-fall", value, "人", "University", name, note, *src(P, "university")])
    for name in pa.IRA[3:]:
        rows.append([P, "AY 2026", p["ira"][name], "人", "University", name,
                     "IR&A 秋季普查，博士后单列", *src(P, "ira")])
    for name, n in p["design"]["faculty"].items():
        rows.append([P, "2025-fall", n, "学院列报数", "Weitzman", name,
                     "时期取自文件名，五类互斥性未明", *src(P, "design")])
    card = facts[D]["card"]
    for unit in dt.FACULTY_POINTS:
        for name, n in zip(dt.TENURE, card["faculty"][unit], strict=True):
            rows.append([D, "2025 版", n, "人", unit, name,
                         "数据卡教师人头" if n is not None else "只列合计与百分比", *src(D, "card")])
        labels = dt.TENURE[2:3] if unit == "Guarini" else dt.TENURE[:3]
        for name, n in zip(labels, card["faculty_percent"][unit], strict=True):
            rows.append([D, "2025 版", n, "百分数", unit, name, "数据卡显示份额", *src(D, "card")])
    return rows


def payroll(facts):
    rows = [["统计月", "职系", "工资 FTE", "原数文本", "PDF 显示数", "工资统计期",
             "CSV 编号", "公开 CSV", "PDF 编号", "公开 PDF", "方法编号", "方法说明"]]
    for year in la.OCTOBERS:
        for key in la.WORKFORCE:
            v = facts[U]["workforce"][year][key]
            label = key if key != "All" else la.SUBTOTAL
            rows.append([year + "-10", label, float(v), v, facts[U]["printed"][year][key],
                         "会计入账期" if year == "2026" else "工资所属期", *src(U, "workforce"),
                         *src(U, "printed"), *src(U, "method")])
    return rows


def enrollment(facts, refs, urls):
    rows = [["学校", "统计期", "数值", "单位", "分组", "原标签或指标", "口径", *REF]]
    p = facts[P]
    for group in ["students", "undergraduate", "graduate"]:
        for name, n in p["university"][group].items():
            rows.append([P, "2025-fall", n, "人", group, name, "校级事实表", *src(P, "university")])
    for label in pa.IRA[:3]:
        rows.append([P, "AY 2026", p["ira"][label], "人", "University", label, "主归属学院", *src(P, "ira")])
    for name in pa.FIELDS:
        for key, n in p["design"][name].items():
            rows.append([P, "2025-fall", n, "登记项", name, key, "Weitzman 主辅修，不求和", *src(P, "design")])
    for y in la.YEARS:
        record = facts[U]["enrollment"][y]
        rows.append([U, y + "-fall", record["Total"], "人", "All", "Total", "第三周", *src(U, "enrollment")])
        for group in la.GROUPS:
            for label, n in record[group].items():
                rows.append([U, y + "-fall", n, "人", group, label, "第三周，本科按入学路线",
                             *src(U, "enrollment")])
    for k, v in facts[D]["card"]["enrollment"].items():
        rows.append([D, "2025-fall", v, "人", "School", k, "数据卡秋季", *src(D, "card")])
    for k, v in facts[D]["classes"]["school_totals_2026"].items():
        rows.append([D, "2026-fall", v, "人", "School", k, "仅 Arts & Sciences 是本科列", *src(D, "classes")])
    for k, values in facts[D]["classes"]["levels"].items():
        for y, v in zip(dt.FALLS, values, strict=True):
            rows.append([D, y + "-fall", v, "人", "Class", k, "本科年级含五年级以上", *src(D, "classes")])
    for key, record in refs.items():
        year = str(record.get("fall_year", 2025))
        labels = ["undergraduates", "graduates", "students_total"]
        if record["school_id"] == P:
            labels += ["b2_degree_seeking", "b2_undergraduates"]
        for name in labels:
            rows.append([record["school_id"], year + "-fall", record[name], "人",
                         "CDS" if key.endswith("CDS") else "UCOP", name, "外部对照", key, urls[key]])
    return rows


def majors(facts):
    rows = [["秋季", "行属性", "数值", "单位", "分部", "部门", "专业或标签", "状态", *REF]]
    for div in dt.DIVISIONS:
        record = facts[D][div]

        def add(label, values, department=None, name=None):
            for year, count in zip(dt.YEARS, values, strict=True):
                rows.append([year, label, count, "原表计数", div, department, name,
                             "未印出数值" if count is None else "原表值", *src(D, div)])

        for department, items in record["departments"].items():
            for name, values in items["fields"].items():
                add("声明专业", values, department, name)
            add("部门合计", items["total"], department)
        add("分部合计", record["division_total"])
        add("筛选总计", record["grand_total"])
        for name, values in record.get("be_separate", {}).items():
            add("BE 单列", values, None, name)
    card = facts[D]["card"]
    rows.append(["2025", "申报数", card["primary_declared"], "人", None, None,
                 "Declared Majors", "数据卡主专业分部", *src(D, "card")])
    for name, count in card["multiple_counting_top_five"].items():
        rows.append(["2025", "前五项", count, "登记项", None, None, name, "多专业重复", *src(D, "card")])
    for div, n in card["primary_division_percent"].items():
        rows.append(["2025", "分部份额", float(n), "百分数", div, None, None, "按主专业", *src(D, "card")])
    return rows


def controls(facts, refs):
    rows = [["学校", "统计期", "核对内容", "左值", "右值", "左减右", "单位", "说明", "左来源", "右来源"]]

    def pair(school, term, label, left, right, a, b, *, unit="人", note=None):
        missing = left is None or right is None
        delta = None if missing else left - right
        if not note:
            check(delta == 0 or (left is None and right is None), (label, term))
        status = "空白无法核对" if missing else note if note else "一致"
        cast = lambda n: float(n) if isinstance(n, Decimal) else n
        rows.append([school, term, label, cast(left), cast(right), cast(delta), unit, status, a, b])

    school = facts[P]["university"]
    ira = facts[P]["ira"]
    p, q, r = "Penn/university", "Penn/ira", "Penn/CDS"
    faculty = school["faculty"]
    for group in ("undergraduate", "graduate"):
        vals = school[group]
        pair(P, "2025-fall", group + " 学院之和与合计",
             sum(v for k, v in vals.items() if k != "total"), vals["total"], p, p)
    pair(P, "2025-fall", "教师分类和与合计", faculty["standing"] + faculty["associated"], faculty["total"], p, p)
    for label in ("Standing", "Associated"):
        pair(P, "2025-fall", label + " 教师", faculty[label.lower()], ira[label + " Faculty"], p, q)
    ug = school["undergraduate"]["total"]
    pair(P, "2025-fall", "本科与主归属口径", ug, ira[pa.IRA[0]] + ira[pa.IRA[1]], p, q)
    for label, number, rhs in (
        ("全校本科与 B1", ug, "undergraduates"), ("全校本科与 B2", ug, "b2_undergraduates"),
        ("传统本科与 B1", ira[pa.IRA[0]], "undergraduates"),
        ("传统本科与 B2 求学位", ira[pa.IRA[0]], "b2_degree_seeking"),
        ("研究生与 B1", school["graduate"]["total"], "graduates"),
        ("全体与 B1", school["students"]["total"], "students_total"),
    ):
        pair(P, "2025-fall", label, number, refs[r][rhs], q if label.startswith("传统") else p, r,
             note="数字对照，范围需核查")
    u = "UCLA/enrollment"
    for key, values in refs.items():
        if values["school_id"] != U:
            continue
        y = str(values.get("fall_year", 2025))
        row = facts[U]["enrollment"][y]
        for label, number, field in (("本科", la.undergraduate(row), "undergraduates"),
                                     ("全校含实习住院", row["Total"], "students_total"),
                                     ("全校不含实习住院", row["Total"] - row[la.GROUPS[3]]["Total"], "students_total")):
            pair(U, y + "-fall", label + " 与 " + key, number, values[field], u, key, note="保留口径差异")
    for y, row in facts[U]["enrollment"].items():
        for group in la.GROUPS:
            pair(U, y + "-fall", group + " 新入与继续之和",
                 row[group]["New"] + row[group]["Continuing/Returning"], row[group]["Total"], u, u)
        pair(U, y + "-fall", "四组与全校", sum(row[k]["Total"] for k in la.GROUPS), row["Total"], u, u)
    for year, values in facts[U]["workforce"].items():
        w = "UCLA/workforce"
        pair(U, year + "-10", "非学生学术岗位分项和与小计",
             sum(Decimal(values[k]) for k in la.WORKFORCE[:-1]), Decimal(values["All"]), w, w,
             unit="FTE", note="十进制原值相减")
    card = facts[D]["card"]
    f, g = "Dartmouth/card", "Dartmouth/classes"
    for j, label in enumerate(dt.TENURE):
        n = sum(card["faculty"][k][j] for k in dt.SCHOOLS if k != "Guarini")
        if j in (2, 3):
            n += card["faculty"]["Guarini"][-1]
        pair(D, "2025 版", "五学院与校级 " + label, n, card["faculty"]["All"][j], f, f)
    levels = facts[D]["classes"]["levels"]
    for j, year in enumerate(dt.FALLS):
        pair(D, year, "五档年级与本科总数", sum(levels[k][j] for k in dt.LEVELS[:-1]), levels[dt.LEVELS[-1]][j], g, g)
    pair(D, "2025", "本科年级汇总与数据卡", levels[dt.LEVELS[-1]][-2], card["enrollment"][dt.SCHOOLS[0]], g, f)
    for div in dt.DIVISIONS:
        record = facts[D][div]
        src_id = "Dartmouth/" + div
        for j, y in enumerate(dt.YEARS):
            for department, items in record["departments"].items():
                pair(D, y, department + " 专业与部门合计", dt.numeric(v[j] for v in items["fields"].values()),
                     items["total"][j], src_id, src_id, unit="原表计数")
            pair(D, y, div + " 部门与分部合计", dt.numeric(x["total"][j] for x in record["departments"].values()),
                 record["division_total"][j], src_id, src_id, unit="原表计数")
            pair(D, y, div + " 分部与筛选总计", record["division_total"][j], record["grand_total"][j],
                 src_id, src_id, unit="原表计数")
    return rows


def as_sheets():
    facts, refs, manifest = sources()
    urls = {r[1]: r[-1] for r in manifest[1:]}
    notes = [
        ["筛选入口", "取数与口径", "使用限制"],
        ["注册", "先按学校、统计期、分组筛选。CDS 与 UCOP 行仅用于核对。",
         "Penn 的传统本科与其他本科分别列出。UCLA 的 Freshman 和 Transfer 代表入学途径。"],
        ["人员分类", "先选人数、百分数或学院列报数。Penn 校级、IR&A 和设计学院分别保留。",
         "不同分类可能重叠。Dartmouth 排除不在本校发薪的 Geisel 教师。Guarini 长聘归入文理学院。"],
        ["UCLA 工资", "2022–26 十月工资 FTE。七类与小计分别保留，原数文本便于十进制核对。",
         "个人跨聘合计上限 1。2026 改为入账期。没有课程负担或教学人头。"],
        ["Dartmouth 专业", "按行属性选声明专业。部门、分部、筛选总计用于核查，BE 单列。",
         "未印出数值的格子留空。多专业可能重复。同一学生的专业和年级未交叉发布。"],
        ["差额", "按学校过滤，左值减右值。缺失项不填零。相同来源编号代表同报告内核对。",
         "范围差保留，数字相等不证明名册相同。来源索引可按编号查阅。"],
        ["来源索引", "已核对学校官方表。百分数按 0 到 100 报告。点击数据列打开原件。",
         "所有数字是公开统计或算术核对。不能替代选课资格、需求、教师可用时间与课程容量。"],
    ]
    return {"阅读说明": notes, "注册": enrollment(facts, refs, urls), "人员分类": staff(facts),
            "UCLA 工资": payroll(facts), "Dartmouth 专业": majors(facts),
            "差额": controls(facts, refs), "来源索引": manifest}


def verify(sheets):
    manifest = sheets["来源索引"][1:]
    urls = {r[1]: r[-1] for r in manifest}
    check(len(urls) == len(manifest), "Duplicate source key")
    linked = set()
    for title, records in sheets.items():
        check(len(records) > 1 and all(len(row) == len(records[0]) for row in records), title)
        for record in records[1:]:
            indexes = (-2,) if "来源编号" in records[0] and title != "来源索引" else ()
            if title == "UCLA 工资":
                indexes = (-6, -4, -2)
            if title == "差额":
                check(all(k in urls for k in record[-2:]), title)
            for i in indexes:
                key = record[i]
                check(key in urls and urls[key] == record[i + 1] and urls[key].startswith("https://"), title)
                linked.add(key)
    check(linked == set(urls), "Source coverage")
    return {name: len(rows) - 1 for name, rows in sheets.items()}


def export(path):
    from ....reports import export_book
    sheets = as_sheets()
    counts = verify(sheets)
    export_book(path, sheets)
    return counts


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("output/research/census_margins.xlsx"))
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    print(verify(as_sheets()) if args.check else export(args.output))


if __name__ == "__main__":
    main()
