"""Exam conflict graph, half-open resource calendar and shared-candidate costs."""

from collections import Counter, defaultdict
from itertools import combinations

from .common import (
    Window,
    audit,
    clock,
    cp,
    day_number,
    disjoint,
    fields,
    flag,
    ids,
    num,
    optimize,
    ref,
    report,
    require,
    sequence,
    table,
    windows,
)


def start(raw):
    day, time = sequence(raw, "开始日期与时刻", 2, 2)
    day_number(day)
    clock(time)
    return day, time


def run(data):
    fields(data, "gap_minutes exams rooms invigilators", "unavailable")
    gap = num(data["gap_minutes"], "gap_minutes", 0, 1440)
    exams = table(
        data, "exams", "students minutes starts", "extra_minutes features fixed current", high=80
    )
    rooms = table(data, "rooms", "windows seats", "features", high=80)
    staff = table(data, "invigilators", "windows qualified", low=0, high=100)
    room_hours, staff_hours = {}, {}
    for i, r in rooms.items():
        num(r["seats"], "seats", 1)
        ids(r.get("features", []), "features")
        room_hours[i] = windows(r["windows"], "rooms.windows")
    for i, s in staff.items():
        ids(s["qualified"], "qualified", exams)
        staff_hours[i] = windows(s["windows"], "invigilators.windows")

    starts, current, rosters, durations = {}, {}, {}, {}
    subjects = defaultdict(list)
    for i, e in exams.items():
        minutes = num(e["minutes"], "minutes", 1, 1440)
        rosters[i] = set(ids(e["students"], "students", low=1))
        extra = e.get("extra_minutes", {})
        require(isinstance(extra, dict), "extra_minutes 应为学生到额外分钟数的映射")
        for p, n in extra.items():
            ref(p, rosters[i], "extra_minutes")
            num(n, "extra_minutes", 0, 1440 - minutes)
        for p in e["students"]:
            subjects[p].append(i)
            durations[p, i] = minutes + extra.get(p, 0)
        ids(e.get("features", []), "features")
        starts[i] = [start(t) for t in sequence(e["starts"], "starts", 1, 30)]
        require(len(set(starts[i])) == len(starts[i]), f"{i} 开始时刻重复")
        if "current" in e:
            c = fields(e["current"], "start room staff", where="current")
            current[i] = (
                start(c["start"]),
                ref(c["room"], rooms, "room"),
                ref(c["staff"], staff, "staff"),
            )
        if flag(e.get("fixed", False), "fixed"):
            require(i in current, f"固定考试 {i} 缺少 current")
    require(
        len(subjects) <= 1000 and len(durations) <= 6000, "请分年级回放，最多 1000 人、6000 人次"
    )
    blocked = {}
    unavailable = data.get("unavailable", {})
    require(isinstance(unavailable, dict), "unavailable 应为学生到不可用时段的映射")
    for p, items in unavailable.items():
        ref(p, subjects, "unavailable")
        blocked[p] = windows(items, "unavailable")

    # A pupil's finish controls their next exam. The room and staff stay until
    # the last approved extra-time candidate has finished.
    longest = {i: max(durations[p, i] for p in roster) for i, roster in rosters.items()}

    def interval(i, t, p=None):
        begin = clock(t[1])
        return Window(t[0], begin, begin + (longest[i] if p is None else durations[p, i]))

    out = report()
    out["details"]["conflicts"] = [
        {"exam_a": i, "exam_b": j, "common": len(rosters[i] & rosters[j])}
        for i, j in combinations(exams, 2)
        if not rosters[i].isdisjoint(rosters[j])
    ]
    # Equal course combinations sharing the same approved durations have the
    # same temporal constraints and penalties once individual bans are applied.
    groups = Counter(
        tuple((i, durations[p, i]) for i in choices) for p, choices in subjects.items()
    )
    require(
        sum(sum(len(starts[i]) for i, _ in g) ** 2 for g in groups) <= 500000,
        "选考组合与时段组合过多，请收窄批准时段",
    )
    require(
        sum(map(len, starts.values())) * (len(rooms) + len(staff)) <= 50000,
        "候选资源过多，请收窄批准时段",
    )
    options = {}
    reasons = []
    for i, e in exams.items():
        features = set(e.get("features", []))
        for t in starts[i]:
            w = interval(i, t)
            rs = [
                r
                for r, val in rooms.items()
                if val["seats"] >= len(rosters[i])
                and features.issubset(val.get("features", []))
                and w.fits(room_hours[r])
            ]
            ts = [s for s, val in staff.items() if i in val["qualified"] and w.fits(staff_hours[s])]
            if e.get("fixed"):
                ct, r, s = current[i]
                if t != ct:
                    continue
                rs = [r] if r in rs else []
                ts = [s] if s in ts else []
            if not rs:
                reasons.append(f"{i} {w} 缺少可用且满足容量和设备的考场")
            if not ts:
                reasons.append(f"{i} {w} 缺少可用且合资格的监考")
            if any(
                interval(i, t, p).conflicts(b) for p in e["students"] for b in blocked.get(p, [])
            ):
                reasons.append(f"{i} {w} 与考生不可用时段冲突")
                continue
            if rs and ts:
                options[i, t] = rs, ts
        if not any((i, t) in options for t in starts[i]):
            reasons.append(f"{i} 没有满足全部条件的可选时段，请核对固定场次")
    out["details"]["excluded"] = reasons

    def evaluate(plan):
        issues = []
        occupied = defaultdict(list)
        appointments = defaultdict(list)
        for i, (t, r, s) in plan.items():
            rs, ts = options.get((i, t), ([], []))
            w = interval(i, t)
            if r not in rs or s not in ts:
                issues.append(f"{i} {w} 超出批准时间、考生可用时间或考场、监考限制")
            occupied["考场", r].append((w, i))
            occupied["监考", s].append((w, i))
            for p in exams[i]["students"]:
                appointments[p].append((interval(i, t, p), i))
        for (kind, item), tasks in occupied.items():
            for (a, i), (b, j) in combinations(tasks, 2):
                if a.conflicts(b):
                    issues.append(f"{i} 与 {j} 冲突，{kind} {item} 被重复使用")
        overlaps = Counter()
        adjacent, peak = 0, 0
        for tasks in appointments.values():
            tasks.sort()
            peak = max(peak, max(Counter(w.day for w, _ in tasks).values()))
            for (a, i), (b, j) in combinations(tasks, 2):
                if a.conflicts(b):
                    overlaps[i, j] += 1
            adjacent += sum(
                a.day == b.day and 0 <= b.start - a.end <= gap
                for (a, _), (b, _) in zip(tasks, tasks[1:])
            )
        for (i, j), count in overlaps.items():
            issues.append(f"{i} 与 {j} 重叠，涉及 {count} 名共同考生")
        return issues, {
            "冲突项": len(issues),
            "连续考试人次": adjacent,
            "最多单日场次": peak,
            "考场变更": sum(plan[i][1] != current[i][1] for i in current) if current else "未提供",
        }

    if current:
        if len(current) == len(exams):
            issues, metrics = evaluate(current)
            out["comparison"].append({"方案": "现行表", **metrics})
            out["details"]["current_issues"] = issues
            out["warnings"].extend(f"现行表 · {issue}" for issue in issues[:10])
        else:
            out["warnings"].append("现行表不完整，仅按已提供的场次比较考场变更。")

    model = cp.CpModel()
    chosen = {}
    room_var, staff_var = {}, {}
    busy = defaultdict(list)
    assumptions = {}
    for i in exams:
        available = []
        for t in starts[i]:
            if (i, t) not in options:
                continue
            w = interval(i, t)
            active = chosen[i, t] = model.new_bool_var("")
            available.append(active)
            rs, ts = options[i, t]
            for kind, possible, assign in [("教室", rs, room_var), ("监考", ts, staff_var)]:
                for item in possible:
                    x = assign[i, t, item] = model.new_bool_var("")
                    busy[kind, item].append((w, x))
                model.add(sum(assign[i, t, item] for item in possible) == active)
        needed = model.new_bool_var("")
        model.add(sum(available) == needed)
        model.add_assumption(needed)
        assumptions[needed.index] = i
    for tasks in busy.values():
        disjoint(model, tasks)

    peak = model.new_int_var(0, len(exams), "peak")
    consecutive = []
    for combo, count in groups.items():
        days = defaultdict(list)
        for i, minutes in combo:
            for t in starts[i]:
                if (i, t) in chosen:
                    begin = clock(t[1])
                    days[t[0]].append((Window(t[0], begin, begin + minutes), i, chosen[i, t]))
        for tasks in days.values():
            disjoint(model, [(w, x) for w, _, x in tasks])
            model.add(sum(x for _, _, x in tasks) <= peak)
            tasks.sort(key=lambda a: a[0].start)
            # Penalize only adjacent selected exams, even for unusually large
            # thresholds. Other starts between them suppress this pair.
            prefix = [0]
            for _, _, x in tasks:
                total = model.new_int_var(0, len(combo), "")
                model.add(total == prefix[-1] + x)
                prefix.append(total)
            for idx, (a, i, x) in enumerate(tasks):
                for n, (b, j, y) in enumerate(tasks[idx + 1 :], idx + 1):
                    if b.start - a.end > gap:
                        break
                    if i != j and b.start >= a.end:
                        cost = model.new_bool_var("")
                        model.add(cost >= x + y - 1 - (prefix[n] - prefix[idx + 1]))
                        consecutive.append(count * cost)

    moves = sum(x for (i, t, r), x in room_var.items() if i in current and current[i][1] != r)
    solver = optimize(
        model,
        [("减少连续考试", -sum(consecutive)), ("控制单日最多场次", -peak), ("保留原考场", -moves)],
        out,
    )
    if solver is None:
        if out["status"] == "INFEASIBLE":
            core = [assumptions[k] for k in out["details"].pop("conflicting_assumptions", [])]
            out["details"]["conflicting_exams"] = core
            # Report concrete forced overlaps even when the school has not
            # supplied a current timetable. An assumption core alone can
            # include unrelated exams when an objective is present.
            forced = {}
            for i in exams:
                possible = [t for t in starts[i] if (i, t) in options]
                if len(possible) == 1:
                    forced[i] = possible[0]
            collisions = []
            for (i, t), (j, u) in combinations(forced.items(), 2):
                if not interval(i, t).conflicts(interval(j, u)):
                    continue
                overlap = sum(
                    interval(i, t, p).conflicts(interval(j, u, p)) for p in rosters[i] & rosters[j]
                )
                if overlap:
                    collisions.append(f"{i} 与 {j} 仅剩的时段重叠，涉及 {overlap} 名共同考生")
                for kind, first, second in zip(("考场", "监考"), options[i, t], options[j, u]):
                    if len(first) == 1 and first == second:
                        collisions.append(f"{i} 与 {j} 必须同时使用{kind} {first[0]}")
            out["details"]["forced_collisions"] = collisions
            out["warnings"].extend((collisions + reasons)[:8])
            if core:
                out["warnings"].append("无法联合排入的考试集合（不保证最小） · " + "、".join(core))
            if not reasons and not collisions:
                out["warnings"].append("各科单独可排，合并后共同考生、考场或监考时段冲突。")
        return out

    plan = {}
    for (i, t), x in chosen.items():
        if solver.value(x):
            rs, ts = options[i, t]
            r = next(r for r in rs if solver.value(room_var[i, t, r]))
            s = next(s for s in ts if solver.value(staff_var[i, t, s]))
            plan[i] = t, r, s
    audit(len(plan) == len(exams))
    issues, metrics = evaluate(plan)
    audit(not issues)
    out["comparison"].append({"方案": "候选表", **metrics})
    out["metrics"] = {
        "连续考试人次": metrics["连续考试人次"],
        "最多单日场次": metrics["最多单日场次"],
        "考场变更": metrics["考场变更"],
        "共同考生科目对": len(out["details"]["conflicts"]),
    }
    out["details"]["assignments"] = {}
    for i, (t, r, s) in sorted(plan.items(), key=lambda item: item[1][0]):
        out["details"]["assignments"][i] = {"start": list(t), "room": r, "staff": s}
        out["rows"].append(
            {
                "科目": i,
                "考场占用": str(interval(i, t)),
                "人数": len(rosters[i]),
                "考场": r,
                "监考": s,
                "场次": "固定" if exams[i].get("fixed") else "可调",
            }
        )
    return out
