"""Export source-linked teaching, cross-unit demand, grouped requests and co-enrollment diagnostics."""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
import sys

from ..common import check
from .audit import read
from . import brown_overlap, cornell_cohort as cc, irvine_ease, mit_ocw, northwestern as nw
from . import unc_activity, unc_supervision

REF = ["来源编号", "公开原表"]
NOTES = [
    ["主题", "所列统计", "核对范围及缺口"],
    ["MIT 校内课", "OCW 历史学期。保留确数、含端点的上下界及严格上界。课内按分钟，预期总负荷按小时。",
     "学生每周时间与教师承担时长分开。跨校、旁听与本研混合分别注明。课表组件按原顺序列。"],
    ["UNC 年度", "夏季、秋、春全部层次。授课者包含兼职和非教师。年度接触课时每 50 分钟一单位，异步或缺时长可折算。",
     "工作计划教师与实际授课教师分母不同。年平均接触课时不可解释为未来可排课时。"],
    ["UNC 工作计划", "表 1、3、5 按原表分别保存。教学、研究创作、服务及临床为投入百分数，不重新归一。",
     "表 3、5 可有差异。层级合计与小计下属行重叠。跨表对照只列报告已核实范围内的差异。"],
    ["UNC 教学量", "表 4 正式教学班允许小数。2025–26 班数及学分时随开课单位。接触课时视身份按聘用部门或开课单位。",
     "原表横线保留为空。差额按直接子项可见和减印刷合计。空差额没有可用比较，不能按零处理。"],
    ["UNC 本科指导", "第 6 节覆盖本科研究、创作、实习或论文指导。比例按原文保留，助理受训人数另列。",
     "指导者及主席角色重叠。学校顶层可见行加总未去重，不能推断实际教授任意本科课的校级人数。"],
    ["Northwestern", "Evanston 本科生按开课院和学生院交叉，双学籍依原表单计。经济系 Field 是选修汇总。",
     "选课按人次。两种百分数分母不同，2026 春为常规注册结束时点。经济系五年报表未和跨院矩阵强行拼接。"],
    ["Cornell 学期", "2019 秋的三个人群相互嵌套。低学分和独立教学班计入，合上课及跨列合并，强制附属讨论班不独计。",
     "全校含研究生、专业及继续教育。本科组保留本研合上课，只计本科生。文理组限本院和跨院本科生物。旁听不详。"],
    ["Cornell 组合", "去重学生对同修至少一个单元。按人累计的课程对次数和按单元累计的学生对次数均按 k(k−1)/2 计算。",
     "两种外界根据标准差四舍五入和样本或总体定义推算，见 cornell_cohort.md。不能识别课程对代码或请求。"],
    ["Cornell 复列", "后续文 2019 同口径独立学生对与首文相差 2。2020 秋含面授部分的线下注册，三列共用同一批注册。",
     "2020 课程含研究生与非学位学生。两学年样本重叠。线下参与样本不代表全部教学形式的需求。"],
    ["Brown 分母", "2024–26 三届毕业时的计算机科学专业。两官方视图计数匹配，以四舍五入整数比例逐行核对分母。",
     "13 项均无法与 808 一致。范围只用于排除，不提供替代分母或共选推算。另有一课标题被截断而未选。"],
    ["UC Irvine", "EASE 限获选生物科学一年级。项目页未标入学届，按 2026–27 目录核对其列出课号的学分。",
     "组限不是班额。秋季还另选一门，学分未给。两项研究分母可能重叠，不能把历史人数套到当前组合。"],
    ["来源索引", "原表和已选数据的 SHA-256 摘要分列。相同 URL 可以对应不同页和口径。空原件摘要代表公开索引手核。",
     "所有读数均为历史或制度对照。无个人标识、实际全校选课请求或可衡量成功率的排课分母。百分数按 0–100。"],
]


def snapshot():
    data, urls = {}, {}
    index = [["学校", "来源编号", "定位", "查阅日 UTC", "原件摘要", "所选数据摘要", "公开原表"]]

    def put(d, tag, src, locator):
        check(tag not in urls, tag)
        urls[tag] = src["url"]
        index.append([d["school_id"], tag, locator, date.fromisoformat(src["accessed_utc"]),
                      src["observed_sha256"], src["selected_sha256"], src["url"]])

    for short, mod in [("MIT", mit_ocw), ("UNC", unc_activity), ("UNC6", unc_supervision),
                       ("NW", nw), ("Cornell", cc), ("Brown", brown_overlap), ("UCI", irvine_ease)]:
        d = read(mod.FILE)
        mod.validate(d)
        data[short] = d
        for name, src in d["sources"].items():
            locator = {
                "MIT": "OCW · " + name,
                "UNC": "Tables 1–4 · " + name, "UNC6": "Table 5 + Section 6 · " + name,
                "NW": "Data Book 表 4.01 全两页" if name == "cross" else "经济系第 1、4、5 页",
                "Cornell": d.get("sources_by_page", {}).get(name), "Brown": "Course View · " + name,
                "UCI": d.get("locators", {}).get(name),
            }[short]
            put(d, short + "/" + name, src, locator)
    put(data["Brown"], "Brown/CS", data["Brown"]["reference_source"], "Concentration View · CS")
    for year, src in data["UNC"]["sources"].items():
        check(src["observed_sha256"] == data["UNC6"]["sources"][year]["observed_sha256"], year)

    def ref(key):
        return [key, urls[key]]

    return data, ref, index


def cambridge(d, ref):
    summary = [["课号", "学期", "层次", "学生范围", "确数", "下界含", "上界含", "上界不含", "每周课内分钟",
                "学期课内分钟", "预期每周总小时", "大纲核对", *REF]]
    details = [["课号", "学期", "组件顺序", "每周次数", "每次分钟", "学期次数", "每周分钟", "独立大纲", *REF]]
    roles = [["课号", "学期", "讨论班数", "每班上限", "主讲带班", "另一人带班", "历史上限和", "上限减人数",
              "主讲周分钟", "另一人周分钟", "全部周分钟", *REF]]
    for code, term in d["course_terms"].items():
        f, c = d["facts"][code], d["controls"][code]
        src = ref("MIT/" + code)
        matched = c["syllabus_meeting_match"]
        summary.append([code, term, d["course_levels"][code], d["scope"][code], *f["enrollment"],
                        c["weekly_class_minutes"], c["term_class_minutes"], f["expected_week_hours"],
                        "相符" if matched else "未独立复核", *src])
        link = ref("MIT/" + code + "/syllabus")[1] if matched else None
        for pos, (weekly, length, count) in enumerate(f["weekly_components"], 1):
            details.append([code, term, pos, weekly, length, count, weekly*length, link, *src])
        if f["contact_only_minutes"] is not None:
            details.append([code, term, None, None, None, None, f["contact_only_minutes"], link, *src])
        if "recitation" in f:
            a, b = f["recitation"], c["recitation"]
            roles.append([code, term, a["section_count"], a["cap_each"], a["taught_by_lecture_instructor"],
                          a["taught_by_other_instructor"], b["combined_historical_ceiling"], b["ceiling_minus_course_count"],
                          *b["weekly_scheduled_minutes_for_two_teaching_roles"], b["section_minutes_in_all_meetings_per_week"],
                          *src])
    return {"MIT 课堂": summary, "MIT 组件": details, "MIT 分班": roles}


def label(path):
    return " / ".join(path) or "University Total"


def level(row):
    return [row["page"], "汇总" if row["aggregate"] else "分项", label(row["path"]), row["printed_label"]]


def carolina(d, s, ref):
    years = [["学年", "授课者去重", "工作计划人数", "教学班", "学生学分时", "接触课时", "人均接触课时",
              "第六节正文", "顶层教师和", "教师和减正文", "可见本科指导和", "缺顶层指导", "缺末级指导行",
              "表二页", "另见表五及第六节", *REF]]
    cols = ["页码", "层级", "单位路径", "行名或分组"]
    plans = [["学年", "表号", *cols, "交计划人数", "教学 %", "研究创作 %", "服务 %", "临床 %", "总计 %",
              "四项和减100", *REF]]
    sections = [["学年", *cols, "教学班", "学生学分时", "接触课时", "横线数", *REF]]
    teaching = [["学年", *cols, "教师分母", "本科指导", "原表本科 %", "硕士主席", "原表硕士 %", "博士主席",
                 "原表博士 %", "教学助理受训", "研究助理受训", "空白项数", *REF]]
    gaps = [["学年", "表号", "单位路径", "核对字段", "直接子项", "子项缺失", "已见和减原表", "核对方式", *REF]]
    compare = [["学年", "单位路径", "核对项", "来源甲", "甲值", "来源乙", "乙值", "甲减乙", "另见乙表", *REF]]
    external = [["学年", "单位", "财政年", "项目数", "估算小时", "原表页", "纳入汇总计算", *REF]]
    for year, f in d["facts"].items():
        g, a, b = s["facts"][year], d["controls"][year], s["controls"][year]
        src, other = ref("UNC/" + year), ref("UNC6/" + year)
        pages = d["source_pages"][year]
        years.append([year, f["unique_instructors"], f["workplan_population"], *f["institution"],
                      a["annual_contact_hours_per_unique_instructor"], g["section6_population_text"],
                      b["section6_faculty_row_sum"], b["faculty_rows_minus_section6_intro"],
                      b["ug_supervision_sum_visible_top_rows"], ", ".join(b["ug_missing_top_rows"]) or "无",
                      b["ug_missing_leaf_rows"], pages["table2"], other[1], *src])
        for k in ["table1", "table3"]:
            for unit, values in f[k].items():
                desc = "原表分组" if k == "table1" else "学校或分部"
                plans.append([year, k, pages[k], desc, unit, unit, *values, sum(values[1:5])-100, *src])
        for line in g["table5"]:
            vals = line["values"]
            plans.append([year, "table5", *level(line), *vals, sum(vals[1:5])-100, *other])
        for line in f["table4"]:
            vals = line["values"]
            sections.append([year, *level(line), *vals, vals.count(None), *src])
        for line in g["teaching"]:
            vals = line["values"]
            teaching.append([year, *level(line), *vals, vals.count(None), *other])
        for line in a["table4_reconciliations"]:
            for name, blanks, delta in zip(d["activity_columns"], line["missing_child_counts"],
                                           line["sum_observed_minus_printed"], strict=True):
                gaps.append([year, "table4", label(line["path"]), name, line["child_count"], blanks, delta,
                             "全部核对", *src])
        for line in b["table5_aggregates"]:
            gaps.append([year, "table5", label(line["path"]), "workplans", line["child_count"], 0,
                         line["sum_minus_printed"], "全部核对", *other])
        for line in b["aggregate_checks"]:
            for field, detail in line["exceptions"].items():
                gaps.append([year, "第六节", label(line["path"]), field, line["children"],
                             detail["missing_children"], detail["visible_sum_minus_published"], "仅异常与缺项", *other])
        for row in b["table3_vs_table5"]:
            for name, val_a, val_b in zip(s["table5_columns"], row["table3"], row["table5"], strict=True):
                if val_a != val_b:
                    compare.append([year, label(row["path"]), name, "表3", val_a, "表5", val_b,
                                    val_a - val_b, other[1], *src])
        for name, item in f["narrative_differences"].items():
            val = item["narrative_percent"]
            key, = set(item) - {"narrative_percent"}
            compare.append([year, name, key, "正文", val, "表3", item[key], val - item[key], src[1], *src])
        adj = f["government_supplement"]
        if adj:
            external.append([year, "Government", adj["basis_fy"], adj["programs"], adj["estimated_hours"],
                             pages["government_note"], "不重复加入", *src])
    return {"UNC 年度": years, "UNC 工作计划": plans, "UNC 教学量": sections, "UNC 本科指导": teaching,
            "UNC 加总核对": gaps, "UNC 跨表核对": compare, "UNC 另报活动": external}


def evanston(d, ref):
    schools = [["学年", "开课学院", "学生归属学院", "是否跨院", "选课人次", "归属院分母", "占归属院 %",
                "开课院分母", "占开课院 %", *REF]]
    econ = [["学年", "学季", "原表 ECON", "观察口径", "选课人次", "开设数", "学季总人次", "学季总开设", *REF]]
    yearly = [["学年", "全年人次", "全年开设数", "Field 开设", "Field 平均规模", "独立预测", "人次减预测",
               "春季时点", *REF]]
    x = d["facts"]["cross"]
    for i, school in enumerate(d["schools"]):
        for j, home in enumerate(d["schools"]):
            schools.append([d["cross_period"], school, home, "跨院" if i != j else "同院", x["counts"][i][j],
                            x["column_totals"][j], float(x["percent_of_column"][i][j]), x["row_totals"][i],
                            float(x["percent_of_row"][i][j]), *ref("NW/cross")])
    f, c = d["facts"]["econ"], d["controls"]["econ"]
    for year, line in f["years"].items():
        ctrl = c["years"][year]
        latest = year == "2025-26"
        when = "常规注册结束" if latest else "退课截止"
        yearly.append([year, line["annual"]["Total"], ctrl["annual_offerings"], *line["field_offerings_and_mean"],
                       f["annual_forecast_2025_26"] if latest else None,
                       c["observed_minus_forecast_2025_26"] if latest else None, when, *ref("NW/econ")])
        for term in nw.TERMS:
            for code in nw.PROFILE[term]:
                econ.append([year, term, code, when if term == "Spring" else "报告未在此细分", *line[term][code],
                             line[term]["Total"], ctrl["quarter_offerings"][term], *ref("NW/econ")])
    return {"西北大学跨院": schools, "经济系学季": econ, "经济系年度": yearly}


def ithaca(d, ref):
    study = [["学期", "样本", "学生", "教学单元", "修课人次", "独立学生对", "人均不同同学", "选课均值", "选课 SD",
              "选课中位", "规模均值", "规模 SD", "规模中位", "规模 P90", "百至199人单元", "至少200人单元",
              "原表同学均值", "原表同学 SD", "原表同学中位", *REF]]
    majors = [["学期", "样本", "大类", "原表 %", *REF]]
    intervals = [["学期", "样本", "课程对次数下界", "课程对次数上界", "学生对次数下界", "学生对次数上界",
                  "额外同班次数下界", "额外同班次数上界", *REF]]
    compare = [["学期", "学生范围", "学生", "面授单元", "修课人次", "独立学生对", "首文独立对", "后文减首文",
                "另见首文", *REF]]
    f, c = d["facts"], d["controls"]
    for key, row in f["study"].items():
        x = c["study"][key]
        base, src = [d["term"], key], ref("Cornell/study")
        study.append([*base, row["students"], row["classes"], row["registrations"], row["unique_pairs"],
                      x["mean_unique_peers"], float(row["mean_load"]), float(row["sd_load"]), row["median_load"],
                      float(row["mean_class"]), float(row["sd_class"]), row["median_class"], row["p90_class"],
                      row["classes_100_199"], row["classes_200_plus"], float(row["mean_coenrolled"]),
                      float(row["sd_coenrolled"]), row["median_coenrolled"], *src])
        for name, pct in zip(d["major_order"], row["major_percent"], strict=True):
            majors.append([*base, name, float(pct), *src])
        intervals.append([*base, *x["class_pair_registrations_bounds"], *x["student_pair_occurrences_bounds"],
                          *x["extra_occurrences_beyond_unique_bounds"], *src])
    for key, row in f["followup"].items():
        first = key == cc.FOLLOW[0]
        compare.append(["Fall 2019" if first else "Fall 2020", key, row["students"], row["classes"],
                        row["registrations"], row["unique_pairs"], f["study"]["all"]["unique_pairs"] if first else None,
                        c["2019_unique_pairs_followup_minus_study"] if first else None,
                        ref("Cornell/study")[1] if first else None, *ref("Cornell/followup")])
    return {"Cornell 学期": study, "Cornell 大类": majors, "Cornell 组合": intervals, "Cornell 复列": compare}


def providence(d, ref):
    out = [["毕业年", "课号", "两表人数", "课程视图 %", "专业视图总数", "必要分母下界", "必要分母上界", "兼容",
            "专业视图", *REF]]
    for code, f in d["facts"].items():
        c = d["controls"]["details"][code]
        out.append(["2024–26", code, f["cs_count"], f["printed_percent"], d["controls"]["displayed_total"],
                    *c["diagnostic_denominator_range"], "是" if c["displayed_total_compatible"] else "否",
                    ref("Brown/CS")[1], *ref("Brown/" + code)])
    return {"Brown 分母": out}


def irvine(d, ref):
    plan = [["项目", "入学届", "学季", "已列课号", "目录年", "目录学分", "项目内合计", "另列选课数",
             "组人数上限", "研讨周分钟", "目录", *REF]]
    research = [["材料", "观察入学届", "样本", "EASE", "非 EASE", "分组数", "平均组人数", "描述组人数",
                 "全年共修门数", "所指人群", "原文占比 %", "复算占比 %", *REF]]
    f, c = d["facts"], d["controls"]
    prog = f["program"]
    for q, codes in prog["courses"].items():
        for code in codes:
            course = "bio" if code.startswith("BIO SCI") else "chem"
            plan.append(["EASE", "未标", q, code, d["catalogue"], f[course]["units"][code],
                         c["conditional_program_units"][q], prog["additional_fall_courses"] if q == "Fall" else None,
                         prog["cohort_limit"], prog["seminar_weekly_minutes"] if code == "BIO SCI 2D" else None,
                         ref("UCI/" + course)[1], *ref("UCI/program")])
    a, b = f["article"], f["thesis"]
    research.append(["2019 论文", "未给", a["first_year"], a["ease"], a["not_ease"], a["cohorts"],
                     c["historical_group_mean"], a["typical_group_size"], a["majority_annual_course_count"],
                     "多数参与者", float(a["reported_percent"]), c["historical_percent_recomputed"],
                     *ref("UCI/article")])
    research.append(["UCI 学位论文", "2016 和 2017", b["biological_sciences_students"], None, None, None,
                     None, b["nominal_group_size"], b["shared_annual_courses"], "分组说明", None, None, *ref("UCI/thesis")])
    return {"UCI 分组路径": plan, "UCI 样本": research}


def as_sheets():
    d, ref, index = snapshot()
    return {"阅读说明": NOTES, **cambridge(d["MIT"], ref), **carolina(d["UNC"], d["UNC6"], ref),
            **evanston(d["NW"], ref), **ithaca(d["Cornell"], ref), **providence(d["Brown"], ref),
            **irvine(d["UCI"], ref), "来源索引": index}


def verify(sheets):
    manifest = sheets["来源索引"][1:]
    urls = {r[1]: r[-1] for r in manifest}
    check(len(urls) == len(manifest), "Duplicate source key")
    for title, matrix in sheets.items():
        check(len(matrix) > 1 and len(set(matrix[0])) == len(matrix[0]) and
              all(len(row) == len(matrix[0]) for row in matrix), title)
        if title not in ("阅读说明", "来源索引"):
            for row in matrix[1:]:
                check(row[-1].startswith("https://") and urls[row[-2]] == row[-1], title)
                for cell in row:
                    if isinstance(cell, str) and cell.startswith("https://"):
                        check(cell in urls.values(), "Secondary source")
    x = sheets["西北大学跨院"][1:]
    check(len({(r[1], r[2]) for r in x}) == 36 and sum(r[4] for r in x) == 113235 and
          sum(r[4] for r in x if r[3] == "跨院") == 32999, "Northwestern")
    for row in sheets["经济系年度"][1:]:
        parts = [r for r in sheets["经济系学季"][1:] if r[0] == row[0]]
        check(len(parts) == 24 and [sum(r[i] for r in parts) for i in (4, 5)] == row[1:3], row[0])
    for row in sheets["UNC 年度"][1:]:
        totals, = [r[5:8] for r in sheets["UNC 教学量"][1:] if r[0] == row[0] and r[3] == "University Total"]
        check(totals == row[3:6] and row[8] - row[7] == row[9], row[0])
    check(all(r[7] == "否" for r in sheets["Brown 分母"][1:]), "Brown denominator")
    for quarter in irvine_ease.PLAN:
        items = [r for r in sheets["UCI 分组路径"][1:] if r[2] == quarter]
        check(sum(row[5] for row in items) == items[0][6], quarter)
    return {title: len(matrix) - 1 for title, matrix in sheets.items()}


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
    p.add_argument("--output", type=Path, default=Path("output/research/census_activity.xlsx"))
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    print(verify(as_sheets()) if args.check else export(args.output))


if __name__ == "__main__":
    main()
