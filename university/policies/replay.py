"""Recompute the impact of local calendars on the fixed public time extract.

Each row is a single pattern, not a section or registration. No term boundary
is inferred for a row lacking its own published dates. No student is simulated.
"""
from argparse import ArgumentParser
from collections import defaultdict
from datetime import date, timedelta, time
import json
from pathlib import Path

from . import DAYS, load_profiles, review_pattern, teaching_dates


def _plain_dates(days, first, last):
    current, stop = date.fromisoformat(first), date.fromisoformat(last)
    while current <= stop:
        if DAYS[current.weekday()] in days:
            yield current.isoformat()
        current += timedelta(days=1)


def check_row(profile, row):
    """Separate missing times from missing dates and actual calendar arithmetic."""
    result = {
        "school_id": profile["school_id"], "subject": row["subject"],
        "ref": row["ref"], "index": row["index"], "course": row["course"],
        "section": row["section"], "component": row["type"],
        "complete_times": row["complete"], "days": row["days"],
        "start": row["start"], "end": row["end"],
        "first": row["first"], "last": row["last"], "url": row["url"],
        "calendar_source": profile["calendar"]["source"],
        "template_comparison": None, "template_sources": None,
        "plain": None, "calendar": None, "removed": None, "added": None,
    }
    if not all((row["days"], row["start"], row["end"])):
        return {**result, "status": "missing_time"}
    check = review_pattern(profile, row["days"], row["start"], row["end"])
    result.update(template_comparison=check["template_comparison"],
                  template_sources=[r["source"] for r in check["matched_templates"]])
    if not row["first"] or not row["last"]:
        return {**result, "status": "missing_dates"}
    c = profile["calendar"]
    if row["first"] < c["first"] or not c["last"] or row["last"] > c["last"]:
        return {**result, "status": "bounds_not_verified"}
    days = set(teaching_dates(profile, row["days"], row["first"], row["last"],
                              start=row["start"], end=row["end"]))
    old = set(_plain_dates(row["days"], row["first"], row["last"]))
    result.update(plain=len(old), calendar=len(days), removed=sorted(old - days),
                  added=sorted(days - old), status="expanded" if days else "empty")
    return result


def check_snapshot(data=None):
    if data is None:
        from university.baseline.replay import payload
        data = payload()
    schools = {s["id"]: s["domain"] for s in data["schools"]}
    profiles = load_profiles()
    groups = defaultdict(list)
    seen = set()
    for row in data["detail"]:
        key = schools[row["id"]]
        unique = key, row["subject"], row["ref"], row["index"]
        if unique in seen:
            raise ValueError("Duplicate meeting row")
        seen.add(unique)
        groups[key].append(check_row(profiles[key], row))
    summaries, records = [], []
    for school, rows in sorted(groups.items()):
        assessed = [r for r in rows if r["calendar"] is not None]
        compare = [r for r in rows if r["template_comparison"] in {"exact", "different"}]
        summaries.append({
            "school_id": school, "meeting_rows": len(rows),
            "references": len({(r["subject"], r["ref"]) for r in rows}),
            "rows_missing_time": sum(r["status"] == "missing_time" for r in rows),
            "timed_missing_dates": sum(r["status"] == "missing_dates" for r in rows),
            "bounds_not_verified": sum(r["status"] == "bounds_not_verified" for r in rows),
            "rows_with_calendar": len(assessed),
            "rows_without_occurrences": sum(r["status"] == "empty" for r in assessed) if assessed else None,
            "plain_occurrences": sum(r["plain"] for r in assessed) if assessed else None,
            "calendar_occurrences": sum(r["calendar"] for r in assessed) if assessed else None,
            "removed": sum(len(r["removed"]) for r in assessed) if assessed else None,
            "added": sum(len(r["added"]) for r in assessed) if assessed else None,
            "rows_with_comparison": len(compare),
            "template_exact": sum(r["template_comparison"] == "exact" for r in compare) if compare else None,
        })
        records.extend(rows)
    return summaries, records


def tables(summaries, rows):
    columns = ["学校域名", "时段条目", "班号数", "缺星期或时刻", "有时刻缺日期",
               "日期边界未核定", "可展开条目", "展开后无课次", "逐星期课次",
               "校历课次", "删去课次", "新增课次", "可比较模板条目", "精确匹配"]
    details = [["学校域名", "科目", "班号", "行号", "课程", "班别", "环节", "整组有时刻",
                "星期", "开始", "结束", "首日", "末日", "班次出处", "主历编号", "模板对照",
                "模板编号", "逐星期课次", "校历课次", "删去日期", "新增日期", "展开状态"]]
    for r in rows:
        vals = [r[k] for k in ("school_id", "subject", "ref", "index", "course", "section",
                                "component", "complete_times", "days")]
        vals.extend(time.fromisoformat(r[k]) if r[k] else None for k in ("start", "end"))
        vals.extend(date.fromisoformat(r[k]) if r[k] else None for k in ("first", "last"))
        vals.extend([r["url"], r["calendar_source"], r["template_comparison"],
                     ", ".join(r["template_sources"] or []), r["plain"], r["calendar"],
                     ", ".join(r["removed"] or []), ", ".join(r["added"] or []), r["status"]])
        details.append(vals)
    notes = [
        ["口径", "解释"],
        ["范围", "复现基线公开班次中各条时段。一次班号内多行分别计课次，未核验合班、跨列或实际举行。"],
        ["对照", "在同一首末日期内，逐星期循环与学校校历校正两种计数。只计明确时刻与日期且在常规学期内的条目。"],
        ["数量", "各行课次合计会重复计算并行教室、合班或同一堂课。不代表到课、需求规模、资源占用或选课成功率。"],
        ["整组有时刻", "基线 complete 表示班号所有时段均有钟点。同班号还有未知时段时，有时刻各行依然可单独核算。"],
        ["数据不足", "missing_time 缺星期或时刻。missing_dates 缺班次首末日。bounds_not_verified 超出已核学期。"],
        ["展开状态", "expanded 有候选教学日期，empty 没有候选日期，需要人工追查。逐星期与校历均非实际到课证明。"],
        ["模板", "exact 为本校模板之一命中，different 为未命中，unknown 为缺模板。没有时刻的行不参与。"],
        ["证据", "主历和模板编号依学校域名对应同版 profiles.json。学校政策窗口与换课规则不作为硬冲突。"],
    ]
    profiles = load_profiles()
    refs = [["学校域名", "编号", "版本", "字段", "提取日期", "网址"]]
    for summary in summaries:
        school = summary["school_id"]
        refs.extend([school, key, src["edition"], src["locator"],
                     date.fromisoformat(src["extracted"]), src["url"]]
                    for key, src in profiles[school]["sources"].items())
    return {"校历复核": [columns] + [list(s.values()) for s in summaries],
            "口径": notes, "逐条核查": details, "编号来源": refs}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--xlsx")
    parser.add_argument("--jsonl", help="Meeting-row audit, one JSON object per line")
    args = parser.parse_args()
    summaries, rows = check_snapshot()
    if args.xlsx:
        from university.reports import export_book
        export_book(args.xlsx, tables(summaries, rows))
    if args.jsonl:
        path = Path(args.jsonl)
        path.parent.mkdir(exist_ok=True, parents=True)
        with path.open("w", encoding="utf8", newline="\n") as file:
            for row in rows:
                file.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps(summaries, indent=2))


if __name__ == "__main__":
    main()
