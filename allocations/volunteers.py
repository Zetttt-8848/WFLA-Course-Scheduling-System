"""Voluntary activity shifts. Uncovered posts are permissible and visible."""

from itertools import combinations

from .common import (
    Window,
    audit,
    cp,
    disjoint,
    fields,
    ids,
    num,
    optimize,
    rate,
    ref,
    report,
    require,
    table,
    windows,
)


def run(data):
    fields(data, "people shifts", "manual actual_swaps")
    shifts = table(data, "shifts", "when role skills need", high=120)
    people = table(data, "people", "available skills agreed preferred cap rest", low=0, high=500)
    when = {}
    for k, s in shifts.items():
        when[k] = Window.read(s["when"])
        ids(s["skills"], "skills")
        ref(s["role"], ["签到", "引导", "物资整理"], "开放日岗位")
        num(s["need"], "need", 1, 100)
    eligible = {}
    for p, person in people.items():
        skills = set(ids(person["skills"], "skills"))
        available = windows(person["available"], "available")
        agreed = ids(person["agreed"], "agreed", shifts)
        ids(person["preferred"], "preferred", agreed)
        num(person["cap"], "cap", 0, 10080)
        num(person["rest"], "rest", 0, 1440)
        eligible[p] = [
            k
            for k in agreed
            if when[k].fits(available)
            and set(shifts[k]["skills"]) <= skills
            and when[k].duration <= person["cap"]
        ]
    require(sum(map(len, eligible.values())) <= 20000, "可报名组合过多，请分活动日回放")
    if "actual_swaps" in data:
        num(data["actual_swaps"], "actual_swaps")

    def load(duties):
        return sum(when[k].duration for k in duties)

    def compatible(p, duties):
        return load(duties) <= people[p]["cap"] and all(
            not when[k].conflicts(when[h], people[p]["rest"]) for k, h in combinations(duties, 2)
        )

    def validate(plan, external=False):
        def check(ok, msg):
            if external:
                require(ok, msg)
            else:
                audit(ok)

        roster = {p: [] for p in people}
        for k, assigned in plan.items():
            check(len(assigned) <= shifts[k]["need"], f"手排 {k} 超出岗位数")
            for p in assigned:
                check(k in eligible[p], f"手排 {p} 在 {k} 缺少同意、培训或可用时间")
                roster[p].append(k)
        for p, duties in roster.items():
            check(compatible(p, duties), f"手排 {p} 时间重叠、休息不足或超出上限")
        return roster

    def can_take(p, duties, k):
        return (
            k in eligible[p]
            and k not in duties
            and load(duties) + when[k].duration <= people[p]["cap"]
            and not any(when[k].conflicts(when[h], people[p]["rest"]) for h in duties)
        )

    def scores(plan, roster):
        misses = sum((shifts[k]["need"] - len(plan[k])) * when[k].duration for k in shifts)
        liked = sum(k in people[p]["preferred"] for k in shifts for p in plan[k])
        return {
            "空岗人分钟": misses,
            "最长个人分钟": max(map(load, roster.values()), default=0),
            "偏好满足率": rate(liked, sum(map(len, plan.values()))),
            "空岗数": sum(shifts[k]["need"] - len(plan[k]) for k in shifts),
        }

    if "manual" in data:
        raw = data["manual"]
        require(isinstance(raw, dict), "manual 应为岗位到志愿者列表的映射")
        for k in raw:
            ref(k, shifts, "manual")
        baseline = {k: ids(raw.get(k, []), "manual", people) for k in shifts}
        base_name = "手排"
    else:
        assigned = {p: [] for p in people}
        baseline = {k: [] for k in shifts}
        for k, s in shifts.items():
            for p in people:
                if len(baseline[k]) == s["need"]:
                    break
                if can_take(p, assigned[p], k):
                    baseline[k].append(p)
                    assigned[p].append(k)
        base_name = "按输入顺序"
    initial = validate(baseline, True)
    out = report()
    out["comparison"].append({"方案": base_name, **scores(baseline, initial)})
    out["details"]["baseline"] = baseline

    model = cp.CpModel()
    x = {(p, k): model.new_bool_var("") for p, options in eligible.items() for k in options}
    peak = model.new_int_var(0, max((s["cap"] for s in people.values()), default=0), "peak")
    for p, options in eligible.items():
        tasks = [(when[k], x[p, k]) for k in options]
        disjoint(model, tasks, people[p]["rest"])
        total = sum(w.duration * v for w, v in tasks)
        model.add(total <= people[p]["cap"])
        model.add(total <= peak)
    for k, s in shifts.items():
        model.add(sum(x.get((p, k), 0) for p in people) <= s["need"])
    objectives = [
        ("覆盖人分钟", sum(when[k].duration * v for (_, k), v in x.items())),
        ("减少空岗数", sum(x.values())),
        ("控制最长工时", -peak),
        ("偏好人次", sum(v for (p, k), v in x.items() if k in people[p]["preferred"])),
        ("保留原安排", sum(x[p, k] for k in shifts for p in baseline[k])),
    ]
    solver = optimize(model, objectives, out)
    if not solver:
        return out
    plan = {k: [p for p in people if (p, k) in x and solver.value(x[p, k])] for k in shifts}
    roster = validate(plan)
    out["metrics"] = scores(plan, roster)
    out["comparison"].append({"方案": "候选排班", **out["metrics"]})
    out["metrics"]["实际临时换班"] = data.get("actual_swaps", "未提供")

    # First compute single substitutions, then remove mutual conflicts to
    # produce one jointly usable set. The latter is a transparent greedy pass.
    backups = {k: [p for p in people if can_take(p, roster[p], k)] for k in shifts}
    reserve = {p: list(duties) for p, duties in roster.items()}
    standby = {}
    for k in sorted(shifts, key=lambda k: (len(backups[k]), when[k])):
        if not plan[k]:
            continue
        possible = [p for p in backups[k] if can_take(p, reserve[p], k)]
        if possible:
            p = min(possible, key=lambda p: load(reserve[p]))
            reserve[p].append(k)
            standby[k] = p
    audit(all(compatible(p, duties) for p, duties in reserve.items()))
    out["details"].update(
        assignments=plan,
        minutes={p: load(d) for p, d in roster.items()},
        backups=backups,
        standby=standby,
        changes=[
            {
                "shift": k,
                "removed": sorted(set(baseline[k]) - set(plan[k])),
                "added": sorted(set(plan[k]) - set(baseline[k])),
            }
            for k in shifts
            if set(baseline[k]) != set(plan[k])
        ],
    )
    for k, s in sorted(shifts.items(), key=lambda item: when[item[0]]):
        missing = s["need"] - len(plan[k])
        if missing:
            out["warnings"].append(
                f"{k} {s['role']} 缺 {missing} 人，请老师复核活动规模或另征自愿报名。"
            )
        out["rows"].append(
            {
                "岗位": f"{k} · {s['role']}",
                "时段": str(when[k]),
                "需要": s["need"],
                base_name: "、".join(baseline[k]) or "—",
                "候选": "、".join(plan[k]) or "—",
                "空岗": missing,
                "替补": standby.get(k, "—"),
            }
        )
    return out
