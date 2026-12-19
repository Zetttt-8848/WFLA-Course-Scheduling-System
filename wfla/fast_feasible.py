"""Audited first solution for eligible, fully preassigned flexible timetables.

A failure here says nothing about feasibility in the general model. Staff and
room options are deliberately restricted only for this first attempt.
"""
from collections import Counter, defaultdict
import time

from ortools.sat.python import cp_model

from .audit import audit
from .schema import active_slots, activity_students, day_period, room_types
from .solver import course_sessions


def _materialize_study(solver, counts, cohorts, calendars, rooms, pool):
    # A single cyclic cursor per cohort gives each member exactly the same
    # number of periods. No slot requests more seats than the cohort size.
    attendance = defaultdict(list)
    for key, people in cohorts.items():
        cursor = 0
        for p in calendars[key[0]]:
            for _ in range(solver.value(counts[key, p])):
                attendance[p].append(people[cursor % len(people)])
                cursor += 1
    sessions = []
    for p, people in sorted(attendance.items()):
        for room in pool:
            if not people:
                break
            cap = rooms[room]["capacity"]
            sessions.append(dict(id=f"STUDY:{room}:{p}", start=p, duration=1,
                                 room=room, students=sorted(people[:cap])))
            people = people[cap:]
    return sessions


def _quality(data, result, candidates, rooms, courses):
    days = data["config"]["days"]
    subjects = {s["id"]: courses[s["course"]] for s in result["sections"]}
    daily = Counter()
    for lesson in result["lessons"]:
        day, _ = day_period(data, lesson["start"])
        daily[lesson["section"], day] += lesson["duration"]
    excess = sum(max(0, n - (subjects[s]["periods"] + days - 1) // days)
                 for (s, day), n in daily.items())
    cost = sum(rooms[e["room"]]["preference"] * e["duration"]
               for e in result["lessons"] + result["activities"])
    # Same lexicographic coefficients as flex_solver, including unused candidates.
    academic = sum(courses[s["course"]]["periods"] for s in candidates)
    periods = academic + sum(a["periods"] for a in data["activities"])
    room_weight = academic * days + 1
    class_weight = (periods * max(r["preference"] for r in rooms.values()) + 1) * room_weight
    mandatory = len(subjects) * class_weight
    return dict(classes=len(subjects), room_cost=cost, daily_excess=excess, optimal=False,
                objective=mandatory + cost * room_weight + excess, bound=mandatory)


def try_preassigned(data, candidates, limits, deadline, *, spread=True):
    """Try a restricted candidate after validation, returning None for fallback."""
    if (data["events"] or data["unavailable"] or not data["sections"]
            or len(data["enrollments"]) != len(data["choices"])
            or any(s["room"] or s["mini"] for s in candidates)
            or any(a["room"] for a in data["activities"])):
        return None
    grades = {s["grade"] for s in data["students"]}
    rules = {r["grade"]: r for r in data["study_rules"] if r["grade"] in grades}
    if set(rules) != grades or len({r["rooms"] for r in rules.values()}) != 1:
        return None
    rooms = {r["id"]: r for r in data["rooms"]}
    study_pool = next(iter(rules.values()))["rooms"].split(";")
    if not all(study_pool):
        return None
    study_capacity = sum(rooms[r]["capacity"] for r in study_pool)
    courses = {c["id"]: c for c in data["courses"]}
    calendars = {g: sorted(active_slots(data, g)) for g in grades}
    members, classes = defaultdict(list), defaultdict(list)
    for row in data["enrollments"]:
        members[row["section"]].append(row["student"])
        classes[row["student"]].append(row["section"])
    if len(members) != len(data["sections"]):
        return None
    loads = Counter()
    for activity in data["activities"]:
        aid = "COMMON:" + activity["id"]
        if aid in members:
            return None
        members[aid] = activity_students(data, activity)
        for sid in members[aid]:
            classes[sid].append(aid)
        loads[activity["teacher"]] += activity["periods"]
    cohorts = defaultdict(list)
    for student in data["students"]:
        key = student["grade"], tuple(sorted(classes[student["id"]]))
        cohorts[key].append(student["id"])

    # Balance the provisional assignment, always respecting preset teachers.
    qualified = defaultdict(list)
    for q in data["qualifications"]:
        qualified[q["course"]].append(q["teacher"])
    groups, sections = [], []
    for s in data["sections"]:
        group, course = s["id"], courses[s["course"]]
        teacher = s["teacher"] or min(qualified[s["course"]], key=lambda t: loads[t])
        loads[teacher] += course["periods"]
        sections.append(dict(id=group, students=members[group], teacher=teacher,
                             course=s["course"], block=0))
        sessions = [(k, d, course["lab_type"] if k == "lab" else course["room_type"])
                    for k, d in course_sessions(course)]
        groups.append((group, teacher, course["grade"], sessions))
    if any(loads[t["id"]] > t["max_periods"] for t in data["teachers"]):
        return None
    for a in data["activities"]:
        groups.append(("COMMON:" + a["id"], a["teacher"], a["grade"],
                       [("common", 1, a["room_type"])] * a["periods"]))

    model = cp_model.CpModel()
    occupancy, staff, pooled = defaultdict(list), defaultdict(list), defaultdict(list)
    decisions, pools = [], {}
    for group, teacher, grade, sessions in groups:
        if time.monotonic() >= deadline:
            return None
        daily = defaultdict(list)
        for (kind, duration, required), count in Counter(sessions).items():
            options = [r for r in rooms.values() if required in room_types(r)
                       and r["capacity"] >= len(members[group]) and r["id"] not in study_pool]
            if not options:
                return None
            cost = min(r["preference"] for r in options)
            pool = tuple(sorted(r["id"] for r in options if r["preference"] == cost))
            # A room may belong to only one pool. A partial overlap needs the
            # general solver's individual room variables.
            if any(pools.setdefault(r, pool) != pool for r in pool):
                return None
            starts = []
            for p in calendars[grade]:
                day, period = day_period(data, p)
                if duration == 2 and (p + 1 not in calendars[grade] or day_period(data, p + 1)[0] != day
                                      or period in data["config"]["break_after"]):
                    continue
                present = model.new_bool_var("")
                daily[day].append(present)
                starts.append(present)
                decisions.append((present, p, duration, pool, kind, group))
                for slot in range(p, p + duration):
                    occupancy[group, slot].append(present)
                    staff[teacher, slot].append(present)
                    pooled[pool, slot].append(present)
            model.add(sum(starts) == count)
        if spread and daily:
            # Prefer dispersed meetings in the first probe. A double counts as
            # one meeting here, but as two periods in the reported objective.
            cap = (len(sessions) + len(daily) - 1) // len(daily)
            for values in daily.values():
                if cap == 1:
                    model.add_at_most_one(values)
                else:
                    model.add(sum(values) <= cap)
    for (pool, _), values in pooled.items():
        if len(pool) == 1:
            model.add_at_most_one(values)
        elif len(values) > len(pool):
            model.add(sum(values) <= len(pool))
    for values in staff.values():
        model.add_at_most_one(values)

    seats, counts = defaultdict(list), {}
    for key, people in cohorts.items():
        if time.monotonic() >= deadline:
            return None
        grade, ids = key
        n, rule = len(people), rules[grade]
        for p in calendars[grade]:
            matches = [v for group in ids for v in occupancy[group, p]]
            model.add_at_most_one(matches)
            free = n * (1 - sum(matches))
            if rule["unassigned"]:
                # Different students may use a different subset of free slots.
                count = model.new_int_var(0, n, "")
                model.add(count <= free)
            else:
                count = free
            seats[p].append(count)
            counts[key, p] = count
        model.add(sum(counts[key, p] for p in calendars[grade]) == n * rule["periods"])
    for values in seats.values():
        model.add(sum(values) <= study_capacity)

    solver = cp_model.CpSolver()
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        return None
    solver.parameters.max_time_in_seconds = remaining * (0.65 if spread else 1)
    solver.parameters.num_search_workers = 4
    solver.parameters.random_seed = 42
    solver.parameters.stop_after_first_solution = True
    if solver.solve(model) not in (cp_model.FEASIBLE, cp_model.OPTIMAL):
        if spread and time.monotonic() < deadline:
            return try_preassigned(data, candidates, limits, deadline, spread=False)
        return None

    # Greedy interval coloring is exact within each disjoint room pool.
    result = dict(status="FEASIBLE", sections=sections, lessons=[], activities=[], block_slots=[],
                  scheduling_mode="flexible", limits=limits, method="preassigned", spread_probe=spread,
                  scope="完整预分班，先按合格教师和可用教室池寻找可行课表")
    free_at = Counter()
    selected = defaultdict(list)
    for present, p, duration, pool, kind, group in sorted(decisions, key=lambda d: d[1]):
        if solver.value(present):
            room = next(r for r in pool if free_at[r] <= p)
            free_at[room] = p + duration
            selected[group, kind, duration].append((p, room))
    # Preserve the general solver's numbering by kind, duration and start.
    for group, _, _, sessions in groups:
        for i, (kind, duration, _) in enumerate(sessions, 1):
            start, room = selected[group, kind, duration].pop(0)
            lesson = dict(id=f"{group}::{i}", start=start, duration=duration,
                          room=room, kind=kind, section=group)
            if kind == "common":
                lesson["activity"] = group.removeprefix("COMMON:")
                result["activities"].append(lesson)
            else:
                result["lessons"].append(lesson)
    result["studies"] = _materialize_study(solver, counts, cohorts, calendars, rooms, study_pool)
    result["audit"] = audit(data, result)
    if result["audit"]:
        return None
    result["quality"] = _quality(data, result, candidates, rooms, courses)
    result["message"] = "预分班快速求解通过独立审计，硬冲突为零。已找到可行课表，尚未证明最优。"
    return result


def main(argv=None):
    """Benchmark the original synthetic 264-person fixture, without a database."""
    import argparse
    import json
    import platform
    from pathlib import Path
    import ortools
    from .intake import school_demo
    from .io import csv_bytes, schedule_xlsx, timetable_rows
    from .solver import solve

    parser = argparse.ArgumentParser(description="264 人合成压力测试，固定每班 22 人")
    parser.add_argument("--seconds", type=int, default=60, help="建模与搜索预算（秒）")
    parser.add_argument("--optimize", action="store_true", help="找到初解后继续尝试完整模型")
    parser.add_argument("--out", type=Path, help="将合成输入、结果、复核报告及通过审计的课表写入新目录")
    args = parser.parse_args(argv)
    if args.seconds < 1:
        parser.error("预算至少 1 秒")
    if args.out and args.out.exists():
        parser.error("输出已存在，请选择新目录")
    data = school_demo(22)
    data["config"]["quick_feasible"] = not args.optimize
    began = time.monotonic()
    result = solve(data, args.seconds)
    elapsed = round(time.monotonic() - began, 3)
    success = result["status"] in ("OPTIMAL", "FEASIBLE")
    issues = audit(data, result) if success else None
    if issues:
        result.update(status="AUDIT_FAILED", audit=issues)
        success = False
    report = dict(fixture="school_demo(22)", synthetic=True, python=platform.python_version(),
                  ortools=ortools.__version__, students=len(data["students"]), budget=args.seconds,
                  quick_feasible=not args.optimize, elapsed_seconds=elapsed, status=result["status"],
                  method=result.get("method", "general"), spread_probe=result.get("spread_probe"),
                  general_status=result.get("general_status"),
                  audit_issues=len(issues) if issues is not None else None, quality=result.get("quality"))
    if success:
        report.update(sections=len(result["sections"]), lessons=len(result["lessons"]),
                      activities=len(result["activities"]), study_sessions=len(result["studies"]),
                      study_student_periods=sum(len(s["students"]) for s in result["studies"]))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if args.out:
        try:
            args.out.mkdir(parents=True, exist_ok=False)
            for name, obj in (("input", data), ("result", result), ("benchmark", report)):
                (args.out / f"{name}.json").write_text(
                    json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            if success:
                (args.out / "timetable.csv").write_bytes(csv_bytes(timetable_rows(data, result)))
                (args.out / "schedule.xlsx").write_bytes(schedule_xlsx(data, result))
        except OSError as exc:
            parser.error(str(exc))
    return 0 if success else 2


if __name__ == "__main__":
    raise SystemExit(main())
