"""Definitions, exact accounting checks and limits of published registration aggregates."""

from __future__ import annotations

from collections import Counter
from itertools import product
import json
from pathlib import Path
from urllib.parse import urlsplit

from ..campus.protocol import digest
from .registry import DAY, HERE, allowed_url

DATA = HERE / "measurements.json"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def union_bounds(counts):
    """Sharp marginal-only bounds if each list contains distinct people.

    Distinctness within each list must be established externally. There is no
    assumed disjointness between lists or relationship to academic demand.
    """
    counts = list(counts)
    require(counts and all(type(x) is int and x >= 0 for x in counts), "Complete counts required")
    return max(counts), sum(counts)


def measurement_checks():
    # A synthetic accounting counterexample, never a campus performance run.
    # Everyone already has exactly one class. A and B each have one unfilled
    # request. No person may request a second seat in a class already received.
    assigned = ("A", "B", "C", "D")
    possible = Counter()
    for a, b in product(range(len(assigned)), repeat=2):
        if assigned[a] == "A" or assigned[b] == "B":
            continue
        possible[len(set((a, b)))] += 1
    return {
        "kind": "synthetic_nonidentification_example",
        "held_fixed": "Same four people and assigned classes. Each of A and B has one queued entry.",
        "queue_identity_allocations_by_people_affected": {str(k): v for k, v in sorted(possible.items())},
        "distinct_people_interval": list(union_bounds([1, 1])),
        "interpretation": "Even the same enrollment assignments and per-class queue sizes do not identify who is waiting.",
    }


def audit(document=None):
    d = document if document is not None else json.loads(DATA.read_text("utf8"))
    require(d["checked"] == DAY and d["schema"] == "registration-measures-v1", "Unexpected review")
    require(d["evidence_type"] == "real_partial" and d["status"] == "reference_only", "Review only")
    seen = set()
    for card in d["cards"]:
        domain, url = card["school_id"], card["url"]
        q = urlsplit(url)
        require((allowed_url(domain, url) or
                 (url == "https://kb.wisc.edu/registrar/page.php?id=15644" and domain == "wisc.edu"))
                and q.hostname and url not in seen, "Duplicate or unrelated URL")
        require(card["access"] in {"CAS", "application", "restricted", "published_study", "documentation"},
                "Unsupported access")
        require(all(isinstance(v, str) and v.strip() for v in card.values()), "Missing source context")
        seen.add(url)
    history = d["historical"]
    for observation in history.values():
        require(observation["url"] in seen and observation["period"] and observation["unit"],
                "Count requires URL, time period and unit")
    network, courses = history["michigan_network"], history["michigan_table"]
    require(network["period"] == "2011-fall/2016-fall" and courses["period"] == "2011-fall/2016-winter",
            "Do not combine network and course periods")
    require(network["cohort_nodes"] + network["other_nodes"] == network["all_nodes"],
            "Node partition mismatch")
    require(len(courses["enrolled"]) == 10 and network["course_nodes"] > 10, "Course coverage")
    # The two values below are arithmetic aids, not a population or demand numerator.
    lower, upper = union_bounds(courses["enrolled"].values())
    return {
        "source_digest": digest(d),
        "checked": d["checked"], "reviewed_sources": len(seen),
        "institutions": len({s["school_id"] for s in d["cards"]}),
        "historical_counts": history,
        "michigan_enrollment_total_across_selected_course_rows": upper,
        "michigan_largest_selected_course_row": lower,
        "michigan_partition_balances": True,
        "logic_check": measurement_checks(),
        "status": "reference_only", "N": None, "K": None, "pass_95": None,
    }


def markdown(source):
    r = audit(source)
    network = r["historical_counts"]["michigan_network"]
    table = r["historical_counts"]["michigan_table"]
    demonstration = r["historical_counts"]["berkeley_example"]
    lines = [
        "# 初始请求、候补和登记结果", "",
        f"2026-12-27 查阅 {r['institutions']} 校 {r['reviewed_sources']} 个页面或公开研究。"
        "按能提供请求、候补、课程联接或时间定义选取，有明确入选偏好，不估计这些制度在美国大学中的比例。"
        "本表未获取个人记录，所有指标均不参与正式验收。", "",
        "## 三个可复核的量", "",
        f"1. [密歇根大学 LARC 历史研究，§§2.3–2.4.1]({network['url']})将 2011 秋首次以本科生身份入学"
        f"且截至 2016 冬季已毕业或在读的 {network['cohort_nodes']:,} 人作为中心队列，包含转学生。"
        f"与 {network['other_nodes']:,} 名同课者相加为 {network['all_nodes']:,} 个学生节点，"
        f"与原文相符。网络覆盖 2011 秋至 2016 秋，包含 {network['course_nodes']:,} 门课程。"
        "外围同学记录不完整，且同课关系来自实际修读。",
        f"2. [同一研究的表 2.1]({table['url']})按网络度中心性选出十门课，"
        "逐课登记统计期为 2011 秋至 2016 冬。"
        f"十行合计 {r['michigan_enrollment_total_across_selected_course_rows']:,} 个跨课程计数，"
        f"最大一行 {r['michigan_largest_selected_course_row']:,}。"
        "这些是不同课程的多年登记量，不能除以网络节点数、中心队列人数或当期学生总数。",
        f"3. [Berkeley Cal Answers 的 2015 秋示例]({demonstration['url']})在第 5 周末筛选数学本科低年级"
        "和高年级课程，登记多于 50 且登记加候补超过限额的 85%。"
        f"官方示例报告 {demonstration['reported_courses']} 门命中。此数只作官方口径示例，"
        "未取得底表来独立验证，也未计入 2026 秋或 2027 春。", "",
        "## 对登记数据的处理", "",
        "先固定请求版本、个人和替代组合，再分别保存注册状态、未获满足、候补、待接受名额、"
        "主动撤回及后续增退。每个状态要标记生效时刻和计量单位。"
        "按周出现过的记录、时点库存、按计划展开的学生行和课程网络节点不得直接相加。", "",
        "若只知道各班排队人数，且每班内部已经去重，候补涉及的不同人数至少为最大班次值，"
        "至多为各班数之和。分别让小名单嵌在大名单内、让各名单互不相交即可得到两个边界。"
        "任何额外的学生资格、冲突、队列轮转约束都会要求重新分析。这个边界不涉及未登记初始请求。", "",
        "核对程序还穷举一个纯逻辑示例。四个人各已获得 A、B、C、D 中不同的一门，A 与 B 各有一个候补。"
        "禁止同一人对自己已获课程再候补时，共有九种候补归属。其中两种只涉及一个人，七种涉及两个人。"
        "即使已知所有人的实际登记课表和每班候补数，仍不能唯一还原涉及哪些人。此例没有模拟任何一所学校。", "",
        "## 查阅记录", "",
        "方法为查阅下表定位的校方正文或学校档案中的公开论文。日期仅指查阅日。"
        "有些规则未注明生效学期，应用前应匹配具体政策版本。"
        "仅记录访问要求，未访问受限报表。", "",
        "| 学校 | 定位与公开来源 | 单位 | 结论与限制 |",
        "| --- | --- | --- | --- |",
    ]
    for s in source["cards"]:
        lines.append(f"| {s['school_id']} | [{s['locator']}]({s['url']}) | {s['unit']} | {s['observation']} |")
    lines += ["", "## 复核", "",
              "运行 \x60python -m university.provenance.measurements\x60 核对来源索引、原文分组、"
              "已抄录数字的加总和逻辑例子。不会下载校内记录。使用 \x60--out 路径\x60 输出 JSON。",
              "", f"规范化输入摘要 \x60{r['source_digest']}\x60", ""]
    return "\n".join(lines)


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    source = json.loads(DATA.read_text("utf8"))
    content = markdown(source)
    target = HERE / "MEASUREMENTS.md"
    if args.refresh:
        target.write_text(content, encoding="utf8", newline="\n")
    require(content == target.read_text("utf8"), "Outdated measures")
    result = audit(source)
    if args.out:
        args.out.parent.mkdir(exist_ok=True, parents=True)
        args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(json.dumps({k: v for k, v in result.items() if k not in {"historical_counts", "logic_check"}}))


if __name__ == "__main__":
    main()
