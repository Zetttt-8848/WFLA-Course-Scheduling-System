"""Course reports with distinct class counts, course enrollments and cohort percentages."""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
import sys

from ..common import check
from . import brown, brown_progression as bp, dplan as dp, i3_latest, jhu_i3, mit_classes as mc, sections as sec
from .audit import read
from .class_size import BANDS, TYPES, analyze

REF = ["来源编号", "公开数据"]
TITLES = {"sections": "授课班", "subsections": "附属班"}


def snapshot():
    data, urls = {}, {}
    sources = [["学校", "来源编号", "选取位置或视图", "查阅日 UTC", "原件 SHA-256", "所选值 SHA-256", "公开数据"]]

    def record(school, key, locator, src):
        check(key not in urls, key)
        urls[key] = src["url"]
        sources.append([school, key, locator, date.fromisoformat(src["accessed_utc"]),
                        src["observed_sha256"], src["selected_sha256"], src["url"]])

    for mod, prefix in ((sec, "CDS"), (mc, "MIT"), (dp, "Dartmouth"), (brown, "Brown"), (bp, "Cohort"),
                        (jhu_i3, "JHU")):
        data[prefix] = d = read(mod.FILE)
        mod.validate(d)
        if mod is sec:
            for school, item in d["reports"].items():
                record(school, prefix + "/" + school, item["locator"], item["source"])
            continue
        for name, src in d["sources"].items():
            if mod is mc and name not in mc.YEARS:
                continue
            label = mod.FILE + " · " + name
            if mod is jhu_i3:
                label += " PDF p." + str(src["pdf_page"]) + " 网页核读，无原件哈希"
            record(d["school_id"], prefix + "/" + name, label, src)
    return data, sources, urls


def sections(data, urls):
    intervals = [["学校", "秋季", "类别", "班量档", "班次数", "状态", "表头学年", *REF]]
    checks = [["学校", "秋季", "类别", "分档和", "原合计", "差额", "人次下界", "人次上界", "状态", *REF]]

    def add(school, term, kind, values, key, conflict=False):
        base = [school, term, TITLES[kind]]
        counts = analyze(values)
        total = counts["reported_total"]
        complete = counts["complete_bands_and_total"]
        status = ("原表值" if complete else "未显示分档，合计为零" if total == 0 else "无可核数字")
        for band, value in zip(BANDS[:-1], values[:-1], strict=True):
            intervals.append([*base, band, value, status, "与题干冲突" if conflict else "未见冲突", key, urls[key]])
        lo, hi = counts["all_enrollments_lower_bound"], counts["all_enrollments_upper_bound"]
        observed = sum(values[:-1]) if complete else None
        reason = ("末档开放" if hi is None else "有界") if complete else status
        checks.append([*base, observed, total, observed - total if complete else None, lo, hi, reason, key, urls[key]])

    for school, row in data["CDS"]["reports"].items():
        for k in TYPES:
            add(school, row["term"][:4], k, row["values"][k], "CDS/" + school, row["header_year_conflict"])
    for y in mc.YEARS:
        for k in TYPES:
            add("mit.edu", y, k, data["MIT"]["facts"][y]["values"][k], "MIT/" + y)
    add("brown.edu", "2025", "sections", data["Brown"]["facts"]["bands"], "Brown/bands")
    add("brown.edu", "2025", "subsections", [None] * 8, "Brown/cds")
    for y in jhu_i3.DOCS:
        for k in TYPES:
            add("jhu.edu", y, k, data["JHU"]["facts"][y][k], "JHU/" + y)
    return intervals, checks


def dartmouth(d, urls):
    rows = [["统计期", "类别", "D-Plan 或地点", "Class 原标签", "人数", "状态", *REF]]
    key = "Dartmouth/census"

    def add(kind, title, label, counts):
        for term, n in zip(dp.TERMS, counts, strict=True):
            rows.append([term, kind, title, label, n, "原表值" if n is not None else "未印出数字", key, urls[key]])

    facts = d["facts"]
    for name, by_class in facts["by_plan"].items():
        for label, counts in by_class.items():
            add("原组小计" if label == "Total" else "分项", name, label, counts)
    for name, counts in facts["by_location"].items():
        add("地点核对", name, "Undergraduate Arts & Sciences", counts)
    add("合计", dp.TOTAL, None, facts[dp.TOTAL])
    return rows


def activities(d, urls):
    rows = [["统计期", "视图", "单位", "数值", "分部", "口径", "校级占比百分数", *REF]]
    facts = d["facts"]

    def add(year, view, unit, n, group, status, pct, source):
        key = "Brown/" + source
        rows.append([year, view, unit, n, group, status, pct, key, urls[key]])

    for y, i in zip(brown.YEARS, range(len(brown.YEARS)), strict=True):
        for level in brown.LEVELS:
            add(y, level, "人次", facts[level]["year_totals"][i], "University", "秋春主班", None, level)
        add(y, "Counts", "不同 CRN", facts["course_counts"]["year_totals"][i], "University",
            "全部课程层次", None, "course_counts")
        for area in brown.AREAS:
            r = facts["divisions"][y][area]
            add(y, "Counts", "不同 CRN", r["distinct_crn"], area, "全部课程层次", float(r["percent"]), "divisions")
    for level in brown.LEVELS:
        for area in brown.AREAS:
            add("2025-26", level, "人次", facts[level]["latest"][area], area, "秋春主班", None, level)
    for k, n in facts["cds"]["instructional_staff"].items():
        add("2025-fall", "I1", "人", n, "University", k, None, "cds")
    return rows


def progression(d, urls):
    counts = [["毕业群体", "视图", "课号", "计数", "计数口径", "四比例与计数", *REF]]
    stages = [["毕业群体", "视图", "课号", "选课时年级", "百分数", "状态", *REF]]
    compatibility = d["controls"]["displayed_count_compatible_with_percent"]
    for k, courses in bp.COURSES.items():
        source = "Cohort/" + k
        if k == "cs":
            counts.append(["2024–26", k, None, d["facts"][k]["cs_completers"], "CS 毕业者", "独立合计",
                           source, urls[source]])
        for code in courses:
            prefix = ["2024–26", k, code]
            ok = compatibility[k][code]
            scope = "毕业者修课人次" if k == "course" else "CS 毕业者中修读人数"
            counts.append([*prefix, d["facts"][k]["counts"][code], scope,
                           "未核比例" if ok is None else "算术相容" if ok else "不相容", source, urls[source]])
            shares = d["facts"].get(k + "/" + code)
            key = source if shares is None else source + "/" + code
            for i, stage in enumerate(bp.STAGES):
                stages.append([*prefix, stage, float(shares[i]) if shares else None,
                               "原始百分数" if shares else "标题不完整，未取占比", key, urls[key]])
    return counts, stages


def selected(urls):
    rows = [["学校", "秋季", "授课班", "已核附属班", "年份核对", "读取方式", "主班来源文件", *REF]]
    by_url = {url: k for k, url in urls.items()}
    for item in i3_latest.latest():
        url = item["source_url"]
        rows.append([item["school_id"], item["fall_year"], item["sections"], item["confirmed_subsections"],
                     "题干与页眉冲突" if item["header_year_conflict"] else "未见冲突",
                     "网页核读" if item["manual_web_read"] else "自动重读", item["source_file"], by_url[url], url])
    return rows


def as_sheets():
    data, manifest, urls = snapshot()
    intervals, checks = sections(data, urls)
    counts, stages = progression(data["Cohort"], urls)
    notes = [
        ["筛选入口", "范围", "使用限制"],
        ["逐校最新", "每校取审阅资料中最近一份主班七档完整且合计为正的 CDS I3。38 校为 2025 秋，另有 2024 和 2022 秋。",
         "共 41 个校级范围，不能视为同年数据。附属班未核时留空。页眉年份冲突按题干取期。"],
        ["班量档", "单位为班次。CDS 统计有本科生为学分选修的班，交叉挂牌不重复。主班与附属班独立计算。",
         "班内可能有研究生。在班人数不能推出开放席位或独立学生。JHU 2022 按题干含疫情转线上的课。"],
        ["班量核对", "按七档人数区间端点计算各类总人次界。左列为分档和，与校方总数比较。",
         "末档有班则没有有限上界。未填分档而合计为 0 时，保留原始 0 并暂停计算。"],
        ["Dartmouth 分季", "逐季选择分项，按校方 Class 原名及 D-Plan 状态列人数。分项、小计、地点和总计互为核对。",
         "含离校和未定。2025 秋 5,061 人，在 Hanover 4,319 人，常规注册另表为 4,653 人。不得跨季当作独立人数。"],
        ["Brown 修课", "Primary Meeting 秋春两季。修课人次按学生层次，CRN 按所有课程层次，I1 为教学人员。",
         "2020–21 含调整后的夏季。2025–26 分部 CRN 之和较校级多 1。不能用人数替代修课人次。"],
        ["Brown 课程及年级", "course 为毕业者修读，cs 为完成计算机专业的毕业者。按毕业届 2024–26 合并。百分数为 0 至 100。",
         "年级占比与图示计数不满足整数分母条件，禁止直接相乘。CSCI1300 标题截短，其四个占比保持空白。"],
        ["来源索引", "按来源编号查询原件。I3 历史及多校核对、学年分部、毕业群体分别取数。",
         "JHU 的原件哈希留空，所选值有独立摘要。没有个人数据、教师可授时段或逐人选课请求。"],
    ]
    return {
        "阅读说明": notes, "逐校最新": selected(urls), "班量档": intervals, "班量核对": checks,
        "Dartmouth 分季": dartmouth(data["Dartmouth"], urls),
        "Brown 修课": activities(data["Brown"], urls), "Brown 课程": counts, "Brown 年级": stages,
        "来源索引": manifest,
    }


def verify(sheets):
    manifest = sheets["来源索引"][1:]
    urls = {r[1]: r[-1] for r in manifest}
    check(len(urls) == len(manifest), "Coverage")
    used = set()
    for k, records in sheets.items():
        check(len(records) > 1 and all(len(row) == len(records[0]) for row in records), k)
        if k not in ("阅读说明", "来源索引"):
            for row in records[1:]:
                key, url = row[-2:]
                check(key in urls and urls[key] == url and url.startswith("https://"), key)
                used.add(key)
    check(set(urls) == used, "Unreferenced report")
    checked = {(r[0], int(r[1]), r[2]): r[4] if r[3] is not None else None for r in sheets["班量核对"][1:]}
    seen = set()
    for row in sheets["逐校最新"][1:]:
        school, year, sections_n, subsections_n = row[:4]
        check(school not in seen and sections_n == checked[(school, year, "授课班")] and
              subsections_n == checked[(school, year, "附属班")], school)
        seen.add(school)
    check(len(seen) == len(i3_latest.latest()), "Target institutions")
    return {title: len(records) - 1 for title, records in sheets.items()}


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
    parser.add_argument("--output", type=Path, default=Path("output/research/census_courses.xlsx"))
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    print(verify(as_sheets()) if args.check else export(args.output))


if __name__ == "__main__":
    main()
