"""Render an input-only crosswalk, separately from any solver outcome."""
from __future__ import annotations

from collections import Counter

from .cohort import HERE, read
from .registration import checked


def render():
    doc = checked("base")
    evidence = doc["evidence"]
    scope = evidence["supply"]
    counts = evidence["enrollment"]
    observed = counts["cs_programs"]
    excluded = counts["excluded_x_ds"]
    campus = counts["school_context_only"]
    lines = [
        "# Illinois 秋季本科样表的覆盖范围",
        "",
        "本页在求解前从冻结输入生成。N 为模拟请求人，每行按该项目的样表第三学期取课。",
        "样表学分用于核对取舍。仿真仅要求所选课程的学分。",
        "",
        f"[校级统计]({campus['url']})中秋季本科生为 {campus['undergraduate']:,}。"
        f"[Siebel]({counts['source']['url']}) 的 CS 系列 17 项登记合计 {observed['listed']:,}，"
        f"与表列总数相差 {observed['gap']}。两张表的计数单位不同，未用两者之差估算漏掉的学生人数。",
        f"X + DS 表列 {excluded['reported']:,}，可见分项 {excluded['listed']:,}，"
        f"相差 {excluded['gap']}，全部排除。实际第三学期人数和选课请求均未知。",
        "",
        "## 基础组的专业和学分对照",
        "",
        "末列为 4 × N 减项目登记数，只量化整数配额的取整误差。样表链接指向校方本科目录。",
        "",
        "| 项目 | 登记数 | N | 请求组 | 样表学分 | 纳入 | 未纳入 | 配额差 |",
        "|---|---:|---:|---|---:|---:|---:|---:|",
    ]
    for t in evidence["sample_sequences"]:
        menu = "、".join(" / ".join(r["selected"]) for r in t["rows"] if r["selected"])
        lines.append(f"| [{t['program']}]({t['url']}) | {t['observed_program_registrations']} | "
                     f"{t['simulated_records']} | {menu} | {t['sample_hours']} | "
                     f"{t['included_hours']} | {t['unmodeled_hours']} | "
                     f"{t['rounding_residual_in_enrollments']:+d} |")
    total = evidence["sample_credit_hours"]
    included = evidence["included_credit_hours"]
    lines.extend([
        "",
        f"基础组 {len(doc['students'])} 个合成请求人，共 {evidence['request_groups']:,} 组。"
        f"样表按人计 {total:,} 学分，纳入 {included:,}，未纳入 {total-included:,}。"
        "斜线表示二选一。逐行其余候选、课表暂未编译部分、无课号通识及学分差异见生成的 coverage.json。",
        "",
        "## 由混合课表筛选本科面授组件",
        "",
        f"全索引包含 {scope['mixed_index_courses']:,} 个课号、"
        f"{scope['mixed_index_section_keys']:,} 个班次键及 {scope['mixed_index_meetings']:,} 个时段行。"
        f"本科样表所选 {scope['reviewed_courses']} 门涉及 {scope['reviewed_section_keys']} 个班次键和 "
        f"{scope['reviewed_meetings']} 行。保留 {scope['retained_section_keys']} 个班次，"
        f"涉及 {scope['rooms']} 间教室、{scope['buildings']} 栋楼。",
        "",
        "| 课程及教务来源 | 原班次键 | 纳入 | 单一指定人数 | 组件及假设总席位 |",
        "|---|---:|---:|---:|---|",
    ])
    removed = Counter(x["course"] for x in scope["removed"])
    for c in doc["courses"]:
        code = c["id"]
        kept = scope["retained_by_course"][code]
        rows = [x for x in evidence["model_bounds"]["by_component"] if x["course"] == code]
        menu = "、".join(f"{x['component']} {x['assumed_seats']}" for x in rows)
        lines.append(f"| [{code}]({c['rule_source']}) | {kept+removed[code]} | {kept} | "
                     f"{rows[0]['forced_requests']} | {menu} |")
    lines.extend([
        "",
        "单一指定人数不包括 CHEM 232 / 236 的二选一请求。联选组件各占一个席位，"
        "同一班的改时备选只计一次。下表的 K 上界用 N 减去所有组件中最大的非负席位缺口，"
        "忽略了时间冲突、联选限制和二选一竞争。它不能保证有可实现的课表。",
        "",
        "## 已登记的情景",
        "",
        "| 情景 | N | 请求组 | 样表人学分 | 纳入人学分 | K 上界 |",
        "|---|---:|---:|---:|---:|---:|",
    ])
    for name, item in read("registry.json")["units"].items():
        lines.append(f"| {name} | {item['N']} | {item['requests']} | {item['sample_credit_hours']} | "
                     f"{item['modeled_credit_hours']} | {item['upper_bound_complete']} |")
    lines.extend(["", "demo 只验证开发流程。各情景分别复核，不合并分母。"])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    with (HERE / "COVERAGE.md").open("x", encoding="utf8", newline="\n") as f:
        f.write(render())
