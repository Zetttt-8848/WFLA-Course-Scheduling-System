"""Cross-reference public appointment rules with IPEDS reporting units."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import json

from ..campus.protocol import digest
from .registry import CENSUS, DAY, HERE, TERM, _decoded, allowed_url, build

TOPICS = {"appointment", "role", "delivery", "supervision", "load", "assignment", "exception", "qualification"}
FILE = HERE / "teaching.json"
COLUMNS = ("instructional_total", "instructional_full_time", "instructional_part_time",
           "instructional_fte", "teaching_assistants")


def check(inventory, raw, notes):
    census = {r["school_id"]: r for r in raw}
    if len(raw) != 41 or set(census) != set(inventory["school_ids"]) or set(notes) != set(census):
        raise ValueError("Unexpected school or duplicate IPEDS entry")
    seen, rows = set(), []
    for base in inventory["schools"]:
        school = base["school_id"]
        s, card = census[school], notes[school]
        url = card["url"]
        if (set(card) != {"url", "scope", "locator", "topic", "observation", "required", "checked"}
                or card["checked"] != DAY or card["topic"] not in TOPICS
                or not allowed_url(school, url) or url in seen
                or not all(isinstance(v, str) and v.strip() for v in card.values())):
            raise ValueError(f"Unexpected evidence for {school}")
        seen.add(url)
        if (base["unitid"] != s["unitid"] or s["staff_year"] != 2024
                or s["instructional_full_time"] + s["instructional_part_time"] != s["instructional_total"]
                or any(s[k] != base[k] for k in ("instructional_total", "instructional_fte"))):
            raise ValueError("Staff margins do not match the 2024 source")
        if s["teaching_assistants"] is not None and (
                type(s["teaching_assistants"]) is not int or s["teaching_assistants"] < 0):
            raise ValueError("Invalid reported graduate teaching assistant count")
        rows.append(dict(school_id=school, name=base["cn"], ipeds_unitid=s["unitid"], ipeds_year=s["staff_year"],
                         **{k: s[k] for k in COLUMNS}, **card,
                         verified_ug_instructors=None, verified_ug_hours=None))
    return {"schema": "teaching-review-20261227", "checked": DAY, "target_term": TERM,
            "evidence_type": "real_partial", "status": "reference_only",
            "counts": {"institutions": len(rows), "topic_counts": dict(Counter(r["topic"] for r in rows)),
                       "reported_teaching_assistants": sum(r["teaching_assistants"] is not None for r in rows),
                       "headcount_above_fte": sum(r["instructional_total"] > r["instructional_fte"] for r in rows)},
            "rows": rows}


def audit():
    return check(build(), _decoded(CENSUS / "institutions.json"), _decoded(FILE))


def progress_rows():
    report = audit()
    for r in report["rows"]:
        yield dict(school_id=r["school_id"], term="review-" + DAY,
                   scenario_id="teaching_role_and_scope", run_id=report["schema"],
                   evidence_type=report["evidence_type"], status=report["status"],
                   coverage={k: r[k] for k in ("ipeds_unitid", "ipeds_year", "scope", "topic", "url",
                                                "verified_ug_instructors", "verified_ug_hours", "required")},
                   blocker="no_term_linked_instructor_grants_or_availability",
                   artifact_path="university/provenance/TEACHING.md",
                   N=None, K=None, hard_violations=None, pass_95=None)


def markdown(report):
    t = report["counts"]
    missing = [r["name"] for r in report["rows"] if r["teaching_assistants"] is None]
    lines = [
        "# 教师资格、角色与教学负担", "",
        f"2026 年 12 月 27 日逐校核对 {t['institutions']} 个校方来源。"
        "每校选一项对排课有影响的规则或业务流程，覆盖范围按原页单独说明。"
        "页面主题的数量不能代表制度的普遍程度。", "",
        "下表将公开资料可以确认的规则，与校级人力统计并列。"
        "院系、助教、特殊课程和历史文件只说明列明范围。"
        "例如，UCLA 的 2026 年 11 月公告晚于秋季开课，不能追溯用以证明开课时已得到许可。"
        "Tufts 历史协议另有续期条件，当前版本未核。", "",
        "## 统计与排课边界", "",
        "数值来自 [IPEDS 2024–25 暂定版](../census/README.md)，按 2024-11-01 报告单位和主要岗位，"
        "包括以教学为主及教学兼研究或服务者，不区分当期本科任教。"
        f"{t['headcount_above_fte']} 个单位的教学人员头数大于教学全时当量。"
        "不将两项差值换算为可额外开设的班数。", "",
        f"研究生教学助理仅用 S2024_OC 的 4410 类。{t['reported_teaching_assistants']} 个单位有该项，"
        f"{'、'.join(missing)} 的对应记录缺失，保留空值。MIT 的调查组件有部分回应及插补提示，"
        "详见[调查说明](../census/README.md)。不把研究生助教加入可独立主讲人数。", "",
        "正式排课需要校方授权的匿名教师键、有效任命、学科和层次资格、助教或指导配对、"
        "跨单位任务、其他时段占用、减免和超额批准。尚未核得全校逐人授权和学期工时。"
        "只有相关字段齐全时才能结合[教室安排](ROOM_SCOPE.md)与课程、学生需求排课。", "",
        "## 逐校核对", "",
        "| 学校 | 教学头数 | 教学全时当量 | 研究生教学助理 | 校方来源与范围 | 可确认 | 还需核实 |",
        "| --- | ---: | ---: | ---: | --- | --- | --- |",
    ]
    for r in report["rows"]:
        n = r["teaching_assistants"]
        ta = str(n) if n is not None else "—"
        lines.append(f"| {r['name']} | {r['instructional_total']} | {r['instructional_fte']} | {ta} | "
                     f"[{r['scope']}]({r['url']}) | {r['observation']} | {r['required']} |")
    lines += ["", "## 复核", "",
              "使用 \x60python -m university.provenance.teaching\x60 离线复算。"
              "附加 \x60--out 输出目录\x60 可生成带原页定位和全职、兼职明细的 JSON 和 Excel。"
              "本轮复核资料范围及已保存人数的加总关系，未从学校人事系统读取人员信息。", "",
              f"报告 SHA-256 \x60{digest(report)}\x60", ""]
    return "\n".join(lines)


def export(report, output):
    from ..reports import export_book
    output.mkdir(exist_ok=True, parents=True)
    (output / "teaching.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", "utf8")
    rows = [("学校", "学校域名", "IPEDS 报告单位", "人员统计年", "教学人员头数", "全职", "兼职",
             "教学全时当量", "研究生教学助理", "规则范围", "核对日", "主题", "核对内容", "仍缺证据",
             "定位", "校方链接", "已核本科任课人数", "已核本科课时")]
    for r in report["rows"]:
        rows.append(tuple(r[key] for key in ("name", "school_id", "ipeds_unitid", "ipeds_year", *COLUMNS,
                                              "scope", "checked", "topic", "observation", "required",
                                              "locator", "url", "verified_ug_instructors", "verified_ug_hours")))
    export_book(output / "teaching.xlsx", {"教师与任教资格": rows})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    report = audit()
    text = markdown(report)
    target = FILE.with_name("TEACHING.md")
    if args.refresh:
        target.write_text(text, encoding="utf8", newline="\n")
    if target.read_text("utf8") != text:
        raise ValueError("Outdated teaching reference table")
    if args.out:
        export(report, args.out)
    print(digest(report), report["counts"])


if __name__ == "__main__":
    main()
