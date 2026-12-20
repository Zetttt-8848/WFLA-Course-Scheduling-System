"""Reconstruct annual, entry, and co-enrollment evidence in a single workbook with explicit scopes."""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
import sys

from ..common import check
from . import e12, historical_bundles as hb, michigan_pair as mp, usc
from .audit import read

NOTES = [
    ["查看位置", "统计量与分母", "适用边界"],
    ["年度学分", "41 个 IPEDS 报告单位，2024 年 7 月至 2025 年 6 月。分子为修读学分时，分母为全年不重复本科人数。",
     "校历决定 FTE 折算分母，不代表本科课表所用学制。年度平均值不均分到学期。R 为实报，G 为生成。"],
    ["年度人数及核对", "含非学位与证书群体。每校 21 个 EFFYALEV 等级，核对 16 组三元关系。差额按总数减两分项。",
     "未见的等级行保持空白。秋季与全年覆盖人群不同，不能把差额当新增人数。"],
    ["USC 入学", "2026 秋入学群体，百分数原样保留。新生覆盖洛杉矶和华盛顿特区两个校区。艺术组名单的范围不同。",
     "转学表示入学方式。各组不能还原准确人数。转学表没有单列 OT，不用零填补。"],
    ["USC 工程与化工", "专业及教师人数含不同年份和继续就读口径。化工表的年级依据已完成学分。FT 和 PT 为全职和非全职在读。",
     "不合并为当期学院分母，不把专业代码当课程代码。教师类别和在岗数不能解释实际授课负荷。"],
    ["Michigan 共选", "注册处历史数据用于 2012 年论文，六个秋季合并。先分讲授形式，再核对同期实验。未同季包含只修讲授。",
     "studio 是单门整合课程。可分别修读的分母为 9,090。每周分钟为安排时长，教师跨形式不去重。"],
    ["匿名工程样本", "未披露学校的历史研究，仅供外部参考。按入学时数学课选出各五组。高频子集占 2,939 / 12,071。",
     "不归入 41 校。负荷表分母少 26，禁止分配。课程对仅限已列组合，一个组合产生多个对，不能加总作人头。"],
    ["来源索引", "原件列为整份文件的 SHA-256。数据包另附成员文件摘要。网站可能更新。阅读各批文档了解校验细节。",
     "两篇论文经网页读取，原件摘要留空。化工为手工抄录并锁定图片摘要。所有表均不含个人信息。"],
]
REF = ["来源编号", "公开原表"]
UNIT = ["学校", "UNITID"]
LEVEL = {2: "全部本科生", 3: "攻读学位或证书", 4: "其中首次入学", 5: "其中其他",
         11: "不攻读学位或证书", 19: "其他中的转入", 20: "其他中的继续就读"}
FORM = {"traditional": "常规讲授", "extra_time": "延时讲授", "separate_lab": "独立实验",
        "integrated_studio": "整合课程", "all": "原表合计"}
ANON = "匿名历史样本"


def snapshot():
    manifests = [["适用范围", "来源编号", "位置或表名", "查阅日 UTC", "原件摘要", "成员摘要", "所选数据摘要", "公开原表"]]
    data, urls = {}, {}

    def record(school, key, label, source):
        check(key not in urls, key)
        urls[key] = source["url"]
        manifests.append([school, key, label, date.fromisoformat(source["accessed_utc"]),
                          source["observed_sha256"], source.get("member_sha256"), source.get("selected_sha256"),
                          source["url"]])

    for mod, label, scope in ((e12, "E12", "IPEDS 41 校"), (usc, "USC", "usc.edu"),
                              (mp, "Michigan", "umich.edu"), (hb, "Anonymous", ANON)):
        d = read(mod.FILE)
        mod.validate(d)
        data[label] = d
        for name, src in d["sources"].items():
            location = src.get("member", mod.FILE + " · " + name)
            if mod is mp:
                location = "Table 3.2 与 §§3.4.1–3.4.2"
            if mod is hb:
                location = "LAK 2014 · Tables 4, 5"
            record(scope, label + "/" + name, location, src)
    main = e12.census("sources.json")
    old = main["files"]["EF2024A"]
    record("IPEDS 41 校", "EF2024A", old["member"] + " · institutions.json", {
        "accessed_utc": main["extracted_utc"], "url": old["url"],
        "observed_sha256": old["sha256"], "member_sha256": old["member_sha256"]})

    def ref(key):
        return [key, urls[key]]
    return data, ref, manifests


def annual(data, ref):
    report = [[*UNIT, "主导校历", "全年本科", "修读学分时", "年学分时与人数之比", "折算除数", "学生估计 FTE",
               "学生原表 FTE", "原表标记", "原表减估计", "秋季本科", "全年减秋季", "可读等级", "可核等式",
               "不重复人头", "主导校历原表", "秋季人数原表", *REF]]
    grades = [[*UNIT, "就读状态", "入学身份", "EFFYALEV", "全年人数", "来源状态", *REF]]
    checks = [[*UNIT, "总数等级", "分项一等级", "分项二等级", "总数", "分项一", "分项二", "差额", "检查", *REF]]
    facts, fall = data["facts"], e12.fall_margins()
    for school, unit in data["crosswalk"].items():
        act = facts[e12.ACT][school]
        head = facts[e12.HEAD][school]
        ctl = data["controls"][school]
        cal = facts[e12.IC][school]["CALSYS"]
        report.append([school, unit, e12.LABELS[cal], head["2"], act["CDACTUA"], ctl["credit_hours_per_annual_ug"],
                       ctl["fte_divisor"], act["EFTEUG"], act["FTEUG"], act["XFTEUG"],
                       ctl["reported_minus_estimated_fte"], fall[school], ctl["annual_minus_fall_ug"],
                       ctl["observed_cells"], ctl["complete_equations"], ref("E12/" + e12.HEAD)[1],
                       ref("E12/" + e12.IC)[1], ref("EF2024A")[1], *ref("E12/" + e12.ACT)])
        for offset, label in [(0, "全体"), (20, "全职"), (40, "非全职")]:
            for level, group in LEVEL.items():
                n = head[str(level + offset)]
                grades.append([school, unit, label, group, level + offset, n, "R" if n is not None else "未见等级行",
                               *ref("E12/" + e12.HEAD)])
        for eq in e12.EQUATIONS:
            n, a, b = (head[str(k)] for k in eq)
            delta = n - a - b if None not in (n, a, b) else None
            checks.append([school, unit, *eq, n, a, b, delta, "缺行" if delta is None else "相符",
                           *ref("E12/" + e12.HEAD)])
    return {"年度学分": report, "年度人数": grades, "年度核对": checks}


def southern_california(data, ref):
    entry = [["入学群体", "入学期", "群体总数", "洛杉矶", "华盛顿特区", "学院或方向", "占比原文", "记录范围", *REF]]
    school = [["来源期", "统计范围", "类别或专业", "人数", "注释", *REF]]
    levels = [["学年", "就读状态", "已完成学分等级", "人数", "行总数", "四级合计减总数", *REF]]
    facts = data["facts"]
    for key, kind in [("first", "初入大学"), ("transfer", "转学")]:
        d = facts[key]
        for group in usc.PREFIXES:
            note = "原表列出"
            if group == "Arts":
                note = "列出 Kaufman" if key == "first" else "未列 Kaufman"
            if group not in d["percent"]:
                note = "未单列该项"
            entry.append([kind, data["entry"]["term"], d["new"], *(d["campuses"] or [None, None]),
                          group, d["percent"].get(group), note, *ref("USC/" + key)])
    for level, n in facts["viterbi"]["Fall 2025"].items():
        school.append(["Fall 2025", "全院", "本科" if level == "ug" else "研究生", n, "在读", *ref("USC/viterbi")])
    for key, label in [("ft_tenure_track", "全职 tenure track"), ("ft_rtpc", "全职 RTPC"),
                       ("including_pt_rtpc", "RTPC 含非全职")]:
        school.append(["未标年", "学院师资", label, facts["viterbi"]["faculty_undated"][key], "RTPC 两项包含",
                       *ref("USC/viterbi")])
    for key, group in data["engineering"].items():
        for field, n in facts[key].items():
            school.append([group["term"], group["scope"], field, n, "分项总计" if field == "Total" else "已列项目",
                           *ref("USC/" + key)])
    for term, rows in facts["chem_table"].items():
        for status, values in rows.items():
            for grade, n in zip(data["chem_columns"][:4], values[:4], strict=True):
                levels.append([term, status, grade, n, values[-1], sum(values[:4]) - values[-1],
                               *ref("USC/chem_table")])
    return {"USC 入学": entry, "USC 工程": school, "USC 化工": levels}


def michigan(data, ref):
    f, c = data["facts"], data["controls"]
    key = ref("Michigan/thesis")
    combos = [["讲授入学期", "形式", "讲授基数", "同季原表", "未同季", "同季核回", "同季占比（%）", "口径", *REF]]
    weekly = [["形式", "组件", "次数每周", "分钟", "分钟计量", "该形式总分钟", "期内教师数", "组合总分钟", *REF]]
    term = "2002–07 六秋"
    for k, (n, both, other) in f["lecture"].items():
        computed = c["implied_studio_same_term"] if both is None else None
        note = "单门整合" if both is None else "含整合课程" if k == "all" else "可分别注册"
        combos.append([term, FORM[k], n, both, other, computed, round(100 * (both or computed) / n, 6), note, *key])
    d = c["two_separate_courses"]
    combos.append([term, "可分别注册合计", d["lecture_denominator"], None, d["not_same_term"], d["same_term"],
                   round(100 * d["same_term"] / d["lecture_denominator"], 6), "两种讲授合并", *key])
    for k, components in f["weekly"].items():
        for name, n, length in components:
            weekly.append([FORM[k], name, n, length, "每次" if n else "一周合计，未给次数",
                           c["scheduled_minutes_per_week"][k], f["instructors"][k],
                           c["discrete_course_pair_scheduled_minutes"].get(k), *key])
    return {"Michigan 共选": combos, "Michigan 周负荷": weekly}


def external(data, ref):
    f, c = data["facts"], data["controls"]
    key = ref("Anonymous/paper")
    groups = [["范围", "起始数学", "表四人数", "五组频次", "未列频次", "表五超 13", "表五不超 13", "表五合计",
               "表四减表五", *REF]]
    patterns = [["范围", "起始数学", "频次", "首学期学分", "组件数", "本地组件缩写", "组件释义", *REF]]
    pairs = [["范围", "组件一", "名称一", "组件二", "名称二", "已列组合内频次", *REF]]
    for m in hb.MATH:
        n, listed = f["by_math"][m], c["visible_by_math"][m]
        load = f["load"][m]
        groups.append([ANON, hb.CODEBOOK[m], n, listed, n - listed, *load, sum(load), c["table4_minus_table5"][m], *key])
    for row in f["patterns"]:
        ids = row["components"]
        patterns.append([ANON, hb.CODEBOOK[row["math_stratum"]], row["frequency"], row["term_credits"],
                         len(ids), " ".join(ids), "、".join(hb.CODEBOOK[i] for i in ids), *key])
    for pair, n in c["pair_counts_visible_patterns_only"].items():
        a, b = pair.split("|")
        pairs.append([ANON, a, hb.CODEBOOK[a], b, hb.CODEBOOK[b], n, *key])
    return {"匿名首学期": groups, "匿名组合": patterns, "匿名组件对": pairs}


def as_sheets():
    data, ref, manifest = snapshot()
    return {"阅读说明": NOTES, **annual(data["E12"], ref), **southern_california(data["USC"], ref),
            **michigan(data["Michigan"], ref), **external(data["Anonymous"], ref), "来源索引": manifest}


def verify(sheets):
    manifest = sheets["来源索引"][1:]
    urls = {r[1]: r[-1] for r in manifest}
    check(len(urls) == len(manifest), "Duplicate sources")
    for name, data in sheets.items():
        check(len(data) > 1 and all(len(r) == len(data[0]) for r in data), name)
        if name not in ("阅读说明", "来源索引"):
            for row in data[1:]:
                check(urls.get(row[-2]) == row[-1] and row[-1].startswith("https://"), name)
                if name.startswith("匿名"):
                    check(row[0] == ANON, name)
    levels = {(r[0], r[4]): r[5] for r in sheets["年度人数"][1:]}
    summary = sheets["年度学分"][1:]
    check(len(summary) == len({r[0] for r in summary}) == 41 and len(levels) == 861, "Annual school count")
    for row in summary:
        check(levels[row[0], 2] == row[3] and row[3] - row[11] == row[12], row[0])
        check(row[15:18] == [urls[k] for k in ("E12/EFFY2025", "E12/IC2024", "EF2024A")], row[0])
    check(sum(r[2] for r in sheets["匿名组合"][1:]) == 2939 and
          sum(r[8] for r in sheets["匿名首学期"][1:]) == 26, "Anonymous evidence scope")
    return {title: len(table) - 1 for title, table in sheets.items()}


def export(path):
    from ....reports import export_book
    sheets = as_sheets()
    counts = verify(sheets)
    export_book(path, sheets)
    return counts


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf8")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, default=Path("output/research/census_load.xlsx"))
    p.add_argument("--check", action="store_true")
    opts = p.parse_args()
    print(verify(as_sheets()) if opts.check else export(opts.output))


if __name__ == "__main__":
    main()
