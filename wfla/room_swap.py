"""Read-only, independently audited fourth-period room comparisons."""
from collections import Counter
from copy import deepcopy

from bridge.common import code
from bridge.line_screen import classify, zone_map
from bridge.p4_bridge import destination_map
from .audit import audit
from .io import timetable_rows
from .schema import day_period, empty_dataset, normalize, room_types


def _locations(zones):
    sides = zone_map(zones)
    locations = {}
    for row in zones:
        place = code(row["地点"], "地点")
        building = code(row.get("楼栋"), "楼栋", optional=True)
        floor = code(row.get("楼层"), "楼层", optional=True)
        locations[place] = (building, floor)
    return sides, locations


def _floor_change(origin, destination, locations):
    """Use confirmed labels, never parse a building or floor out of a room ID."""
    if origin and origin == destination:
        return "same_floor"
    start, floor = locations.get(origin, ("", ""))
    end, new_floor = locations.get(destination, ("", ""))
    if not start or not end:
        return "floor_unknown"
    if start != end:
        return "building_changes"
    if not floor or not new_floor:
        return "floor_unknown"
    return "same_floor" if floor == new_floor else "floor_changes"


def _previous_locations(data, result, day):
    previous = {}
    for row in timetable_rows(data, result):
        if row["星期"] != day or not row["起始节"] <= 3 < row["起始节"] + row["节数"]:
            continue
        if row["教师"]:
            previous["teacher", row["教师"]] = row["教室"]
        for student in row["学生"].split(";"):
            if student:
                previous["student", student] = row["教室"]
    return previous


def _metrics(day, groups, assigned, rooms, previous, lunch, sides, locations):
    counts = Counter()
    for group, room in zip(groups, assigned):
        counts["room_cost"] += rooms[room]["preference"]
        counts["participants"] += len(group["students"])
        for sid in group["students"]:
            destination = lunch.get((day, sid))
            counts[classify(room, destination, sides)] += 1
            counts["lunch_" + _floor_change(room, destination, locations)] += 1
        for kind, members in (("teacher", [group["teacher"]]), ("student", group["students"])):
            for member in members:
                prior = previous.get((kind, member))
                if not prior:
                    counts[kind + "_unknown"] += 1
                elif prior != room:
                    counts[kind + "_moves"] += 1
                counts[_floor_change(prior, room, locations)] += 1
    right, left = counts["左向右"], counts["右向左"]
    return {
        "participants": counts["participants"], "room_cost": counts["room_cost"],
        "crossings": right + left, "counterflow": min(right, left),
        "left_to_right": right, "right_to_left": left,
        "unknown": counts["路线未知"], "stationary": counts["原地"], "same_side": counts["同侧"],
        **{key: counts[key] for key in (
            "student_moves", "teacher_moves", "student_unknown", "teacher_unknown",
            "floor_changes", "building_changes", "floor_unknown",
            "lunch_floor_changes", "lunch_building_changes", "lunch_floor_unknown",
        )},
    }


def _require_audit(data, result, locks, label):
    # Do not echo the underlying audit's student-level messages in a report.
    problems = audit(data, result, locks)
    if problems:
        raise ValueError(f"{label}独立审计未通过（{len(problems)} 项），请回排课系统核对硬约束")


def _exclusions(data, result, locks):
    """Per-lesson restrictions. Pair-specific time and capacity checks come later."""
    sections = {item["id"]: item for item in result["sections"]}
    rooms = {item["id"]: item for item in data["rooms"]}
    courses = {item["id"]: item for item in data["courses"]}
    fixed = {item["id"] for item in data["sections"] if item["room"]}
    sizes = Counter(choice["course"] for choice in data["choices"])
    locked = {item["id"] for item in locks}
    excluded = {}
    for lesson in result["lessons"]:
        key = lesson["id"]
        group = sections[lesson["section"]]
        if day_period(data, lesson["start"])[1] != 4:
            excluded[key] = "只比较第四节的课次"
        elif lesson["duration"] != 1 or lesson["kind"] != "theory":
            excluded[key] = "不能移动双节或实验课"
        elif group["id"] in fixed or sizes[group["course"]] <= 6 or key in locked:
            excluded[key] = "不能移动固定房间、迷你班或锁定课次"
        elif (courses[group["course"]]["room_type"] != "普通"
              or room_types(rooms[lesson["room"]]) != {"普通"}):
            excluded[key] = "仅比较普通课与普通教室，保留专用或多功能房安排"
    return excluded


def eligible_lesson_ids(data, result, *, locks=None):
    """Filter an audited local result for the picker. Does not approve a swap."""
    if result.get("status") not in ("FEASIBLE", "OPTIMAL"):
        return set()
    locks = list(result.get("locks", [])) + list(locks or [])
    excluded = _exclusions(data, result, locks)
    return {item["id"] for item in result["lessons"] if item["id"] not in excluded}


def _evaluate_pair(data, result, ids, locks, excluded, lunch, sides, locations, by_day):
    copied = deepcopy(result)
    lessons = {item["id"]: item for item in copied["lessons"]}
    if any(i not in lessons for i in ids):
        raise ValueError("仅可选择学科课次，不能选固定活动、公共课、自修或待安排")
    a, b = (lessons[i] for i in ids)
    day, period = day_period(data, a["start"])
    if period != 4 or a["start"] != b["start"]:
        raise ValueError("只比较同一天、同一第四节的两节课")
    sections = {item["id"]: item for item in result["sections"]}
    groups = [sections[item["section"]] for item in (a, b)]
    rooms = {item["id"]: item for item in data["rooms"]}
    for lesson, group, new_room in zip((a, b), groups, (b["room"], a["room"])):
        if lesson["id"] in excluded:
            raise ValueError(excluded[lesson["id"]])
        if rooms[new_room]["capacity"] < len(group["students"]):
            raise ValueError("互换后教室容量不足")
    original = [a["room"], b["room"]]
    a["room"], b["room"] = b["room"], a["room"]
    _require_audit(data, copied, locks, "候选课表")
    if day not in by_day:
        by_day[day] = _previous_locations(data, result, day)
    context = rooms, by_day[day], lunch, sides, locations
    return {
        "term": data["config"]["term"], "day": day, "lessons": list(ids),
        "rooms": original, "audit": [],
        "before": _metrics(day, groups, original, *context),
        "after": _metrics(day, groups, original[::-1], *context),
    }


def screen_swaps(data, result, pairs, destinations, zones, *, locks=None):
    """Independently check up to 32 explicitly listed alternatives.

    A pair never changes the next pair's baseline. No cross-combinations or
    automatic recommendations are inferred from teacher-approved pairs.
    """
    if result.get("status") not in ("FEASIBLE", "OPTIMAL"):
        raise ValueError("只可在已有可行解的课表上比较教室")
    if not isinstance(pairs, list) or not 1 <= len(pairs) <= 32:
        raise ValueError("每批请提供 1 至 32 对经确认的候选课次")
    seen = set()
    for ids in pairs:
        if (not isinstance(ids, list) or len(ids) != 2
                or not all(isinstance(i, str) and i for i in ids) or ids[0] == ids[1]):
            raise ValueError("请选择两个不同的课次")
        key = frozenset(ids)
        if key in seen:
            raise ValueError("候选中存在重复课次对")
        seen.add(key)
    lunch = destination_map(destinations)
    sides, locations = _locations(zones)
    locks = list(result.get("locks", [])) + list(locks or [])
    _require_audit(data, result, locks, "原课表")
    excluded = _exclusions(data, result, locks)
    accepted, rejected, by_day = [], [], {}
    for ids in pairs:
        try:
            accepted.append(_evaluate_pair(data, result, ids, locks, excluded,
                                           lunch, sides, locations, by_day))
        except ValueError as exc:
            rejected.append({"lessons": list(ids), "reason": str(exc)})
    return {"term": data["config"]["term"], "accepted": accepted, "rejected": rejected}


def compare_swap(data, result, spec, *, locks=None):
    """Evaluate one teacher-selected pair without writing a new timetable."""
    if not isinstance(spec, dict):
        raise ValueError("请提供两项课次、午餐点与观察线分区")
    report = screen_swaps(data, result, [spec.get("lessons")], spec.get("destinations"),
                          spec.get("zones"), locks=locks)
    if report["rejected"]:
        raise ValueError(report["rejected"][0]["reason"])
    return report["accepted"][0]


def swap_example():
    """Small synthetic one-day, six-subject timetable for the 20 + 20 example."""
    data = empty_dataset()
    data["config"].update(term="DEMO-P4", title="两班互换合成算例", days=1,
                          periods_per_day=6, scheduling_mode="flexible")
    # Group, language and HL/SL structure satisfy the regular scheduling audit.
    subjects = [("语文", 1, "zh"), ("英语", 2, "en"), ("经济", 3, ""),
                ("历史", 3, ""), ("物理", 4, ""), ("数学", 5, "")]
    for period, (name, group, language) in enumerate(subjects, 1):
        data["courses"].append(dict(id=f"C{period}", name=name, family=name, group=group,
                                    language=language, periods=1, capacity=20,
                                    level="HL" if period > 3 else "SL"))
    result = {"status": "FEASIBLE", "lessons": [], "sections": []}
    spec = {"lessons": ["P4-A", "P4-B"], "destinations": [], "zones": []}
    for cohort, room, side, to_left in (("A", "L1", "L", 4), ("B", "R1", "R", 15)):
        data["rooms"].append(dict(id=room, capacity=22))
        spec["zones"].append({"地点": room, "侧别": side, "楼栋": "X", "楼层": 3})
        students = [f"{cohort}{n:02d}" for n in range(1, 21)]
        for i, sid in enumerate(students):
            target = "L1" if i < to_left else "R1"
            data["students"].append(dict(id=sid, admin_class=target))
            spec["destinations"].append({"星期": 1, "学生": sid, "午餐点": target})
        for p, course in enumerate(data["courses"], 1):
            tid = f"T{3 if p == 4 else p}-{cohort}"
            if p != 4:  # The same teacher covers P3 and P4 for each cohort.
                data["teachers"].append(dict(id=tid))
            data["qualifications"].append(dict(teacher=tid, course=course["id"]))
            data["choices"].extend(dict(student=sid, course=course["id"]) for sid in students)
            section = f"{course['id']}-{cohort}"
            result["sections"].append(dict(id=section, course=course["id"], teacher=tid,
                                           students=list(students), block=0))
            result["lessons"].append(dict(id=f"P{p}-{cohort}", start=p - 1, duration=1,
                                          kind="theory", section=section, room=room))
    return normalize(data), result, spec


def main(argv=None):
    import argparse
    import json
    from pathlib import Path
    from bridge.common import load, records
    from bridge import resolve_lunch
    from .io import import_bytes

    parser = argparse.ArgumentParser(description="离线复核已获准比较的第四节课次对")
    parser.add_argument("--demo", action="store_true", help="仅运行合成算例")
    parser.add_argument("--data", type=Path, help="对应学期的排课输入 JSON")
    parser.add_argument("--result", type=Path, help="同一版本的求解结果 JSON")
    parser.add_argument("--pairs", type=Path, help="课次甲、课次乙两列的 CSV，至多 32 对")
    parser.add_argument("--dest", type=Path, help="午餐点 CSV，配合班级表时作为逐人例外")
    parser.add_argument("--classes", type=Path, help="班级午餐点 CSV，使用本学期学生表")
    parser.add_argument("--zones", type=Path, help="经确认的观察线分区 CSV")
    parser.add_argument("--locks", type=Path, help="本次需额外保护的锁定课次 JSON 数组")
    parser.add_argument("--out", type=Path, help="新建的校内对照报告 JSON 路径")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            if any((args.data, args.result, args.pairs, args.dest, args.classes, args.zones, args.locks)):
                parser.error("--demo 只可与 --out 配合，不能混用自有数据")
            data, result, spec = swap_example()
            report = screen_swaps(data, result, [spec["lessons"]], spec["destinations"], spec["zones"])
        else:
            if not all((args.data, args.result, args.pairs, args.zones, args.dest or args.classes, args.out)):
                parser.error("请提供 --data --result --pairs --zones --out 以及 --dest 或 --classes")
            if args.data.suffix.lower() != ".json":
                parser.error("--data 请使用排课输入 JSON")
            data = import_bytes(args.data.read_bytes(), args.data.name)
            result = json.loads(args.result.read_text(encoding="utf-8-sig"))
            locks = json.loads(args.locks.read_text(encoding="utf-8-sig")) if args.locks else []
            if not isinstance(locks, list):
                parser.error("锁定课次应为 JSON 数组")
            fields = ("课次甲", "课次乙")
            pairs = [[row[k] for k in fields] for _, row in records(load(args.pairs), fields, "候选表")]
            destinations = load(args.dest) if args.dest else None
            if args.classes:
                destinations = resolve_lunch(data["students"], load(args.classes), destinations)
            report = screen_swaps(data, result, pairs, destinations, load(args.zones), locks=locks)
        text = json.dumps(report, ensure_ascii=False, indent=2)
        if args.out:
            with args.out.open("x", encoding="utf-8") as stream:
                stream.write(text + "\n")
            print(f"通过 {len(report['accepted'])} 对，排除 {len(report['rejected'])} 对。请在校内复核报告。")
        else:
            print(text)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    except (AttributeError, KeyError, IndexError, TypeError):
        parser.error("文件结构不符，请使用同一学期的排课数据、求解结果与锁定课次")
    return 0 if report["accepted"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
