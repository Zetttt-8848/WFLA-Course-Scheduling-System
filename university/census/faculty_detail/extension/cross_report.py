"""Five institutional evidence series, kept separate by denominator and grain."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from pathlib import Path
import sys

from ..common import check
from . import illinois_profile as il
from . import michigan_import
from . import umich_enrollment as enr
from . import umich_staff as hr
from . import utexas as ut
from . import yale_majors as ym
from .audit import read

SOURCES = ((enr, "UM-reg", "注册"), (ym, "Yale", "专业登记"),
           (il, "IL", "校园概况"), (hr, "UM-hr", "任职人头"), (ut, "UT", "学院人头"))
UNIT = {
    "tenths_of_percent": ("百分数", 10), "hundredths_of_FTE": ("FTE", 100),
    "headcount": ("人", 1), "instructional_units": ("IU", 1),
    "sections": ("班次", 1), "program_records": ("登记项", 1),
}
STATUS = "原表值"


def scaled(n, divisor):
    if n is None:
        return None
    return n if divisor == 1 else n / divisor


def snapshot():
    data = {}
    manifest = [["来源编号", "学校", "主题", "文件", "视图或选择", "查阅日 UTC", "校方页面",
                 "公开数据", "原件 SHA-256", "所选值 SHA-256"]]
    for module, key, topic in SOURCES:
        d = read(module.FILE)
        module.validate(d)
        data[key] = d
        for name, src in d["sources"].items():
            manifest.append([key + "/" + name, d["school_id"], topic, module.FILE, src.get("selector", name),
                             date.fromisoformat(src["accessed_utc"]), getattr(module, "PAGE", src["url"]),
                             src["url"], src["observed_sha256"], src["selected_sha256"]])
    return data, manifest


def michigan(d):
    fields = [["统计期", "学籍等级", "人数", "学术单位", "专业字段原名", "来源编号", "公开数据"]]
    controls = [["统计期", "视图", "学籍等级", "人数", "学术单位", "范围", "来源编号", "公开数据"]]
    for term, facts in d["facts"].items():
        observed = []
        for level in enr.LEVELS:
            for group, values in facts[level].items():
                for subject, n in values.items():
                    if group == "All":
                        controls.append([term, "Study Field", level, n, group, "原表年级合计",
                                         "UM-reg/" + level, enr.URLS[level]])
                    else:
                        fields.append([term, level, n, group, subject, "UM-reg/" + level, enr.URLS[level]])
                        observed.append((level, group, subject, n))
        if term == michigan_import.TERM:
            michigan_import.verify(observed)
        for level, units in facts["levels"].items():
            for group, n in units.items():
                label = "校级合计" if level == "All" else "四级范围" if level in enr.LEVELS else "四级之外"
                controls.append([term, "Academic Level", level, n, group, label,
                                 "UM-reg/levels", enr.URLS["levels"]])
        for group, n in facts["summary"].items():
            controls.append([term, "Enrollment Summary", "All", n, group, "全层级",
                             "UM-reg/summary", enr.URLS["summary"]])
    return fields, controls


def yale(d):
    rows = [["秋季", "等级", "登记项", "分部", "专业原名", "跨分部", "行属性", "来源编号", "校方页面"]]
    for y in ym.YEARS:
        split = set(d["checks"][y]["multi_division_labels"])
        for area, values in d["facts"]["CSV"][y].items():
            for field, cells in values.items():
                rows.append([y, "Junior + Senior", scaled(cells, 2), area, field,
                             "均分" if field in split else "单一", "分项", "Yale/CSV", ym.URL])
        for area, n in d["facts"]["PDF"][y].items():
            rows.append([y, "Junior + Senior", scaled(n, 2), area, None, None,
                         "报告总计" if area == ym.TOTAL else "分部合计", "Yale/PDF", ym.URL])
    return rows


def il_topic(k):
    if k.startswith(("37", "41")):
        return "学生学籍"
    if k.startswith("45"):
        return "专业登记"
    if k.startswith(("16", "14")):
        return "全资金任职"
    if k.startswith("32"):
        return "州资金活动"
    if k.startswith("61"):
        return "支付 IU"
    if k.startswith(("62", "63")):
        return "教师类别份额"
    if k >= "6500":
        return "班次"
    return "教学量"


def illinois(d):
    rows = [["统计期", "类别", "数值", "单位", "Item", "原指标", "状态", "来源编号", "公开数据"]]
    for term, row in d["facts"].items():
        for item, n in row.items():
            label, factor = UNIT[il.UNITS[item]]
            rows.append([term, il_topic(item), scaled(n, factor), label, item, il.ITEMS[item],
                         STATUS if n is not None else "本期未返回此项", "IL/standard", il.URL])
    return rows


def faculty(mich, texas):
    rows = [["school_id", "统计期", "人头", "原分类或学院", "状态", "口径", "表内位置", "来源编号", "公开数据"]]
    for key, labels in (("summary", hr.SUMMARY), ("detail", hr.DETAIL)):
        for i, label in enumerate(labels, 1):
            for year, n in zip(hr.TERMS, mich["facts"][key][label], strict=True):
                rows.append(["umich.edu", year + "-11", n, label,
                             STATUS if n is not None else "2022 年前未单列",
                             "按主要岗位，含医学院和部分无薪任职",
                             "汇总 p.1" if key == "summary" else "明细 p." + str(i),
                             "UM-hr/" + key, hr.URLS[key]])
    for year, values in texas["facts"].items():
        for label, n in values.items():
            rows.append(["utexas.edu", year + "-fall", n, label,
                         STATUS if n is not None else "未显示，可能含小格屏蔽",
                         "按主归属学院，排除医学院，无校方总计", "Primary college",
                         "UT/dashboard", ut.URL])
    return rows


def controls(data):
    rows = [["school_id", "统计期", "核对内容", "左值", "右值", "左减右", "单位", "解释"]]

    def pair(key, term, label, a, b, unit, note=None):
        delta = None if a is None or b is None else round(a - b, 4)
        check(delta == 0 or note, (key, term, label))
        status = "缺少同口径数据" if delta is None else "一致" if not delta else note
        rows.append([data[key]["school_id"], term, label, a, b, delta, unit, status])

    for term, f in data["UM-reg"]["facts"].items():
        for level in enr.LEVELS:
            parts = sum(sum(group.values()) for g, group in f[level].items() if g != "All")
            pair("UM-reg", term, level + " 专业和与等级合计", parts, f["levels"][level]["All"], "人")
        parts = sum(f["levels"][level]["All"] for level in (*enr.LEVELS, *enr.REMAINDER))
        pair("UM-reg", term, "八等级合计与全校", parts, f["summary"]["All"], "人")
    for year in ym.YEARS:
        facts = data["Yale"]["facts"]
        for area, cols in facts["CSV"][year].items():
            pair("Yale", year, area + " 登记和与分部", sum(cols.values()) / 2,
                 facts["PDF"][year][area] / 2, "登记项")
        total = sum(sum(v.values()) for v in facts["CSV"][year].values())
        pair("Yale", year, "六分部和与全年级组", total / 2, facts["PDF"][year]["Total"] / 2, "登记项")
    for term, checks in data["IL"]["visible_minus_reference"].items():
        for k, delta in checks.items():
            if k in il.ITEMS:
                unit, factor = UNIT[il.UNITS[k]]
                total = data["IL"]["facts"][term][k]
                note = "原表差额未调平"
                label = "可见分项和与 " + k + " " + il.ITEMS[k]
            else:
                unit, factor, total = "百分点", 10, 1000
                note = "百分数显示舍入"
                label = "三类教师份额和与 100% · " + k
            lhs = None if delta is None else total + delta
            pair("IL", term, label, scaled(lhs, factor), scaled(total, factor), unit, note)
    d = data["UM-hr"]
    for i, year in enumerate(hr.TERMS):
        for j, delta in enumerate(d["detail_minus_summary"][year]):
            title = hr.SUMMARY[j]
            total = d["facts"]["summary"][title][i]
            pair("UM-hr", year + "-11", "明细与汇总 · " + title, total + delta,
                 total, "人", "校方两表有差额")
    return rows


def as_sheets():
    data, manifest = snapshot()
    fields, counts = michigan(data["UM-reg"])
    notes = [
        ["阅读路径", "表内口径", "限制"],
        ["Michigan 专业", "四个学籍等级 × 学术单位 × Study Field。人数为原表各格去重数。",
         "保留未申报和未分类。学籍等级不等于入学年限。四级之外的记录见注册对照。"],
        ["Michigan 注册对照", "同一总量在不同视图重复出现。先按视图过滤，All 表示合计。",
         "不能重复相加。没有逐人课程组合或获准的完整分班分母。"],
        ["Yale 登记", "两个高年级合并，含第一及第二专业。跨分部由校方均分。选分项后可按原名归并。",
         "专业登记项不能当作独立学生。空专业名对应分部或全体校验行。"],
        ["Illinois 教学与学籍", "1 IU 等于一个学生学分时。百分数按 0 至 100 的数值列出。FTE 以全时当量表示。",
         "州资金活动、全部资金任职和 IU 有不同分母。教学量不能直接推导教师人数。"],
        ["任职人头", "Ann Arbor 包含部分无薪和临床任职。UT Austin 按主归属学院，排除医学院。",
         "可以按学校和视图分别筛选。UT 屏蔽小格，无同表合计。两校均无实际本科授课人数。"],
        ["差额", "左侧分项和或明细减右侧报告值。相同源的分表核对用于检查取数和统计口径。",
         "原始差额不调平。空白不是零，未返回项目与屏蔽项均保留空白。"],
        ["复核", "点击每行数据链接，或在来源索引查看查阅日期及资料摘要。Yale 点击后按 CSV 或 PDF 选择。",
         "本工作簿是公开分组统计快照。没有个人名册、教师可用时段或选课成功率。"],
    ]
    return {
        "阅读说明": notes, "Michigan 专业": fields, "Michigan 注册对照": counts,
        "Yale 登记": yale(data["Yale"]), "Illinois 教学与学籍": illinois(data["IL"]),
        "任职人头": faculty(data["UM-hr"], data["UT"]), "差额": controls(data), "来源索引": manifest,
    }


def verify(sheets):
    lookup = {r[0]: r[7] for r in sheets["来源索引"][1:]}
    linked = Counter()
    for title, records in sheets.items():
        check(len(records) > 1 and all(len(row) == len(records[0]) for row in records), title)
        if "来源编号" in records[0] and title != "来源索引":
            for row in records[1:]:
                check(lookup[row[-2]] == row[-1] and row[-1].startswith("https://"), title)
                linked[row[-2]] += 1
    check(set(lookup) == set(linked), "Unmatched sources")
    return {k: len(v) - 1 for k, v in sheets.items()}


def export(path):
    from ....reports import export_book
    sheets = as_sheets()
    report = verify(sheets)
    export_book(path, sheets)
    return report


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf8")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, default=Path("output/research/census_cross.xlsx"))
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    print(verify(as_sheets()) if args.check else export(args.output))


if __name__ == "__main__":
    main()
