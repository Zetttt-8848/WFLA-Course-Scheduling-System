"""Screen aggregate origin/destination counts against one confirmed cut."""
import argparse
import sys
from collections import Counter, defaultdict

if __package__:
    from .common import code, day_of, load, number, records, save
else:  # python line_screen.py
    from common import code, day_of, load, number, records, save

LINE_FIELDS = ("星期", "有效OD", "左向右", "右向左", "同侧", "原地", "路线未知", "穿越", "对冲潜力")
OD_FIELDS = ("星期", "第四节地点", "午餐点", "人数")


def zone_map(zones):
    """L/R must mean a crossing is mandatory for all opposite-side pairs."""
    lookup = {}
    for i, row in records(zones, ("地点", "侧别"), "观察线分区"):
        place = code(row["地点"], "地点")
        side = str(row["侧别"]).strip().upper()
        if place in lookup or side not in ("L", "R", "?"):
            raise ValueError(f"分区第 {i} 行地点重复或侧别不是 L、R、?")
        lookup[place] = side
    return lookup


def classify(origin, destination, sides):
    if not origin or not destination:
        return "路线未知"
    if origin == destination:
        return "原地"
    start, end = sides.get(origin, "?"), sides.get(destination, "?")
    if "?" in (start, end):
        return "路线未知"
    if start == end:
        return "同侧"
    return "左向右" if start == "L" else "右向左"


def screen(od, zones, days=()):
    sides = zone_map(zones)
    totals = defaultdict(Counter)
    seen = set()
    for i, row in records(od, OD_FIELDS, "起讫表"):
        day = day_of(row)
        origin = code(row["第四节地点"], "第四节地点")
        dest = code(row["午餐点"], "午餐点")
        key = day, origin, dest
        if key in seen:
            raise ValueError(f"起讫表第 {i} 行重复，请先按星期、起点和终点汇总")
        seen.add(key)
        totals[day][classify(origin, dest, sides)] += number(row["人数"], "人数")
    lines = []
    for day in sorted(set(days) | totals.keys()):
        counts = totals[day]
        right, left = counts["左向右"], counts["右向左"]
        lines.append({"星期": day, "有效OD": sum(counts.values()),
                      "左向右": right, "右向左": left, "同侧": counts["同侧"],
                      "原地": counts["原地"], "路线未知": counts["路线未知"],
                      "穿越": right + left, "对冲潜力": min(right, left)})
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(description="按校方确认的观察线分区筛查起讫人数")
    parser.add_argument("od", help="p4_od.csv")
    parser.add_argument("--zones", required=True, help="分区 CSV，含地点、侧别")
    parser.add_argument("--out", required=True, help="尚不存在的输出 CSV 路径")
    args = parser.parse_args(argv)
    try:
        lines = screen(load(args.od), load(args.zones))
        save(args.out, LINE_FIELDS, lines)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print("已写入", args.out, "。仅反映起讫关系，无法推断实际相遇或等待时间。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
