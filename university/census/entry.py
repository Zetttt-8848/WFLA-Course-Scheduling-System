"""Cross-check released CDS B1 cells before displaying them next to other populations."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import json

from .faculty_detail.extension import cds_entry, cds_more
from .faculty_detail.extension.audit import read

FIELDS = ("first_time_first_year", "other_first_year", "other_degree", "other_for_credit")
LABELS = ("首次入学一年级", "其他一年级", "其他攻读学位", "其他修学分")
BASIS = ("full_time", "part_time")


def check(row):
    """Missing is not zero, including where a subtotal mathematically implies zero."""
    for j, field in enumerate(FIELDS):
        items = [row[basis][j] for basis in BASIS]
        if not all(x is None or (type(x) is int and x >= 0) for x in items):
            raise ValueError("Invalid entry count")
        expected = None if None in items else sum(items)
        if expected != row["all"][j]:
            raise ValueError(f"Mixed attendance bases for {field}")
    if row["unknown"] != sum(row[b].count(None) for b in BASIS):
        raise ValueError("Mismatched missing entries")
    if sum(row["totals"]) != row["undergraduates"]:
        raise ValueError("B1 population mismatch")
    for basis, enrolled in zip(BASIS, row["totals"], strict=True):
        known = [v for v in row[basis] if v is not None]
        if sum(known) > enrolled or (len(known) == len(FIELDS) and sum(known) != enrolled):
            raise ValueError("Published enrollment cells do not add up")


@lru_cache(maxsize=1)
def panels():
    first = read(cds_entry.FILE)
    rest = read(cds_more.FILE)
    review = json.loads(Path(__file__).with_name("review.json").read_text("utf8"))
    if set(first["facts"]).intersection(rest["facts"]) or first["columns"] != rest["columns"]:
        raise ValueError("Conflicting CDS B1 sources")
    out = {}
    for k, stats in cds_more.inventory().items():
        src = first if k in first["facts"] else rest
        data = src["facts"][k]
        ref = src["sources"][k]
        values = {b: [data[b][src["columns"].index(col)] if data else None for col in FIELDS]
                  for b in BASIS}
        mode = stats["mode"]
        if data:
            totals = [data[b][-1] for b in BASIS]
            locator = ref.get("table") or ("B1 p." + str(ref["page"]) if ref.get("page") else "B1")
            url = ref["url"]
            stamp = ref["accessed_utc"]
            fingerprint = ref["selected_sha256"]
        else:
            prior, = [r for r in review if r["school_id"] == k and r["fall_year"] == ref["year"]
                      and r["subject"] == "enrollment" and any(p["name"] == "B1" for p in r["panels"])]
            panel, = [p for p in prior["panels"] if p["name"] == "B1"]
            counts, = panel["rows"].values()
            totals = [counts[panel["columns"].index(b)] for b in BASIS]
            url, locator, stamp = prior["url"], panel["locator"], prior["checked_utc"]
            fingerprint = None
        flag = stats.get("year_qualification", "")
        if stats.get("header_conflict") or "header" in flag:
            note = "题头与题干年份不一致，保留原表提示"
        elif flag.startswith("edition"):
            note = "只核到报告版次，未确认统计日"
        else:
            note = "按表列秋季或学校统计日"
        row = dict(**values, all=[stats.get(col) for col in FIELDS],
                   term=stats["term"], mode=mode, note=note, totals=totals,
                   degree=stats.get("degree_seeking"), undergraduates=stats["undergraduates"],
                   unknown=stats["unreported_detail_cells"], locator=locator, url=url,
                   accessed=stamp, selected_sha256=fingerprint, uc_delta=stats.get("uc_minus_all"),
                   degree_delta=stats.get("uc_minus_degree"), ipeds_delta=stats.get("minus_same_fall_ipeds"))
        check(row)
        out[k] = row
    return out


def worksheets(schools):
    overview = [["学校 ID", "学校", "CDS 时点", "全日制", "非全日制", "本科人数", "攻读学位",
                 *LABELS, "未列分项数", "UC 减本科", "UC 减学位", "同期本科减 IPEDS", "核查方式", "年份说明"]]
    cells = [["学校 ID", "CDS 时点", "时制", "入学身份字段", "入学身份", "公布人数", "分项状态",
              "定位", "核读日 UTC", "校方来源", "所取字段摘要"]]
    for k, record in schools.items():
        r = record["entry"]
        check(r)
        overview.append([k, record["name"], r["term"], *r["totals"], r["undergraduates"], r["degree"],
                         *r["all"], r["unknown"], r["uc_delta"], r["degree_delta"], r["ipeds_delta"],
                         r["mode"], r["note"]])
        for b in BASIS:
            for col, name, count in zip(FIELDS, LABELS, r[b], strict=True):
                cells.append([k, r["term"], b, col, name, count, "缺少分项" if count is None else "有数",
                              r["locator"], r["accessed"], r["url"], r["selected_sha256"]])
    return {"CDS 本科分项": overview, "CDS 核对明细": cells}
