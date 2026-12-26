"""Publish checked v3 room-interval counts, keeping the student ledger empty."""
from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path

from ..campus.runner import read
from .continuity import ARCHIVE, DESIGN, normalized
from .observation import STUDY

TRACK = ("affected", "recovered", "unrelated_lost", "unrelated_moved", "newly_placed", "edits", "target_met")
MEASURES = ("requested", "missing", "missing_keys", "missing_minutes", "missing_seat_minutes")


def confirm(item, target):
    if "affected" not in item:
        return
    affected = item["affected"]
    expected = (item["recovered"] * 100 >= affected * target["affected_pct"]
                and item["unrelated_lost"] <= target["new_losses"]
                and item["unrelated_moved"] <= target["unaffected_moves"]) if affected else None
    if (item["target_met"] is not expected or
        item["edits"] != affected + item["unrelated_lost"] + item["unrelated_moved"] + item["newly_placed"] or
        any(type(item[k]) is not int or item[k] < 0 for k in TRACK[:-1]) or
        item["recovered"] > affected):
        raise ValueError("Incorrect intervention arithmetic or target")


def records(archive):
    for row in normalized(archive)["rows"]:
        a, score, log = row["arm"], row["score"], row["log"]
        for policy, item in score["policies"].items():
            confirm(item, DESIGN["targets"])
            bound = score["proof"]["lower"]
            local = log.get("local") or {}
            yield dict(scenario_id=a["scenario_id"], demand=a["demand"], identity=a["identity"],
                       capacity=a["capacity"], closed=a["closed"], rooms=a["rooms"], seats=a["seats"],
                       policy=policy, **{k: item.get(k) for k in MEASURES + TRACK},
                       prior_missing=score["old"]["missing"], lower=bound, gap=item["missing"]-bound,
                       exact_global=item["exact_count"], no_local_option=local.get("no_option"),
                       local_options=local.get("options"), local_status=local.get("status"),
                       selected=log["selection"].get(policy, policy),
                       panel_s=row["runtime_s"], check_s=row["check_s"], peak_mib=row["peak_mib"],
                       assignment_hash=item["assignment_hash"])


def progress_rows():
    archive = read(ARCHIVE)
    for entry in records(archive):
        yield dict(school_id=STUDY["school_id"], term=STUDY["term"], scenario_id=entry["scenario_id"],
                   run_id=DESIGN["version"]+"-"+entry["policy"], evidence_type=STUDY["evidence_type"],
                   status="reference_only", blocker="room_periods_only_no_students",
                   artifact_path="university/homewood/recovery.json", runtime_s=entry["panel_s"],
                   coverage={**entry, "archive_hash": archive["hash"], "budget_per_call_s": DESIGN["seconds"]})


def comparisons(entries):
    groups = defaultdict(list)
    for e in entries:
        groups["closure" if e["closed"] else "normal", e["policy"]].append(e)
    for (scope, policy), data in groups.items():
        closures = [x for x in data if x["affected"] is not None]
        yield (scope, policy, len(data), sum(x["exact_global"] for x in data),
               sum(x["missing"] < x["prior_missing"] for x in data),
               sum(x["missing"] > x["prior_missing"] for x in data),
               min(x["gap"] for x in data), max(x["gap"] for x in data),
               sum(bool(x["affected"]) for x in closures) if closures else None,
               sum(x["target_met"] is True for x in closures) if closures else None,
               sum(x["unrelated_lost"] > 0 for x in closures) if closures else None,
               sum(x["unrelated_moved"] > 0 for x in closures) if closures else None)


def table(data):
    data = list(data)
    keys = tuple(data[0])
    return [keys, *(tuple(row.get(k) for k in keys) for row in data)]


def sheets(archive):
    entries = list(records(archive))
    stages = []
    for row in archive["payload"]["rows"]:
        log = row["log"]
        for k, stage in {"dual": log["lp"], **log["integer"], "local": log.get("local")}.items():
            if stage:
                stages.append((row["arm"]["scenario_id"], k, stage["status"], stage["elapsed_s"],
                               stage.get("engine_s"), stage.get("within"), stage.get("branches"),
                               stage.get("conflicts"), stage.get("unsupported")))
    return {
        "阅读说明": [("项目", "口径"),
            ("样本", "Homewood 公开课表投影。每个重复授课时段全学期使用同一间教室，无学生请求或实际场地授权。"),
            ("比较", "同一情景下，prior_missing 为第二轮原预算，第三轮常态作为所有停楼恢复的起点。"),
            ("策略", "withdrawn 撤销停用楼，local 仅修受损，protected 保护未受损，global 允许替换。"),
            ("证书", "lower 为所有方案的遗漏下界，gap 为方案遗漏数减下界。零仅证明这一项计数最优。"),
            ("受损", "affected 与 recovered 统计重复时段。newly_placed 单列原本落空后获排的时段。"),
            ("连带", "unrelated_lost 和 unrelated_moved 分列未受损时段的新损失与换房。"),
            ("目标", "仅受损时段恢复至少 95% 且无连带移动和损失。没有受损则留空。不能用作学生获配结论。"),
            ("时间", "panel_s 与 check_s 按情景记录，多个策略共用，禁止累加。子问题日志保留各求解状态。"),
            ("证据", "university/homewood/continuity.json 和 recovery.json。重放完整方案另需本地数据。"),
            ("SHA-256", archive["hash"])],
        "策略对照": [("范围", "策略", "情景", "达到全局下界", "较二轮遗漏少", "较二轮遗漏多",
                     "最小差距", "最大差距", "有受损", "时段恢复达标", "有新增损失", "有额外换房"),
                     *comparisons(entries)],
        "常态": table(e for e in entries if not e["closed"]),
        "停楼": table(e for e in entries if e["closed"]),
        "子问题": [("scenario_id", "stage", "status", "elapsed_s", "engine_s", "within",
                   "branches", "conflicts", "unsupported"), *stages]}


if __name__ == "__main__":
    from ..reports import export_book
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    cli.add_argument("--xlsx", type=Path, required=True)
    args = cli.parse_args()
    result = sheets(read(args.archive))
    export_book(args.xlsx, result)
    for row in result["策略对照"]:
        print(*row)
