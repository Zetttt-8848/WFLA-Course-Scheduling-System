"""Summarize lesson detail rows locally. Never write a student-level table."""
import argparse
import sys
from collections import Counter, defaultdict
from pathlib import Path

if __package__:
    from .common import code, day_of, load, number, records, save
    from .line_screen import LINE_FIELDS, OD_FIELDS, screen
else:  # python p4_bridge.py
    from common import code, day_of, load, number, records, save
    from line_screen import LINE_FIELDS, OD_FIELDS, screen

DETAIL = ("课次", "星期", "起始节", "节数", "课型", "教室", "人数", "学生")
DEST = ("星期", "学生", "午餐点")
CHECK_FIELDS = ("星期", "表内人数", "已知起点", "待安排", "缺第四节", "起点未知",
                "午餐点未知", "有效OD", "原地", "异地", "仅午餐表")
ORIGIN_FIELDS = ("星期", "第四节地点", "人数")


def destination_map(rows):
    lookup = {}
    for i, row in records(rows, DEST, "午餐点表"):
        key = day_of(row), code(row["学生"], "学生")
        if key in lookup:
            raise ValueError(f"午餐点表第 {i} 行星期和学生重复")
        lookup[key] = code(row["午餐点"], "午餐点", optional=True)
    return lookup


def resolve_lunch(students, classes, exceptions=None):
    """Resolve class assignments locally. An explicit '?' cancels any default."""
    roster, defaults, days = {}, {}, set()
    for i, row in records(students, (), "学生表"):
        if {"id", "grade", "admin_class"} <= row.keys():
            student, grade, group = row["id"], row["grade"], row["admin_class"]
        elif {"学生", "年级", "行政班"} <= row.keys():
            student, grade, group = row["学生"], row["年级"], row["行政班"]
        else:
            raise ValueError(f"学生表第 {i} 行缺少学生、年级或行政班")
        sid = code(student, "学生")
        if sid in roster:
            raise ValueError(f"学生表第 {i} 行学生编码重复")
        roster[sid] = code(grade, "年级"), code(group, "行政班", optional=True)
    for i, row in records(classes, ("星期", "年级", "行政班", "午餐点"), "班级午餐点表"):
        day = day_of(row)
        days.add(day)
        key = day, code(row["年级"], "年级"), code(row["行政班"], "行政班")
        if key in defaults:
            raise ValueError(f"班级午餐点表第 {i} 行星期、年级和行政班重复")
        defaults[key] = code(row["午餐点"], "午餐点", optional=True)
    overrides = destination_map([] if exceptions is None else exceptions)
    for day, sid in overrides:
        if sid not in roster:
            raise ValueError("午餐例外表有学生代号不在学生表中")
        days.add(day)
    return [{"星期": day, "学生": sid,
             "午餐点": overrides.get((day, sid), defaults.get((day, *group), ""))}
            for day in sorted(days) for sid, group in roster.items()]


def _fourth_period(timetable_rows):
    # The roster for each day includes students listed in *any* lesson that day.
    attendees, fourth, seen = defaultdict(set), {}, set()
    for i, row in records(timetable_rows, DETAIL, "课次明细"):
        if "查看对象" in row:
            raise ValueError("只能使用课次明细，不能使用学生、教室等展开视图")
        day = day_of(row)
        start = number(row["起始节"], "起始节", maximum=12)
        duration = number(row["节数"], "节数", maximum=12)
        if start + duration > 13:
            raise ValueError(f"课次明细第 {i} 行超出单日 12 节范围")
        lesson = code(row["课次"], "课次")
        if (day, lesson) in seen:
            raise ValueError(f"课次明细第 {i} 行有重复课次，请核对导出视图")
        seen.add((day, lesson))
        raw = row["学生"]
        if not isinstance(raw, str):
            raise ValueError(f"课次明细第 {i} 行学生应为英文分号分隔的代号")
        members = [code(s, "学生") for s in raw.split(";")] if raw.strip() else []
        count = number(row["人数"], "人数", minimum=0)
        if count != len(members) or count != len(set(members)):
            raise ValueError(f"课次明细第 {i} 行人数不符或学生重复")
        attendees[day].update(members)
        if not start <= 4 < start + duration:
            continue
        room = code(row["教室"], "教室", optional=True)
        pending = row["课型"] == "待安排" or lesson.startswith("UNASSIGNED:")
        if pending and room:
            raise ValueError(f"课次明细第 {i} 行待安排与已填教室矛盾")
        for student in members:
            key = day, student
            if key in fourth:
                raise ValueError(f"课次明细第 {i} 行存在同一学生第四节冲突")
            fourth[key] = (room, "待安排" if pending else "起点未知")
    if not attendees:
        raise ValueError("缺少课次明细")
    return attendees, fourth


def analyze(timetable_rows, destinations=None, zones=None):
    """Report disjoint gaps. Missing destinations count only for known origins."""
    attendees, fourth = _fourth_period(timetable_rows)
    if zones is not None and destinations is None:
        raise ValueError("分区筛查还需要午餐点表")
    lunch = destination_map([] if destinations is None else destinations)
    unmatched = Counter(day for day, sid in lunch if sid not in attendees.get(day, ()))
    checks, origins, od = [], Counter(), Counter()
    for day in sorted(attendees.keys() | unmatched.keys()):
        counts = Counter()
        for sid in attendees[day]:
            room, gap = fourth.get((day, sid), ("", "缺第四节"))
            if not room:
                counts[gap] += 1
                continue
            origins[day, room] += 1
            counts["已知起点"] += 1
            destination = lunch.get((day, sid))
            if not destination:
                counts["午餐点未知"] += 1
                continue
            od[day, room, destination] += 1
            counts["有效OD"] += 1
            counts["原地" if room == destination else "异地"] += 1
        counts.update({"星期": day, "表内人数": len(attendees[day]), "仅午餐表": unmatched[day]})
        item = {field: counts[field] for field in CHECK_FIELDS}
        if destinations is None:
            for field in ("午餐点未知", "有效OD", "原地", "异地", "仅午餐表"):
                item[field] = None
        checks.append(item)
    origin_rows = [dict(zip(ORIGIN_FIELDS, (*key, n))) for key, n in sorted(origins.items())]
    od_rows = [dict(zip(OD_FIELDS, (*key, n))) for key, n in sorted(od.items())]
    lines = screen(od_rows, zones, attendees) if zones is not None else []
    return {"checks": checks, "origins": origin_rows, "od": od_rows, "line": lines}


def main(argv=None):
    parser = argparse.ArgumentParser(description="从 WFLA 课次明细提取第四节地点与午餐起讫汇总")
    parser.add_argument("timetable", help="UTF-8 课次明细 CSV")
    parser.add_argument("--dest", help="每日个人午餐点，或配合班级表作为个人例外")
    parser.add_argument("--students", help="学生代号、年级与行政班 CSV")
    parser.add_argument("--classes", help="每日各班午餐点 CSV")
    parser.add_argument("--zones", help="经确认的观察线分区 CSV")
    parser.add_argument("--out", required=True, type=Path, help="尚不存在的输出目录")
    args = parser.parse_args(argv)
    if bool(args.students) != bool(args.classes):
        parser.error("--students 与 --classes 需要同时提供")
    try:
        lunch = load(args.dest) if args.dest else None
        if args.classes:
            lunch = resolve_lunch(load(args.students), load(args.classes), lunch)
        report = analyze(load(args.timetable), lunch, load(args.zones) if args.zones else None)
        args.out.mkdir(parents=True, exist_ok=False)
        save(args.out / "checks.csv", CHECK_FIELDS, report["checks"])
        save(args.out / "p4_origins.csv", ORIGIN_FIELDS, report["origins"])
        if lunch is not None:
            save(args.out / "p4_od.csv", OD_FIELDS, report["od"])
        if args.zones:
            save(args.out / "line.csv", LINE_FIELDS, report["line"])
    except FileExistsError:
        parser.error("输出已存在，请换一个新目录")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print("已写入", args.out, "。请先核对 checks.csv，汇总仍仅供校内复核。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
