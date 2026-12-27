"""Export only cited aggregates and page-level observations."""

from __future__ import annotations

import json
from pathlib import Path

from ..campus.protocol import digest
from .registry import HERE, MISSING, progress_rows

DICTIONARY = {
    "review_term": "排课研究目标学期。页面核对日或 IPEDS 报告期另列。",
    "ipeds_scope": "IPEDS 报告单位。城市为报告地址，不保证与课表校区边界重合。",
    "undergraduates": "IPEDS 秋季全体本科生头数，包括全日制与非全日制。不能当作当期 N。",
    "instructional_total": "IPEDS 教学人员头数，跨教学层次。无法据此判断可教科目、工时或人数上限。",
    "instructional_fte": "教学人员全时当量，与头数分列。不能当作时段供给。",
    "schedule_examples": "前期学校规则档案 observed 记录数。包括同一门课的不同会面。",
    "room_records": "既有公开教室表中的记录行数。未认定房间独占、可用、可跨院系调配。",
    "with_capacity": "其中有容量字段值的行数。不能替代班次人数上限、预留席位或时间窗。",
    "source_id": "由学校域名与源 URL 生成。相同网址只收一次，避免重复计证。",
    "channel": "页面涉及的主要渠道，详见本目录说明。渠道不代表已获准使用。",
    "as_of": "可明确识别的来源版本或审阅标注。空值表示未指定，适用范围另看 scope。",
    "checked": "本次查阅日。搜索服务返回内容可能滞后，不当作数据冻结时间。",
    "method": "公开正文、匿名网页，或正文及公开链接响应。仅核对指向的具体段落。",
    "locator": "核查原文的段落、表头或页号。observed 为提炼与明确标注的解释。",
    "missing_full_proofs": "本批证据未验证的全校级输入。局部样本或汇总可能已经具备。",
    "N / K / pass_95": "未验收均留空，含义为不可识别。不得将空值填为 0 或通过。",
}


def _write(path, value):
    with path.open("w", encoding="utf8", newline="\n") as f:
        f.write(value)


def _link(label, url):
    safe = url.replace("(", "%28").replace(")", "%29").replace(" ", "%20")
    return f"[{label}]({safe})"


def markdown(report):
    totals = report["totals"]
    lines = [
        "# Undergraduate scheduling sources by institution", "",
        f"Reviewed {report['checked']} · Target term {report['term']} · "
        f"{totals['institutions']} institutions · {totals['reviewed_pages']} campus pages", "",
        "The links document available searches, administrative procedures and access limits. "
        "All rows remain **reference only**. This review obtained no authorized campus-wide "
        "package linking the full set of student requests to term-specific eligibility and resources. "
        "Feasibility is unmeasured.", "",
        "The [frozen project list](../baseline/ranking.json) uses the 2027 National Universities "
        "ranking. Eight institutions tie at 34 and the next rank is 42. The project has not directly "
        "verified the full publisher list.", "",
        "The 2024 headcounts use each [IPEDS reporting unit]("
        + report["ipeds"]["references"]["directory"] + "). Teaching personnel may work across degree "
        "levels. Room figures count records in this repository with a capacity value over all room records "
        "reviewed. These figures cannot be used as scheduling denominators or available capacity.", "",
        "See [method and scope](README.md) and [per-source observations](sources.json). "
        "The reviewed links can lead to instructions for access, historical pages or department examples.", "",
        "| Rank | Institution | Student data | Class information | 2024 undergraduates | "
        "2024 instructional staff | Room records with capacity / reviewed |",
        "| ---: | --- | --- | --- | ---: | ---: | ---: |",
    ]
    for row in report["schools"]:
        def links(kind):
            return " · ".join(_link(s["channel"], s["url"]) for s in row["reviewed"] if s["kind"] == kind)
        lines.append(f"| {row['rank']} | {row['school']} | {links('student')} | {links('schedule')} | "
                     f"{row['undergraduates']:,} | {row['instructional_total']:,} | "
                     f"{row['with_capacity']} / {row['room_records']} |")
    lines.extend(["", "## Traceability", "",
                  f"Normalized report SHA-256 \x60{digest(report)}\x60", "",
                  "Regenerate from the repository root with "
                  "\x60python -m university.provenance --check\x60.", ""])
    return "\n".join(lines)


def check_index(report, refresh=False):
    path = HERE / "SCHOOL_INDEX.md"
    expected = markdown(report)
    if refresh:
        _write(path, expected)
    if path.read_text("utf8") != expected:
        raise ValueError("The campus index differs from the cited inputs. Inspect the change before refreshing.")


def workbook_sheets(report):
    rows = report["schools"]
    stats = [("学校", "学校域名", "排名", "校历", "目标学期", "IPEDS 报告单位", "城市", "州",
              "本科统计年", "本科生头数", "教学人员统计年", "教学人员头数", "教学人员 FTE",
              "班次样例行", "房间记录", "有容量记录", "学生资料页数", "课表页数",
              "证据类型", "状态", "N", "K", "pass_95")]
    sources = [("学校", "域名", "来源 ID", "类别", "渠道", "页面题名", "范围", "核对内容与限制",
                "定位", "标注版本", "核对日", "方式", "校方来源")]
    examples = [("学校", "域名", "档案版本", "校历范围", "校历来源", "来源键", "班次样例行",
                 "来源版本", "取数日", "定位", "原始链接")]
    rooms = [("学校", "域名", "来源键", "房间记录", "有容量记录", "来源范围", "来源版本", "取数日", "原始链接")]
    gaps = [("学校", "域名", "目标学期", "需核验的证明", "完整性状态", "对应缺口", "查阅依据 ID")]
    for r in rows:
        name, key = r["cn"], r["school_id"]
        stats.append((name, key, r["rank"], r["calendar_system"], r["review_term"], r["ipeds_scope"],
                      r["city"], r["state"], r["enrollment_year"], r["undergraduates"],
                      r["staff_year"], r["instructional_total"], r["instructional_fte"],
                      r["schedule_examples"], r["room_records"], r["with_capacity"],
                      len(r["references"]["student"]), len(r["references"]["schedule"]),
                      r["evidence_type"], r["status"], r["N"], r["K"], r["pass_95"]))
        for s in r["reviewed"]:
            sources.append((name, key, s["source_id"], s["kind"], s["channel"], s["title"], s["scope"],
                            s["observed"], s["locator"], s["as_of"], s["checked"], s["method"], s["url"]))
        for s in r["example_references"]:
            examples.append((name, key, r["profile_version"], r["calendar_scope"], r["calendar_source"],
                             s["ref"], s["records"], s["edition"], s["extracted"], s["locator"], s["url"]))
        for s in r["room_references"]:
            rooms.append((name, key, s["ref"], s["records"], s["with_capacity"], s["scope"], s["edition"],
                          s["extracted"], s["url"]))
        for proof in r["missing_full_proofs"]:
            gaps.append((name, key, r["review_term"], proof, "本批未核得全量", MISSING[proof],
                         " · ".join(s["source_id"] for s in r["reviewed"])))
    ipeds = report["ipeds"]
    reference = [("数据", "报告期", "发布版", "取数日", "来源")]
    for k, url in ipeds["references"].items():
        reference.append((k, ipeds["collection"], ipeds["release"], ipeds["extracted_utc"], url))
    return {
        "逐校核对": stats, "访问与限制": sources, "教学样例": examples, "教室证据": rooms,
        "全校缺口": gaps, "IPEDS口径": reference, "数据字典": [("字段", "说明"), *DICTIONARY.items()],
    }


def export(report, dest):
    from ..reports import export_book
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    for name, data in [("registry", report), ("progress", list(progress_rows(report))),
                       ("dictionary", DICTIONARY)]:
        _write(dest / (name + ".json"), json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    export_book(dest / "undergraduate_source_review.xlsx", workbook_sheets(report))
