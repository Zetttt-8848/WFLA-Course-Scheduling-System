"""Traceable school-level enrollment and faculty tables. Never a demand denominator."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from pathlib import Path

from . import campus_reports, cds, cds_extension, detail, periods, review, uc
from .source import read


def progress_rows():
    """Only new supplementary records. Earlier batches are in university.inventory."""
    reports = read("campus_reports.json")
    campus_reports.verify(reports)
    for report in reports:
        school, data = report["school_id"], report["data"]
        if school == "tufts.edu":
            coverage = {2024: dict(schools=len(data["schools"]),
                                   subunits=sum(len(x["rows"]) for x in data["schools"].values()),
                                   faculty_unique=data["university_unique"][-1],
                                   ase_unique=data["ase_unique"][-1])}
        elif school == "duke.edu":
            coverage = {2025: dict(regular=data["regular_total"], faculty=data["faculty_total"])}
        elif school == "umich.edu":
            values = data["by_pdf_page"]
            coverage = {year: {k: values[k][i] for k in
                                ("tenure_line_total", "regular_instructional_total", "faculty_total")}
                        for i, year in enumerate(data["years"])}
        elif school == "northwestern.edu":
            coverage = {r["fall_year"]: dict(evanston_schools=len(r["evanston"]),
                                              undergraduates=r["undergraduate_total"],
                                              local_minus_reference=r["local_minus_reference"])
                        for r in data["years"]}
        else:
            raise ValueError(school)
        for year, observed in coverage.items():
            yield dict(school_id=school, term=f"{year}-fall", scenario_id="campus_" + report["subject"],
                       run_id="campus-reports-v1", evidence_type="real_partial", coverage=observed,
                       status="reference_only", blocker="no_requested_courses_or_available_teaching_hours",
                       artifact_path="university/census/campus_reports.json")

    rows = read("cds_extension.json")
    cds_extension.verify(rows, read("cds_extension_sources.json"))
    for row in rows:
        counts = {k: v for k, v in row.items() if k not in ("school_id", "edition")}
        if row["school_id"] == "upenn.edu":
            counts["B1_scope"] = "traditional degree-seeking only"
        yield dict(school_id=row["school_id"], term="2025-fall", scenario_id="population_statistics",
                   run_id="cds-extension-v1", evidence_type="real_partial", coverage=counts,
                   status="reference_only", blocker="not_term_enrollment_requests",
                   artifact_path="university/census/cds_extension.json")
    yield from review.progress_rows()
    yield from periods.progress_rows()


def source(row, series, basis, *, link=None):
    return dict(school_id=row["school_id"], series=series, basis=basis,
                retrieved=row.get("extracted_utc", row.get("checked_utc")), url=link or row["url"])


def cell(src, year, group, panel, unit, item, field, value, locator, notes, *, metric="人"):
    """One report coordinate. Repeated totals and unknown cells are retained."""
    allowed = (int, float) if metric == "FTE" else (int,)
    if group not in ("enrollment", "staff") or (value is not None and
                                               (type(value) not in allowed or value < 0)):
        raise ValueError((src, item, field, value))
    if not src["url"].startswith("https://") or not src["retrieved"] or not locator or not notes:
        raise ValueError((src, item))
    return dict(**src, year=year, group=group, panel=panel, unit=unit, item=item, field=field,
                value=value, metric=metric, status="空白或未列" if value is None else "校表数值",
                locator=locator, notes=notes)


def mit_rows():
    from . import mit
    rows = read("mit_enrollment.json")
    mit.validate(rows)
    for report in rows:
        year = int(report["term"].split()[1])
        for kind in ("primary", "secondary"):
            data = report[kind]
            src = source(report, "MIT Registrar", report["term"], link=report["sources"][kind]["url"])
            primary = kind == "primary"
            note = "第一专业。联合项目重复行已剔除" if primary else "第二专业登记。不能增加全校独立人数"
            metric = "人" if primary else "登记"
            for program in data["programs"]:
                addr = f"HTML 表 1，行 {program['source_row']}"
                if program["duplicate_rows"]:
                    addr += "，另列行 " + ", ".join(str(i["source_row"]) for i in program["duplicate_rows"])
                label = f"{program['code']} · {program['title']}"
                for field, value in {**program["by_year"], "total": program["total"]}.items():
                    yield cell(src, year, "enrollment", kind, program["school"], label,
                               field if field == "total" else "Y"+field, value, addr, note, metric=metric)
            for field, value in {**data["by_year"], "total": data["total"]}.items():
                loc = "First Year" if field == "1" else "Grand Total"
                yield cell(src, year, "enrollment", kind, "全校", "本科",
                           field if field == "total" else "Y"+field, value, "HTML 表 1，"+loc, note, metric=metric)
            if primary:
                yield cell(src, year, "enrollment", kind, "全校", "Undesignated Sophomores", "Y2",
                           data["undesignated_sophomores"], "HTML 表 1，同名行", "已包含在二年级总人数")
                for field in ("graduates", "students_total"):
                    yield cell(src, year, "enrollment", kind, "全校", "Grand Total", field, data[field],
                               "HTML 表 1，末行", "校方主表人数")


def georgia_rows():
    from . import gatech
    rows = read("gatech.json")
    gatech.validate(rows)
    for report in rows:
        year = int(report["term"].split()[1])
        src = source(report, "Georgia Tech Fact Book", report["term"])
        pages = {key: f"PDF p.{n}" for key, n in report["pdf_pages"].items()}
        enroll = report["enrollment"]
        for field in ("undergraduates", "graduates", "students_total"):
            yield cell(src, year, "enrollment", "enrollment", "全校", "全校", field,
                       enroll[field], pages["by_standing"], "末列秋季人数")
        for kind, note in (("by_standing", "按累计学分分级。另列双重注册及特殊本科生"),
                           ("by_college", "只取本科。未攻读学位者等另列")):
            for unit, value in enroll[kind].items():
                yield cell(src, year, "enrollment", kind, unit, "本科", "total", value, pages[kind], note)
        faculty = report["faculty"]
        note = "校方 Faculty，含学院直属单位。不得和 Tenured/Tenure-Track 重复相加"
        for unit, info in faculty["units"].items():
            for dept, count in [*info["departments"].items(), ("合计", info["total"])]:
                yield cell(src, year, "staff", "Faculty", unit, dept, "total", count, pages["faculty"], note)
        yield cell(src, year, "staff", "Faculty", "全校", "合计", "total", faculty["total"], pages["faculty"], note)
        tenure = report["tenure"]
        for unit, counts in [*tenure["units"].items(), ("全校", tenure["totals"])]:
            for field, value in counts.items():
                yield cell(src, year, "staff", "Tenured/Tenure-Track", unit, "学院或总计", field, value,
                           pages["tenure"], "只取终身及终身轨，按学院与职级")


def cds_rows():
    rows, sources = read("cds.json"), read("cds_sources.json")
    cds.validate(rows, sources)
    extra, more = read("cds_extension.json"), read("cds_extension_sources.json")
    cds_extension.verify(extra, more)
    rows += extra
    sources += more
    by_school = {r["school_id"]: r for r in sources}
    for record in rows:
        ref = by_school[record["school_id"]]
        if record["school_id"] == "upenn.edu":
            src = source(ref, f"CDS {record['edition']}", ref["B1_as_of"], link=ref["files"][0]["url"])
            for name in ("b2_degree_seeking", "b2_undergraduates"):
                yield cell(src, 2025, "enrollment", "B2", "校方 CDS", "B2", name, record[name],
                           "PDF p.5 B2 TOTAL", "B2 总数大于 B1 传统学位项目人数")
        for name in cds.COLUMNS:
            staff = name.startswith("instructional")
            attendance = name.startswith("undergraduates_")
            code = "I1" if staff else "B1"
            url = ref["files"][-1 if staff else 0]["url"]
            src = source(ref, f"CDS {record['edition']}", ref[code+"_as_of"], link=url)
            if ref["layout"] == "xlsx":
                loc = "CDS-I I21:K21" if staff else ("CDS-B C18:E18、C26:E26" if attendance else "CDS-B C51:C53")
            else:
                page = ref["I1_page" if staff else "B1_attendance_page" if attendance else "B1_totals_page"]
                if ref["school_id"] == "georgetown.edu" and name == "undergraduates":
                    page = ref["B1_attendance_page"]
                loc = f"PDF p.{page} " + ("行 A" if staff else "FT/PT 分项" if attendance else "合计")
            note = "教学人员，按 CDS 定义。 " if staff else "在读人数。 "
            yield cell(src, 2025, "staff" if staff else "enrollment", code, "校方 CDS", code, name,
                       record[name], loc, note+ref["note"])


def uc_rows():
    rows, refs = read("uc.json"), read("uc_sources.json")
    uc.verify(rows, read("uc_differences.json"))
    for row in rows:
        year = row["fall_year"]
        annual = refs[str(year)]
        src = source(row, "UC Annual Financial Report", annual["report_year"], link=annual["url"])
        for field in ("undergraduates", "graduates", "students_total"):
            loc = f"PDF pp.{annual['pages'][0]}–{annual['pages'][1]}"
            yield cell(src, year, "enrollment", annual["table"], row["campus"], "Fall Enrollment", field,
                       row[field], loc, "未经审计。校区人数不含 University Extension 注册人次")
        if row["residency"]:
            ref = refs["residency"]
            src = source(row, "UC Accountability Report", f"Fall {year}", link=ref["url"])
            for kind, count in row["residency"].items():
                yield cell(src, year, "enrollment", "Residency", row["campus"], "本科", kind, count,
                           ref["sheet"]+" "+ref["campus_cells"], "2026 报告中明确标注的 2024 秋分项")


PANEL_NOTES = {
    ("columbia.edu", "enrollment"): "三所本科学院，含证书和非学位项目，不能替代学士人数",
    ("columbia.edu", "staff"): "全职教师。含医疗中心。Tenure of title 单独列示",
    ("northwestern.edu", "staff"): "两张分表分别使用。含临床和研究岗位，空白保留",
    ("princeton.edu", "enrollment"): "年级表与三四年级专业表分开。后者不含访学和非学位学生",
    ("vanderbilt.edu", "enrollment"): "四院年级合计未含交换、临时及 DUS 学生，见 summary",
    ("wfu.edu", "enrollment"): "包含 WFU 与非 WFU 的海外项目。非 FTE",
    ("wustl.edu", "enrollment"): "第十周。学院与学位层次两表不能重复相加",
}


def detail_rows():
    rows = read("detail.json")
    detail.verify(rows)
    for report in rows:
        activity = report["subject"]
        src = source(report, "校方分项", report["basis"])
        note = PANEL_NOTES[report["school_id"], activity]
        for name, panel in report["panels"].items():
            for unit, values in [*panel["rows"].items(), ("分表合计", panel["total"])]:
                for field, value in zip(panel["columns"], values, strict=True):
                    yield cell(src, 2025, activity, name, unit, name, field, value,
                               f"PDF p.{panel['pdf_page']}", note)


def tufts_cells(report):
    src = source(report, "Tufts Fact Book", report["basis"])
    data = report["data"]
    for unit, block in data["schools"].items():
        for label, cells in [*block["rows"].items(), ("学院合计", block["total"])]:
            loc = block["pdf_pages"][0]
            if unit == "Arts & Sciences" and label in {"Environmental Studies", "Film & Media Studies",
                                                       "Graduate Arts & Sciences", "SMFA", "学院合计"}:
                loc = 2
            for field, value in zip(data["columns"], cells, strict=True):
                yield cell(src, 2024, "staff", "Rank and tenure", unit, label, field, value,
                           f"PDF p.{loc}", "含跨院合聘。不能跨院相加计算独立人数", metric="院内人数")
    for label, page, values, fields in (
            ("Arts, Sciences & Engineering", 2, data["ase_unique"], data["columns"]),
            ("University", 17, data["university_unique"], data["columns"]),
            ("University", 18, data["university_t_tt_ntt_total"], ["T", "TT", "NTT", "total"])):
        for field, value in zip(fields, values, strict=True):
            yield cell(src, 2024, "staff", "Tenure totals" if page == 18 else "Rank and tenure", label,
                       "独立人数", field, value, f"PDF p.{page}", "原表去除联合聘任，详见原注及定义")


def report_rows():
    rows = read("campus_reports.json")
    campus_reports.verify(rows)
    for report in rows:
        school, data = report["school_id"], report["data"]
        src = source(report, "校方跨表", report["basis"])
        if school == "tufts.edu":
            yield from tufts_cells(report)
        elif school == "umich.edu":
            for n, (field, values) in enumerate(data["by_pdf_page"].items(), 1):
                for year, value in zip(data["years"], values, strict=True):
                    yield cell(src, year, "staff", "Faculty headcount", "Ann Arbor", "Total", field, value,
                               f"PDF p.{n}", "各年 11-01。常规教学含临床。总数含研究、荣休及其他类别")
        elif school == "duke.edu":
            for panel, values in data.items():
                if panel == "columns":
                    continue
                fields = data["columns"] if isinstance(values, list) else ["total"]
                for field, value in zip(fields, values if isinstance(values, list) else [values], strict=True):
                    yield cell(src, 2025, "staff", "Faculty and Staff", "全校", panel, field, value,
                               "PDF p.5", "不含 Duke University Health System 雇员")
        elif school == "northwestern.edu":
            for obs in data["years"]:
                year = obs["fall_year"]
                note = "不含 Specials 和 Auditors。2026 秋在春季报送前可能修订"
                parts = [*obs["evanston"].items(), ("Evanston total", obs["evanston_total"]),
                         ("School of Professional Studies", obs["professional_studies"])]
                for unit, values in parts:
                    for field, count in zip(data["columns"], values, strict=True):
                        yield cell(src, year, "enrollment", "T3.01", unit, "本科", field, count,
                                   "PDF p.1", note)
                yield cell(src, year, "enrollment", "T3.01", "全校", "本科", "total",
                           obs["undergraduate_total"], "PDF p.3", note)
        else:
            raise ValueError(school)


def reviewed_rows():
    reports = read("review.json")
    review.verify(reports)
    for report in reports:
        src = source(report, report["series"], report["as_of"])
        for panel in report["panels"]:
            for unit, cells in panel["rows"].items():
                for field, value in zip(panel["columns"], cells, strict=True):
                    record = cell(src, report["fall_year"], report["subject"], panel["name"], unit,
                                  panel["name"], field, value, panel["locator"], panel["note"],
                                  metric=panel["metric"])
                    if not report["raw_sha256"] and value is not None:
                        record["status"] = "校表核读，原件未锁定"
                    yield record


def period_rows():
    reports = periods.period_rows()
    periods.verify(reports)
    for report in reports:
        for panel in report["panels"]:
            term = panel["term"]
            ref = source(report, report["series"], term)
            # Do not convert an academic/fiscal year to a fall census.
            period = int(term[:4]) if term.endswith("-fall") else term
            for label, cells in panel["rows"].items():
                for field, value in zip(panel["columns"], cells, strict=True):
                    record = cell(ref, period, panel["subject"], panel["table"], label, panel["table"],
                                  field, value, panel["locator"], panel["note"])
                    if not report["raw_sha256"]:
                        record["status"] = "校表核读，原件未锁定"
                    yield record


def observations():
    for series in (mit_rows, georgia_rows, cds_rows, uc_rows, detail_rows, report_rows, reviewed_rows,
                   period_rows):
        yield from series()


FIELDS = {
    "school_id": "school_id", "year": "秋季年份或原报告期", "group": "学生或教师", "panel": "分表",
    "unit": "学院或原表行", "item": "项目或指标", "field": "列或统计项", "value": "数值",
    "metric": "单位", "status": "证据", "series": "系列", "basis": "原表日期依据",
    "locator": "原表定位", "notes": "对象与限制", "retrieved": "提取日 UTC", "url": "校方原表",
}


def reference_index():
    refs = {}
    for item in periods.period_rows():
        refs[item["url"]] = (item["raw_sha256"], "periods.json", item["url"], None,
                             "文件" if item["raw_sha256"] else "人工核读，未锁原件")
    for item in read("review.json"):
        refs[item["url"]] = (item["raw_sha256"], "review.json", item["url"], None,
                             "文件" if item["raw_sha256"] else "人工核读，未锁原件")
    for name in ("cds_sources", "cds_extension_sources"):
        for item in read(name+".json"):
            for file in item["files"]:
                refs[file["url"]] = (file["sha256"], name+".json", item["publisher"],
                                     item.get("published_share"), "文件")
    for name, key in (("detail", "sha256"), ("campus_reports", "sha256"), ("gatech", "pdf_sha256")):
        for item in read(name+".json"):
            refs[item["url"]] = (item[key], name+".json", item["url"], None, "文件")
    for item in read("uc_sources.json").values():
        refs[item["url"]] = (item["sha256"], "uc_sources.json", item.get("publisher", item["url"]),
                             None, "文件")
    for year in read("mit_enrollment.json"):
        for kind in ("primary", "secondary"):
            item = year["sources"][kind]
            refs[item["url"]] = (item["table_sha256"], "mit_enrollment.json", item["url"], None, "HTML 表 1")
    return refs


def validate(rows):
    refs = reference_index()
    seen = set()
    used = set()
    for r in rows:
        key = tuple(r[k] for k in ("school_id", "year", "series", "panel", "unit", "item", "field"))
        if key in seen or r["url"] not in refs or set(r) != FIELDS.keys():
            raise ValueError(key)
        if (r["value"] is None) != (r["status"] == "空白或未列"):
            raise ValueError(key)
        used.add(r["url"])
        seen.add(key)
    if used != refs.keys():
        raise ValueError("校方来源和已输出长表不一致")


def coverage(rows):
    schools = {s["school_id"]: s for s in read("institutions.json")}
    gaps = {g["school_id"]: g for g in read("cds_gaps.json")}
    cds_seen = {r["school_id"] for r in rows if r["series"] == "CDS 2025–26"}
    if gaps.keys() & cds_seen or gaps.keys() | cds_seen != schools.keys():
        raise ValueError("CDS 缺口与机构清单不一致")
    by_school = defaultdict(list)
    for item in rows:
        by_school[item["school_id"]].append(item)
    if by_school.keys() - schools.keys():
        raise ValueError("未知学校")
    for school, identity in schools.items():
        group = by_school[school]
        numeric = [r for r in group if r["value"] is not None]

        def years(category):
            dates = {r["year"] for r in numeric if r["group"] == category and not r["series"].startswith("CDS")}
            return "、".join(sorted(str(d) for d in dates)) or "尚未提取"

        cds_note = gaps[school]["limitation"] if school in gaps else "已核 B1 和 I1A"
        reviewed = {r["panel"] for r in group if r["series"] == "CDS 核读 2025–26"}
        if reviewed:
            cds_note = ("B1 与 I1A" if "I1" in reviewed else "仅 B1") + "人工核读，原件未锁定"
        if school == "upenn.edu":
            cds_note = "B1 仅传统学位项目，另列 B2 总数"
        yield [school, identity["name"], identity["unitid"], cds_note, years("enrollment"), years("staff"),
               len(numeric) or None, len(group) - len(numeric) if group else None,
               "未知", "未知", "未知", "未知"]


def as_sheets(rows):
    validate(rows)
    refs = reference_index()
    sheets = {
        "使用说明": [
            ["主题", "阅读方法"],
            ["范围", "本工作簿只展开校方统计。全校统一基线由 IPEDS 2024 暂定版另行核对。"],
            ["筛选", "先选学校、统计期和分表，再选学院、项目或列。数字年份代表秋季，AY 为学年，FY 为财年。不可对合计、分项与不同来源重复相加。"],
            ["逐校状态", "校方数值与空格仅计长表中的单元格，不代表实际学生数或覆盖率。校方表未核不等于学校没有公布。"],
            ["空白", "空白或未列保留空值。明示的零保留数字 0。右侧的日期依据区分报表日与统计截点。"],
            ["口径", "MIT 第二专业为登记，Tufts 合聘按院内统计，另有去重合计。UPenn B1 仅传统学位项目。"],
            ["可追溯性", "每行列出原表位置及网址。可下载原件保留 SHA-256。人工核读且未能锁定原件时，文件哈希留空。"],
            ["CDS 直连缺口", "仅指自动下载的两批。部分直连缺口已通过公开原表人工核读，见逐校状态。"],
            ["校方差异", "Boston College 研究生柱形分项合计比校图汇总多 43，人群范围待复核，不自动调平。"],
            ["限制", "人数不能直接推定选课需求、任课人数或可用工时。未知项需在授权范围内另行核对。"],
        ],
        "逐校状态": [
            ["school_id", "机构", "UNITID", "2025–26 CDS", "其他学生校表期别", "其他人员校表期别",
             "数值格数", "空白格数", "个人共选需求", "专业实际任课人数", "教师可用工时", "完整需求分母 N"],
            *coverage(rows),
        ],
        "校方统计长表": [list(FIELDS.values()), *([r[k] for k in FIELDS] for r in rows)],
        "校方原件": [["来源元数据", "校方发布页", "校方共享入口", "原件", "哈希范围", "SHA-256"],
                     *([meta, publication, share, link, target, digest]
                       for link, (digest, meta, publication, share, target) in sorted(refs.items()))],
        "CDS 直连缺口": [
            ["school_id", "版本", "查阅日 UTC", "访问结果", "缺口", "下一步", "查阅地址"],
            *([g[k] for k in ("school_id", "edition", "checked_utc", "access", "limitation", "next_check", "url")]
              for g in read("cds_gaps.json")),
        ],
        "逐校调查入口": [
            ["school_id", "统计类别", "时点", "资料类型", "取数对象", "初查限制", "后续核查", "证据", "校方入口"],
            *([r["school_id"], kind, *(r[kind][k] for k in (
                "period", "kind", "filter", "limitation", "next_check", "evidence", "url"))]
              for r in read("discovery.json") for kind in ("enrollment", "staff")),
        ],
    }
    return sheets


def export(path):
    from ..reports import export_book
    rows = list(observations())
    export_book(path, as_sheets(rows))
    return Counter(r["status"] for r in rows)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, default=Path("output/research/populations.xlsx"))
    args = cli.parse_args()
    summary = export(args.output)
    total = sum(summary.values())
    print(f"OK: {total} positions, {total-summary['空白或未列']} numeric")


if __name__ == "__main__":
    main()
