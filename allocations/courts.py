"""Weekly allocation of one field sharing three physical basketball courts."""

from collections import Counter, defaultdict
from itertools import combinations

from .common import (
    Window,
    audit,
    cp,
    fields,
    flag,
    ids,
    label,
    num,
    optimize,
    ref,
    report,
    require,
    sequence,
    table,
)


def run(data):
    fields(data, "courts slots groups requests notice_hours", "cancellations actual_used")
    courts = table(data, "courts", "capacity", low=3, high=3)
    slots = table(data, "slots", "when supervised split prime", "locked rain", high=100)
    groups = table(data, "groups", "waited_weeks prime_used", high=200)
    requests = table(data, "requests", "group need players slots", high=300)
    notice = num(data["notice_hours"], "notice_hours")
    for c in courts.values():
        num(c["capacity"], "capacity", 1)
    for g in groups.values():
        num(g["waited_weeks"], "waited_weeks")
        num(g["prime_used"], "prime_used")
    free, when = {}, {}
    for t, s in slots.items():
        when[t] = Window.read(s["when"])
        supervised = flag(s["supervised"], "supervised")
        split = flag(s["split"], "split")
        rain = flag(s.get("rain", False), "rain")
        flag(s["prime"], "prime")
        busy = set()
        for lock in sequence(s.get("locked", []), "locked"):
            fields(lock, "reason courts", where="locked")
            label(lock["reason"], "reason")
            occupied = ids(lock["courts"], "locked.courts", courts, 1)
            require(busy.isdisjoint(occupied), f"{t} 锁定场地重复")
            busy.update(occupied)
        free[t] = (
            [c for c in courts if c not in busy]
            if supervised and not rain and (split or not busy)
            else []
        )
    for t, u in combinations(slots, 2):
        require(not when[t].conflicts(when[u]), f"{t} 和 {u} 时段重叠，请先拆成不重叠的开放时段")
    available = sum(map(len, free.values()))
    if "actual_used" in data:
        num(data["actual_used"], "actual_used", 0, available)
    actions = sequence(data.get("cancellations", []), "cancellations", high=300)
    for a in actions:
        fields(a, "request hours_before", where="cancellations")
        ref(a["request"], requests, "request")
        num(a["hours_before"], "hours_before")

    options = defaultdict(list)
    members = defaultdict(list)
    for k, r in requests.items():
        g = ref(r["group"], groups, "group")
        members[g].append(k)
        need = 3 if r["need"] == "all" else num(r["need"], "need", 1, 3)
        players = num(r["players"], "players", 1, 30000)
        for t in ids(r["slots"], "slots", slots, 1):
            if need < 3 and not slots[t]["split"]:
                continue
            for subset in combinations(free[t], need):
                if sum(courts[c]["capacity"] for c in subset) >= players:
                    options[k].append((t, subset))
    require(sum(map(len, options.values())) <= 18000, "候选分区过多，请收窄可改期范围")
    owners = {k: r["group"] for k, r in requests.items()}
    index = {k: i for i, k in enumerate(requests)}

    def fits(plan, k, t, subset):
        return all(
            u != t or (owners[k] != owners[h] and set(subset).isdisjoint(used))
            for h, (u, used) in plan.items()
        )

    def validate(plan):
        checked = {}
        for k, (t, subset) in plan.items():
            audit((t, subset) in options[k] and fits(checked, k, t, subset))
            checked[k] = t, subset

    def show(plan):
        return {k: {"slot": t, "courts": list(subset)} for k, (t, subset) in plan.items()}

    def scores(plan):
        awards = Counter(owners[k] for k in plan)
        prime = Counter(owners[k] for k, (t, _) in plan.items() if slots[t]["prime"])
        rejected = [g for g in members if not awards[g]]
        return {
            "覆盖组数": len(awards),
            "被拒组数": len(rejected),
            "热门累计峰值": max(groups[g]["prime_used"] + prime[g] for g in members),
            "已订片次": sum(len(subset) for _, subset in plan.values()),
            "最长待订周数": max((groups[g]["waited_weeks"] + 1 for g in rejected), default=0),
        }

    def priority(k):
        g = groups[owners[k]]
        return -g["waited_weeks"], g["prime_used"], index[k]

    def greedy(order):
        plan = {}
        for k in order:
            for t, subset in options[k]:
                if fits(plan, k, t, subset):
                    plan[k] = t, subset
                    break
        return plan

    round_no = {k: i for items in members.values() for i, k in enumerate(items)}
    fcfs = greedy(requests)
    rotation = greedy(sorted(requests, key=lambda k: (round_no[k], priority(k))))
    out = report()
    out["details"].update(fcfs=show(fcfs), rotation=show(rotation), available=free)
    out["comparison"] = [{"方案": "先到先得", **scores(fcfs)}, {"方案": "轮换", **scores(rotation)}]
    model = cp.CpModel()
    assignments = {}
    group_slots = defaultdict(list)
    court_slots = defaultdict(list)
    grants = defaultdict(list)
    peak_grants = defaultdict(list)
    for k in requests:
        choices = []
        for t, subset in options[k]:
            v = assignments[k, t, subset] = model.new_bool_var("")
            choices.append(v)
            g = owners[k]
            group_slots[g, t].append(v)
            grants[g].append(v)
            if slots[t]["prime"]:
                peak_grants[g].append(v)
            for c in subset:
                court_slots[c, t].append(v)
        model.add_at_most_one(choices)
    for usage in (group_slots, court_slots):
        for shared in usage.values():
            model.add_at_most_one(shared)
    peak = model.new_int_var(0, 10000 + len(slots), "peak")
    covered = {}
    for g in members:
        covered[g] = model.new_bool_var("")
        model.add(sum(grants[g]) >= covered[g])
        model.add(sum(grants[g]) <= len(members[g]) * covered[g])
        model.add(sum(peak_grants[g]) + groups[g]["prime_used"] <= peak)
    solver = optimize(
        model,
        [
            ("覆盖组数", sum(covered.values())),
            ("均衡热门时段", -peak),
            ("减少空置", sum(len(subset) * v for (_, _, subset), v in assignments.items())),
            ("优先久候组", sum(groups[g]["waited_weeks"] * v for g, v in covered.items())),
            (
                "同分优先早报",
                sum((len(requests) - index[k]) * v for (k, _, _), v in assignments.items()),
            ),
        ],
        out,
    )
    if solver is None:
        return out
    plan = {k: (t, subset) for (k, t, subset), x in assignments.items() if solver.value(x)}
    validate(plan)
    result = scores(plan)
    out["comparison"].append({"方案": "覆盖优先", **result})
    out["metrics"] = {
        "可用片次": available,
        "已订片次": result["已订片次"],
        "被拒组数": result["被拒组数"],
        "最长待订周数": result["最长待订周数"],
        "实际使用片次": data.get("actual_used", "未提供"),
        "雨停时段": sum(s.get("rain", False) for s in slots.values()),
    }
    for k, r in requests.items():
        t, subset = plan.get(k, (None, ()))
        out["rows"].append(
            {
                "申请": k,
                "组别": owners[k],
                "人数": r["players"],
                "请求": "整场" if r["need"] == "all" else f"{r['need']} 片",
                "先到先得": fcfs[k][0] if k in fcfs else "—",
                "轮换": rotation[k][0] if k in rotation else "—",
                "候选时段": t if t else ("候补" if options[k] else "无可用时段"),
                "分区": "、".join(subset) or "—",
            }
        )
    if result["被拒组数"]:
        out["warnings"].append(f"{result['被拒组数']} 组未获得任何时段，需复核改期或候补。")
    if out["metrics"]["雨停时段"]:
        out["warnings"].append("雨停时段已剔除，不计爽约。")

    # A waitlist is a queue for a slot if enough capacity reopens. It is not
    # a promise of an alternate booking for every group.
    def queue(t, active, cancelled):
        served = {owners[k] for k in active}
        return sorted(
            (
                k
                for k in requests
                if k not in active and k not in cancelled and any(s == t for s, _ in options[k])
            ),
            key=lambda k: (owners[k] in served, priority(k)),
        )

    waiting = {t: queue(t, plan, set()) for t in slots}
    updated = dict(plan)
    cancelled = set()
    log = []
    for action in actions:
        k = action["request"]
        if k not in updated:
            log.append({**action, "result": "无该预约，未操作"})
            continue
        t, _ = updated.pop(k)
        cancelled.add(k)
        promoted = []
        for h in queue(t, updated, cancelled):
            for u, subset in options[h]:
                if t == u and fits(updated, h, t, subset):
                    updated[h] = t, subset
                    promoted.append(h)
                    break
        log.append(
            {
                **action,
                "result": "已取消",
                "late": action["hours_before"] < notice,
                "promoted": promoted,
            }
        )
    validate(updated)
    out["details"].update(
        assignments=show(plan),
        waitlists=waiting,
        cancellations=log,
        after_cancellations=show(updated),
        after_scores=scores(updated),
    )
    return out
