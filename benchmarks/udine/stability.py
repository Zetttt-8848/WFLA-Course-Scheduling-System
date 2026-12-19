"""Exploratory, frozen-schedule follow-up to the main paired study.

Read only the published primary run. Re-check it before exploring one pass
over alternative rooms for retimed events. Never call the optimization model.
"""

import argparse
import hashlib
import json
from pathlib import Path
from statistics import median

from .checker import Lecture, evaluate
from .experiment import SUCCESS, check_method, load_inputs, problem, require, single_options
from .replay import expand, replay
from .sources import BASE, CACHE


def refine(instance, rows, base, record):
    index, kind = record["index"], record["outage"]
    initial = record["full"]
    case = problem(instance, rows, index, kind)
    report = expand(case, index, initial)
    report["status"] = "FEASIBLE"
    plan = list(rows)
    for change in report["changes"]:
        j = int(change["id"])
        d, p = divmod(change["start"], instance.periods)
        plan[j] = Lecture(d, p, rows[j].course, change["room"])
    rooms = sorted(instance.rooms)
    blocked = {(b["resource"], b["slot"]) for b in case["outages"] + case["blocked"]}
    best = initial["score"]
    swaps = []
    alternatives = 0
    for change in sorted(report["changes"], key=lambda c: int(c["id"])):
        if change["start"] == change["old_start"]:
            continue
        j = int(change["id"])
        d, p, key, current = plan[j]
        busy = {r for a, b, _, r in plan if (a, b) == (d, p)}
        chosen = current
        for room in rooms:
            if room in busy or instance.rooms[room] < instance.courses[key].size:
                continue
            if ("room:" + room, change["start"]) in blocked:
                continue
            alternatives += 1
            plan[j] = Lecture(d, p, key, room)
            trial = evaluate(instance, plan)
            require(not trial["issues"] and not trial["capacity_shortfall_events"], "Invalid trial")
            if trial["score"] < best:
                best = trial["score"]
                chosen = room
        plan[j] = Lecture(d, p, key, chosen)
        if chosen != current:
            change["room"] = chosen
            swaps.append({"index": j, "room_index": rooms.index(chosen)})

    # Independently replay against the original input using the original
    # metric vector. Any change in that vector fails repair.verify.
    checked = check_method(
        instance,
        rows,
        index,
        kind,
        base,
        single_options(instance, rows, index, kind),
        False,
        case,
        report,
    )
    for old, new in zip(initial["moves"], checked["moves"], strict=True):
        require(
            (old["index"], old["shift"]) == (new["index"], new["shift"])
            and (old["shift"] != 0 or old == new),
            "Frozen move changed",
        )
    gained = initial["score"] - checked["score"]
    require(
        best == checked["score"]
        and gained >= 0
        and gained == initial["term_deltas"]["stability"] - checked["term_deltas"]["stability"],
        "Improvement differs from stability change",
    )
    return dict(
        case=record["case"],
        linked=record["direct"]["status"] == "INFEASIBLE",
        retimed=initial["metrics"]["retimed"],
        alternatives=alternatives,
        original_delta=initial["delta"],
        final_delta=checked["delta"],
        recovered=gained,
        swaps=swaps,
    )


def analyze(cache):
    raw = (BASE / "results.json").read_text(encoding="utf-8")
    study = json.loads(raw)
    replay(cache, study)
    inputs, accepted = load_inputs(cache)
    kept = []
    excluded = []
    for record in study["records"]:
        if record["full"]["status"] not in SUCCESS:
            excluded.append({"case": record["case"], "status": record["full"]["status"]})
            continue
        key = record["instance"]
        kept.append(refine(*accepted[key], inputs[key], record))
    return dict(
        primary_sha256=hashlib.sha256(raw.encode()).hexdigest(), excluded=excluded, records=kept
    )


def signs(values):
    return " / ".join(
        str(sum(f(v) for v in values)) for f in (lambda x: x < 0, lambda x: x == 0, lambda x: x > 0)
    )


def spread(values):
    return f"{median(values):g} [{min(values)}, {max(values)}]"


def markdown(study):
    records = study["records"]
    linked = [r for r in records if r["linked"]]
    lines = [
        "# 事后探索 · 已改时的课还能少换教室吗？",
        "",
        "看到主实验软分变化后才提出这个问题。直接法无解、扩展法找到候选的案例为主要观察组，另列扩展法全部合规候选。两组有重叠。保留改动课次集合、每节课排定时间和所有仅换房的安排。没有改时的方案也计入分母。未找到扩展法候选的案例没有可调整的起点，另记在 [逐例文件](stability.json) 的 excluded 中。",
        "",
        "对每个已改时课次按原表索引升序遍历一次。按房间代码升序检查当前可用、符合容量的全部其他房间，原教室也可选。对每个选项重算全周 UD2，在分数严格下降时才采用最佳选项。并列取代码最小者，随后更新占用。最后重新核对停用、课次范围、全部硬约束及四项扰动指标。",
        "",
        "## 结果",
        "",
        "左侧的降、平、升相对扩展法初始候选。右侧分差均相对未注入故障的原课表，按中位数 [最小, 最大] 表示。负值表示软分优于原表。回收分数是调整前后减少的 UD2 总分。",
        "",
        "| 范围 | 例数 | 有改时 | 有其他房间可试 | 降 / 平 / 升 | 回收分数 | 调整前分差 | 调整后分差 | 调整后负 / 零 / 正 |",
        "|---|---:|---:|---:|---|---:|---|---|---|",
    ]
    for name, group in [("新增可行", linked), ("全部合规", records)]:
        before = [r["original_delta"] for r in group]
        after = [r["final_delta"] for r in group]
        changes = [-r["recovered"] for r in group]
        lines.append(
            f"| {name} | {len(group)} | {sum(r['retimed']>0 for r in group)} | {sum(r['alternatives']>0 for r in group)} | {signs(changes)} | {-sum(changes)} | {spread(before)} | {spread(after)} | {signs(after)} |"
        )
    lines.extend(
        [
            "",
            "所有调整都保持改时课次、改动课次、人课时、位移四个值不变。仅改变教室且座位始终充足时，UD2 的教室稳定性项是唯一可能变化的项。这个单轮尝试不交换占用中的教室，也不改变上课时间，不能解决课程组课次分散的问题，不能证明全局最优。",
            "",
            "本分析复用同一批人为故障，未独立验证新策略。保留[原始结果](results.json)和[主实验汇总](summary.md)。用已缓存的输入执行 `python -m benchmarks.udine.stability --out output/udine-stability` 可以复算。",
        ]
    )
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Output directory already exists")
    study = analyze(args.cache)
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "stability.json").write_text(json.dumps(study, indent=2) + "\n", encoding="utf-8")
    (args.out / "stability.md").write_text(markdown(study), encoding="utf-8")


if __name__ == "__main__":
    main()
