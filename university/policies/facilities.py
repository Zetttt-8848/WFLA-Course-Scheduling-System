"""Summarize nominal capacity evidence, never infer free rooms or seats."""
from argparse import ArgumentParser
from collections import Counter
from datetime import date
import json

from .offerings import TERM, metadata, rooms, school_ids, summarize


def inventory(school_id):
    data = summarize(school_id)
    seats = list(rooms(school_id))
    service = Counter(x["service"] for x in seats)
    if set(service) - {None, "Offline", "In Service"}:
        raise ValueError("Unrecognized room service flag")
    if any(x["service"] and x["edition"] != "Fall 2026 (1272)" for x in seats):
        raise ValueError("Check service term first")
    data.update({
        "with_service_flag": len(seats) - service[None],
        "listed_in_service": service["In Service"] if len(seats) != service[None] else None,
        "listed_offline": service["Offline"] if len(seats) != service[None] else None,
        "verified_free_rooms": None,
        "verified_enrollment_limits": None,
        "verified_eligible_students": None,
        "official_teaching_rooms": None,
    })
    return data


def progress_rows():
    for school_id in school_ids():
        info = inventory(school_id)
        yield {
            "school_id": school_id, "term": TERM, "scenario_id": "public_room_inventory",
            "run_id": metadata(school_id)["version"], "evidence_type": "real_partial",
            "coverage": {k: v for k, v in info.items() if k not in ("term", "school_id")},
            "status": "reference_only",
            "blocker": "no_verified_availability_enrollment_limits_or_student_requests",
            "artifact_path": f"university/policies/public/{school_id}/index.json",
        }


def tables():
    fields = {
        "school_id": "院校", "room_records": "场地记录", "with_capacity": "单一容量值",
        "with_service_flag": "本学期状态记录", "listed_in_service": "列为在用",
        "listed_offline": "列为停用", "verified_free_rooms": "核实逐时可用",
        "courses": "公开课表课程标识", "section_keys": "班次键", "meeting_rows": "时段记录",
        "timed_rows": "固定钟点", "dated_timed_rows": "有日期及固定钟点",
        "timed_room_matches": "固定钟点且房间匹配",
        "complete_dated_room_sections": "全部时段日期地点齐备的班次键",
        "verified_enrollment_limits": "核实名额上限", "official_total_ug_sections": "官方本科班次总数",
    }
    summary = [list(fields.values())]
    records = [["学校域名", "教学楼或设施", "房间或识别名", "公布容量", "服务状态", "类型",
                "设备或补充", "适用范围", "版本", "快照", "来源编号", "来源"]]
    for school in school_ids():
        totals = inventory(school)
        summary.append([totals[key] for key in fields])
        for r in rooms(school):
            records.append([
                school, r["building"], r["room"], r["capacity"], r["service"], r["kind"],
                r["features"], r["capacity_basis"], r["edition"], date.fromisoformat(r["snapshot"]),
                r["source_key"], r["source"],
            ])
    notes = [
        ["口径", "解释"],
        ["范围", "各校公开名录、场地设施、历史报道等来源的逐室证据。含会议、活动及教学用途，不同清单的范围差异很大。"],
        ["版本", "学期表示研究对象。单室资料以版本列为准，未注明学期或历史来源均须向学校核定后使用。"],
        ["空白", "空白为未核实或无法比较。计数 0 仅表示当前已读样本中没有符合条件的记录。"],
        ["容量", "按校方公布的配置记录，可能含助教席、活动席等。不能当作招生人数、剩余名额或全校教室容量。"],
        ["状态", "In Service 表示目录列为在用，Offline 表示列为停用。两者均不提供任意具体钟点的空房证明。"],
        ["抽取范围", "校级课表列只计 public 中已成批提取的课程。其他学校见 profiles.json 的逐条样例。"],
        ["课表层次", "注册处清单含不同教学层次与异地课程。时段按班次键分组，尚未合并合班或同课异号。"],
        ["房间匹配", "同校内按楼名和房号匹配，统一大小写和连续空格。只有匹配到房间记录，才算该行具有匹配证据。"],
        ["设施例外", "CMU 采用 S26 旧表，重复楼码和房号去重。Tepper 1308 有冲突值不填。详见 FACILITIES.md。"],
    ]
    return {"逐校资料": summary, "口径": notes, "逐室证据": records}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--xlsx")
    args = parser.parse_args()
    if args.xlsx:
        from university.reports import export_book
        export_book(args.xlsx, tables())
    print(json.dumps([inventory(s) for s in school_ids()], indent=2))


if __name__ == "__main__":
    main()
