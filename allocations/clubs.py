"""Coverage-first club allocation with reproducible serial-dictatorship controls."""

from collections import Counter
from itertools import combinations
from random import Random
from statistics import median

from .common import (
    Window,
    audit,
    cp,
    disjoint,
    fields,
    ids,
    label,
    num,
    optimize,
    rate,
    ref,
    report,
    require,
    sequence,
    table,
)


def scale_example():
    """Synthetic load test. The size is a simulation parameter, not enrollment."""
    rng = Random(111)
    times = [("14:00", "14:45"), ("14:50", "15:35"), ("15:40", "16:25")]
    sessions = [
        {
            "id": f"C{i+1:02}",
            "when": ["2026-09-01", *times[i // 18]],
            "teacher": f"T{i%18+1:02}",
            "room": f"R{i%18+1:02}",
            "seats": 16,
            "reserved": 2,
        }
        for i in range(54)
    ]
    students = []
    for i in range(400):
        options = rng.sample([s["id"] for s in sessions], 10)
        students.append(
            {"id": f"S{i+1:03}", "available": options.copy(), "choices": options, "limit": 2}
        )
    return {"seed": 42, "sessions": sessions, "students": students}


def run(data):
    fields(data, "sessions students", "seed current locks withdrawals attendance reassignments")
    sessions = table(
        data, "sessions", "when teacher room seats reserved", "equipment limit", high=150
    )
    students = table(data, "students", "choices available limit", low=0, high=600)
    seed = num(data.get("seed", 42), "seed", 0, 2**31 - 1)
    if "attendance" in data:
        num(data["attendance"], "attendance", 0, 100000)
    if "reassignments" in data:
        num(data["reassignments"], "reassignments")
    when, capacity, resources = {}, {}, {}
    for k, s in sessions.items():
        when[k] = Window.read(s["when"])
        resources[k] = {
            ("教师", label(s["teacher"], "teacher")),
            ("教室", label(s["room"], "room")),
        }
        resources[k].update(("设备", e) for e in ids(s.get("equipment", []), "equipment"))
        cap = min(num(s["seats"], "seats", 1), num(s.get("limit", s["seats"]), "limit"))
        capacity[k] = cap - num(s["reserved"], "reserved", 0, cap)
    for k, h in combinations(sessions, 2):
        if when[k].conflicts(when[h]) and resources[k] & resources[h]:
            kind, item = sorted(resources[k] & resources[h])[0]
            raise ValueError(f"{k} 与 {h} 同时占用{kind} {item}")
    conflicts = {k: {h for h in sessions if when[k].conflicts(when[h])} for k in sessions}
    eligible = {}
    for i, s in students.items():
        num(s["limit"], "limit", 1, 150)
        choices = ids(s["choices"], "choices", sessions) if s["choices"] is not None else []
        avail = set(ids(s["available"], "available", sessions))
        eligible[i] = [k for k in choices if k in avail]
    require(sum(map(len, eligible.values())) <= 30000, "报名组合过多，请分活动日回放")
    interested = [i for i in students if students[i]["choices"]]
    first = {i: students[i]["choices"][0] for i in interested}
    n = len(interested)

    def can_add(i, items, k):
        return (
            k in eligible[i]
            and len(items) < students[i]["limit"]
            and conflicts[k].isdisjoint(items)
        )

    def validate(plan, external=False):
        counts = Counter()

        def check(ok, message):
            if external:
                require(ok, message)
            else:
                audit(ok)

        for i, items in plan.items():
            check(len(items) <= students[i]["limit"], f"{i} 超出场次数上限")
            check(all(k in eligible[i] for k in items), f"{i} 缺少志愿或时段冲突")
            check(
                not any(when[k].conflicts(when[h]) for k, h in combinations(items, 2)),
                f"{i} 场次重叠",
            )
            counts.update(items)
        for k in sessions:
            check(counts[k] <= capacity[k], f"{k} 名额不足")

    def records(name):
        items = sequence(data.get(name, []), name)
        for entry in items:
            fields(entry, "student session reason", where=name)
            ref(entry["student"], students, "student")
            ref(entry["session"], sessions, "session")
            label(entry["reason"], "reason")
        return items

    locks = {i: [] for i in students}
    for entry in records("locks"):
        locks[entry["student"]].append(entry["session"])
    validate(locks, True)
    withdrawals = records("withdrawals")

    def greedy(order):
        plan = {i: list(items) for i, items in locks.items()}
        seats = Counter(capacity)
        for items in locks.values():
            seats.subtract(items)
        for i in order:
            for k in eligible[i]:
                if seats[k] > 0 and can_add(i, plan[i], k):
                    plan[i].append(k)
                    seats[k] -= 1
        return plan

    def scores(plan):
        covered = sum(bool(plan[i]) for i in interested)
        return {
            "覆盖人数": covered,
            "零录取人数": n - covered,
            "第一志愿人数": sum(first[i] in plan[i] for i in interested),
            "空位": sum(capacity.values()) - sum(map(len, plan.values())),
        }

    if "current" in data:
        raw = data["current"]
        require(isinstance(raw, dict), "current 应为学生到场次列表的映射")
        for i in raw:
            ref(i, students, "current")
        baseline = {i: ids(raw.get(i, []), "current", sessions) for i in students}
        validate(baseline, True)
        require(all(set(locks[i]) <= set(baseline[i]) for i in students), "current 缺少锁定名额")
        base_name = "现行分配"
    else:
        baseline = greedy(interested)
        base_name = "按输入顺序"

    out = report()
    trials = []
    for t in range(100):
        order = interested.copy()
        Random(seed + t).shuffle(order)
        trials.append({"seed": seed + t, "order": order, **scores(greedy(order))})
    zeros = [r["零录取人数"] for r in trials]
    out["comparison"] = [
        {"方案": base_name, **scores(baseline)},
        {"方案": "随机顺序中位数", **{k: median(t[k] for t in trials) for k in scores(baseline)}},
    ]
    lot = trials[0]["order"]
    weight = {i: n - index for index, i in enumerate(lot)}
    out["details"].update(
        baseline=baseline,
        seed=seed,
        random_trials=trials,
        lottery=lot,
        locks=data.get("locks", []),
        random_zero_range=[min(zeros), max(zeros)],
    )
    m = cp.CpModel()
    x = {(i, k): m.new_bool_var("") for i in lot for k in eligible[i]}
    covered = {}
    for i in interested:
        tasks = [(when[k], x[i, k]) for k in eligible[i]]
        covered[i] = m.new_bool_var("")
        count = sum(v for _, v in tasks)
        m.add(count >= covered[i])
        m.add(count <= students[i]["limit"] * covered[i])
        disjoint(m, tasks)
        for k in locks[i]:
            m.add(x[i, k] == 1)
    for k in sessions:
        m.add(sum(x.get((i, k), 0) for i in interested) <= capacity[k])
    solver = optimize(
        m,
        [
            ("覆盖人数", sum(covered.values())),
            ("第一志愿", sum(x.get((i, first[i]), 0) for i in interested)),
            ("占用名额", sum(x.values())),
            ("覆盖同分按抽签权重", sum(weight[i] * v for i, v in covered.items())),
        ],
        out,
    )
    if solver is None:
        return out
    plan = {i: [k for k in eligible[i] if solver.value(x[i, k])] for i in students}
    validate(plan)
    audit(all(set(locks[i]) <= set(plan[i]) for i in students))
    results = scores(plan)
    out["comparison"].append({"方案": "覆盖优先", **results})
    absent = sum(s["choices"] is None for s in students.values())
    no_choices = sum(s["choices"] == [] for s in students.values())
    out["metrics"] = {
        "覆盖人数": results["覆盖人数"],
        "零录取率": rate(results["零录取人数"], n),
        "第一志愿满足率": rate(results["第一志愿人数"], n),
        "空位": results["空位"],
        "有志愿人数": n,
        "未提交": absent,
        "无可接受项": no_choices,
        "随机零录取范围": f"{min(zeros)}–{max(zeros)}",
        "实际到场人次": data.get("attendance", "未提供"),
        "实际改派次数": data.get("reassignments", "未提供"),
    }
    for i, s in students.items():
        if s["choices"] is None:
            reason = "未提交"
        elif not s["choices"]:
            reason = "无可接受项"
        elif not eligible[i]:
            reason = "无可到时段"
        elif not plan[i]:
            reason = "未分到"
        else:
            reason = "已分配"
        out["rows"].append(
            {
                "代号": i,
                base_name: "、".join(baseline[i]) or "—",
                "候选场次": "、".join(plan[i]) or "—",
                "状态": reason,
            }
        )
    if results["零录取人数"]:
        out["warnings"].append(f"{results['零录取人数']} 人有志愿但未分到，请复核后再受理候补。")
    if not n:
        out["warnings"].append("没有提交可接受志愿的学生，不能计算录取率。")

    # Standby order favors students with no seat before using the public lottery.
    def queue(p, k, exits):
        return sorted(
            (i for i in lot if (i, k) not in exits and can_add(i, p[i], k)),
            key=lambda i: bool(p[i]),
        )

    updated = {i: list(items) for i, items in plan.items()}
    log = []
    exits = set()
    for action in withdrawals:
        i, k = action["student"], action["session"]
        if k not in updated[i]:
            log.append({**action, "result": "无此分配，未操作"})
            continue
        updated[i].remove(k)
        exits.add((i, k))
        waiting = queue(updated, k, exits)
        if waiting:
            updated[waiting[0]].append(k)
        log.append({**action, "result": "已退出", "promoted": waiting[0] if waiting else None})
    validate(updated)
    out["details"].update(
        assignments=plan,
        capacity=capacity,
        withdrawals=log,
        waitlists={k: queue(plan, k, set()) for k in sessions},
        after_withdrawals=updated,
        after_scores=scores(updated),
    )
    return out
