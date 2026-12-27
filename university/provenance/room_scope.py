"""Link administrative controls to same-campus published room counts only.

A schedule, event reservation process and room catalog cannot grant the right
to use a room at a particular time. No usable-room inventory is emitted.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ..campus.protocol import digest
from .registry import DAY, HERE, _decoded, allowed_url, build

FILE = HERE / "room_scope.json"
GAPS = ("room_control", "authorized_uses", "active_dates", "time_windows",
        "existing_bookings", "release_rules", "required_equipment", "exceptions")


def reconcile(inventory, controls):
    keys = inventory["school_ids"]
    if set(controls) != set(keys) or len(keys) != 41:
        raise ValueError("Need one review for each frozen institution")
    seen = set()
    rows = []
    for item in inventory["schools"]:
        key = item["school_id"]
        ref = controls[key]
        if (set(ref) != {"source", "reviewed", "unit", "locator", "rule", "unresolved"} or
                ref["reviewed"] != DAY or not all(isinstance(s, str) and s.strip() for s in ref.values()) or
                not allowed_url(key, ref["source"]) or ref["source"] in seen):
            raise ValueError(f"{key} invalid source or scope")
        seen.add(ref["source"])
        nr = sum(s["records"] for s in item["room_references"])
        nc = sum(s["with_capacity"] for s in item["room_references"])
        if (nr, nc) != (item["room_records"], item["with_capacity"]) or not 0 <= nc <= nr:
            raise ValueError(f"{key} inconsistent inventory")
        rows.append(dict(school_id=key, name=item["cn"], room_records=nr, capacity_count=nc,
                         capacity_unspecified=nr - nc, verified_room_windows=None,
                         term_specific_authorization=None, evidence_type="real_partial",
                         status="reference_only", **ref))
    return {"schema": "room-controls-20261227", "review_term": inventory["term"],
            "campuses": len(rows), "room_records": sum(r["room_records"] for r in rows),
            "records_with_capacity": sum(r["capacity_count"] for r in rows),
            "unknown_capacity_records": sum(r["capacity_unspecified"] for r in rows),
            "missing_for_complete_inventory": list(GAPS), "rows": rows}


def audit():
    return reconcile(build(), _decoded(FILE))


def markdown(report):
    lines = [
        "# 逐校教室使用条件", "",
        f"2026 年 12 月 27 日核对 {report['campuses']} 个院校页面。"
        f"关联[前期校方房间表](SCHOOL_INDEX.md)的 {report['room_records']:,} 条房间记录，"
        f"其中 {report['records_with_capacity']:,} 条有容量，{report['unknown_capacity_records']} 条未列。"
        "同一行仅表示同校。所引政策的范围未必包含该校房间表中的全部记录。", "",
        "正式入模仍需要对每个房间和时段逐一核验管理单位、允许用途、起止日期、开放窗口、"
        "既有预订、优先权与释放规则、设备和例外。本表不能授权分配房间。"
        "未核得全校可用资源的学校，使用窗口与已授权数量均为未知。", "",
        "有些页面只涉及教室类型、院系、教学时段建议、活动预约或业务归口。"
        "保留适用范围，不将局部偏好、过时日期或建议自动变成硬约束。", "",
        "| 学校 | 已列容量行 / 记录行 | 适用单位及校方依据 | 限制与流程 | 尚缺 |",
        "| --- | ---: | --- | --- | --- |",
    ]
    for r in report["rows"]:
        lines.append(f"| {r['name']} | {r['capacity_count']} / {r['room_records']} | "
                     f"[{r['unit']}]({r['source']}) | {r['rule']} | {r['unresolved']} |")
    lines += ["", "使用 \x60python -m university.provenance.room_scope\x60 离线核对。"
              "将 \x60--out 输出目录\x60 加到命令后，可导出含页面定位和核查日的 JSON 与 Excel。"
              "来源版本和具体适用范围以校方原页为准。", "",
              f"报告 SHA-256 \x60{digest(report)}\x60", ""]
    return "\n".join(lines)


def export(report, dest):
    from ..reports import export_book
    dest.mkdir(exist_ok=True, parents=True)
    (dest / "room_scope.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", "utf8")
    tab = [("学校", "域名", "房间表行数", "已标容量", "容量未知", "校管窗口已核", "适用单位",
            "流程与限制", "仍需证明", "原页定位", "核对日期", "校方链接")]
    for r in report["rows"]:
        tab.append(tuple(r[k] for k in ("name", "school_id", "room_records", "capacity_count",
                                         "capacity_unspecified", "verified_room_windows", "unit",
                                         "rule", "unresolved", "locator", "reviewed", "source")))
    export_book(dest / "room_scope.xlsx", {"教室使用条件核对": tab})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    report = audit()
    expected = markdown(report)
    target = HERE / "ROOM_SCOPE.md"
    if args.refresh:
        target.write_text(expected, encoding="utf8", newline="\n")
    if target.read_text("utf8") != expected:
        raise ValueError("Stale room evidence")
    if args.out:
        export(report, args.out)
    print(digest(report), report["campuses"], report["room_records"], report["records_with_capacity"])


if __name__ == "__main__":
    main()
