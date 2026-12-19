"""Descriptive summaries of paired, deterministic scenario results."""

import csv
from collections import Counter
from statistics import median

from .experiment import METHODS, SUCCESS
from .sources import BASE

METRICS = ("retimed", "changed", "student_periods", "distance")


def aggregate(rows):
    stats = {}
    for name in METHODS:
        counts = Counter(r[name]["status"] for r in rows)
        stats[name] = {s: counts[s] for s in (*SUCCESS, "INFEASIBLE", "UNKNOWN")}
    full = [r["full"] for r in rows if r["full"]["status"] in SUCCESS]
    stats["n"] = len(rows)
    stats["direct_exact"] = sum(r["direct_options"] > 0 for r in rows)
    stats["rescued"] = sum(
        r["direct"]["status"] == "INFEASIBLE" and r["full"]["status"] in SUCCESS for r in rows
    )
    stats["direct_only"] = sum(
        r["direct"]["status"] in SUCCESS and r["full"]["status"] not in SUCCESS for r in rows
    )
    stats["quality"] = [
        sum(m["delta"] < 0 for m in full),
        sum(m["delta"] == 0 for m in full),
        sum(m["delta"] > 0 for m in full),
    ]
    stats["metrics"] = {}
    if full:
        for key in (*METRICS, "delta"):
            values = [r["delta"] if key == "delta" else r["metrics"][key] for r in full]
            stats["metrics"][key] = (median(values), min(values), max(values))
    return stats


def groups(study):
    rows = study["records"]
    yield "全部", aggregate(rows)
    for field in ("outage", "instance"):
        for name in sorted({r[field] for r in rows}):
            yield name, aggregate([r for r in rows if r[field] == name])


def markdown(study):
    lines = [
        "# Udine · 同日停课修复回放",
        "",
        "在六份公开课表上分别模拟单节教室或教师停用。每个案例在同一原表上独立测试直接法和扩展法。详见[实验协议](protocol.md)和[逐例记录](results.json)。",
        "",
        f"本次环境为 Python {study['python']}、OR-Tools {study['ortools']}，每个方法每例 {study['seconds_per_method']} 秒求解预算。表内各状态按**最优 / 可行未证最优 / 已证无解 / 未知**排列。直接可行列由独立穷举判定。新增可行只计直接法已证无解、扩展法找到通过检查的方案。反向缺失为直接法有候选而扩展法没有候选的例数。",
        "",
        "| 范围 | 案例 | 直接可行 | 直接法四状态 | 扩展法四状态 | 新增可行 | 反向缺失 |",
        "|---|---:|---:|---|---|---:|---:|",
    ]
    for label, a in groups(study):
        statuses = [" / ".join(map(str, a[m].values())) for m in METHODS]
        lines.append(
            f"| {label} | {a['n']} | {a['direct_exact']} | {statuses[0]} | {statuses[1]} | {a['rescued']} | {a['direct_only']} |"
        )
    lines.extend(
        [
            "",
            "## 扩展法的候选质量",
            "",
            "下表只含复核通过的扩展法候选。每格为中位数 [最小, 最大]。改动含只换房的课次。人课时按改动课次的课程人数乘时长加总，同一学生可能重复计入。位移为节次移动绝对值之和。UD2 分差为新表减原表，正值代表原比赛软目标有所损失。",
            "",
            "| 范围 | 合规候选 | 改时 | 改动 | 人课时 | 位移 | UD2 分差 | 降 / 平 / 升 |",
            "|---|---:|---|---|---|---|---|---|",
        ]
    )
    for label, a in groups(study):
        metrics = (
            " | ".join(f"{v:g} [{lo}, {hi}]" for v, lo, hi in a["metrics"].values())
            if a["metrics"]
            else "— | — | — | — | —"
        )
        quality = " / ".join(map(str, a["quality"]))
        lines.append(f"| {label} | {sum(a['quality'])} | {metrics} | {quality} |")
    lines.extend(
        [
            "",
            "## 原课表复核",
            "",
            "| 实例 | 课次 | 原始硬约束问题 | 容量不足课次 | 公开软分复算 | 处理 |",
            "|---|---:|---:|---:|---:|---|",
        ]
    )
    for k, base in study["inputs"].items():
        desc = "纳入" if base["eligible"] else "未通过更严格的容量检查"
        lines.append(
            f"| {k} | {base['lectures']} | {len(base['issues'])} | {base['capacity_shortfall_events']} | {base['score']} | {desc} |"
        )
    lines.extend(
        [
            "",
            "所有案例都来自 Udine 同一系列。各行的同一案例会分别进入总计、停用类型、实例三个切面，不能将这些行再相加。案例间共享原课表，无法推断学校现场效果。",
        ]
    )
    return "\n".join(lines) + "\n"


def flat_rows(study):
    for r in study["records"]:
        record = {k: v for k, v in r.items() if k not in METHODS}
        for name in METHODS:
            result = r[name]
            record[name + "_status"] = result["status"]
            for key in METRICS:
                record[name + "_" + key] = (result["metrics"] or {}).get(key)
            record[name + "_delta"] = result["delta"]
        yield record


def export(study, path):
    (path / "summary.md").write_text(markdown(study), encoding="utf-8")
    (path / "protocol.md").write_bytes((BASE / "protocol.md").read_bytes())
    records = list(flat_rows(study))
    with (path / "paired.csv").open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
