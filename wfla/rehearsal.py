"""Replay the full P4 bridge and room checks against the synthetic benchmark only."""
import argparse
from collections import defaultdict
from itertools import combinations
import json
from pathlib import Path
from random import Random

from bridge import analyze, resolve_lunch
from .audit import audit
from .intake import school_demo
from .io import csv_bytes, timetable_rows
from .room_swap import eligible_lesson_ids, screen_swaps
from .schema import day_period


def rehearse(data, result):
    expected = school_demo(22)
    if data != expected or result.get("status") not in ("FEASIBLE", "OPTIMAL") or audit(expected, result):
        raise ValueError("此演练仅接受原版 264 人预分班合成快速样例和通过审计的配套结果")
    # This random partition is deliberately unrelated to the digits of room codes.
    # It is only for exercising the mapping code. No campus layout is encoded.
    ordinary = sorted(r["id"] for r in data["rooms"] if r["types"] == "普通")
    rng = Random(8848)
    rng.shuffle(ordinary)
    zones = [{"地点": room, "侧别": "LR"[i % 2]} for i, room in enumerate(ordinary)]
    groups = sorted({(s["grade"], s["admin_class"]) for s in data["students"]})
    classes = [{"星期": day, "年级": grade, "行政班": group, "午餐点": ordinary[i]}
               for i, (grade, group) in enumerate(groups) for day in range(1, 6)]
    destinations = resolve_lunch(data["students"], classes)
    result_rows = analyze(timetable_rows(data, result), destinations, zones)
    eligible = eligible_lesson_ids(data, result)
    by_day = defaultdict(list)
    for lesson in result["lessons"]:
        if lesson["id"] in eligible:
            by_day[day_period(data, lesson["start"])[0]].append(lesson["id"])
    # Select up to six per weekday before looking at any movement scores.
    pairs = [list(pair) for _, ids in sorted(by_day.items()) for pair in list(combinations(sorted(ids), 2))[:6]]
    candidates = screen_swaps(data, result, pairs, destinations, zones) if pairs else {"accepted": [], "rejected": []}
    rows = [{"课次甲": a, "课次乙": b} for a, b in pairs]
    summary = [{"星期": item["day"], "课次甲": item["lessons"][0], "课次乙": item["lessons"][1],
                "原穿越": item["before"]["crossings"], "新穿越": item["after"]["crossings"],
                "原对冲": item["before"]["counterflow"], "新对冲": item["after"]["counterflow"],
                "原学生转场": item["before"]["student_moves"], "新学生转场": item["after"]["student_moves"],
                "原教师转场": item["before"]["teacher_moves"], "新教师转场": item["after"]["teacher_moves"],
                "原路线未知": item["before"]["unknown"], "新路线未知": item["after"]["unknown"]}
               for item in candidates["accepted"]]
    return {"classes": classes, "lunch": destinations, "zones": zones, **result_rows,
            "pairs": rows, "comparison": summary}, dict(source="synthetic", seed=8848, **candidates)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="New output directory from wfla.fast_feasible --out")
    path = parser.parse_args().directory
    try:
        tables, report = rehearse(*(json.loads((path / (key + ".json")).read_text(encoding="utf-8"))
                                  for key in ("input", "result")))
        out = path / "pilot"
        out.mkdir(exist_ok=False)
        for name, rows in tables.items():
            if rows:
                (out / f"{name}.csv").write_bytes(csv_bytes(rows))
        (out / "swaps.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        (out / "README.txt").write_text(
            "仅供合成演练。行政班午餐地点和普通教室左右两侧均由固定随机置换生成，无真实地理含义。"
            "其他起点保留未知。每个工作日按课次代号顺序最多取六对，各自与原表比较。"
            "先读 checks.csv，再看 line.csv 与 comparison.csv。swaps.json 保留驳回原因和审计明细。"
            "所有结果均不能推断现场效果。", encoding="utf-8-sig")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps({"synthetic": True, "accepted": len(report["accepted"]),
                      "rejected": len(report["rejected"]), "known_od": sum(r["有效OD"] for r in tables["checks"])}))


if __name__ == "__main__":
    main()
