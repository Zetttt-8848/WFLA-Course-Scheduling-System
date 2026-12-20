"""Cross-reference both USC engineering guides to a single public fall inventory.

This is a diagnostic of course labels, units and weekly patterns. It has no
student, seat, eligibility or campus-registration denominator.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations, product
from pathlib import Path
import argparse
import re

from ....policies import usc
from ...model import digest, packed, read_json, write_rows
from ...verify import require
from ..viterbi import records as old
from . import records as new

VERSION = "usc-20263-chart-join-v1"
SUBJECTS = {"2025-26-handbook": old, "2026-06-sheets": new}
SUFFIX = "https://arr.usc.edu/registration-services/"
MANIFEST = new.BASE / "fall.json"
GAPS = (0, 15)


def slots(paths):
    """Leave an intact row for every fall cell, including all unnamed cells."""
    for edition, ps in paths.items():
        for p in ps:
            for (year, season, index), item in new.grid(p).items():
                if season != "fall":
                    continue
                yield {"edition": edition, "path": p["id"], "year": year, "row": index,
                       "program": p["program_id"], "name": p["name"], "track": p["track"],
                       "entry": p["entry_cs"], "scope": p["scope"], "pdf": p.get("source", old.PDF),
                       "page": p.get("pdf_page", p.get("page")), "panel": p["panel"],
                       "slot": item.get("slot"), "recommended": item.get("recommended", False),
                       "kind": item["kind"], "labels": item["codes"], "units": item["units"]}


def match(label, index):
    if label in index:
        return label, "exact"
    if label.upper() in index:
        return label.upper(), "case"
    key = label.upper()[:-1]
    if label.endswith("L") and key in index:
        if {"Lab", "Lecture/Lab"} & index[key]["component_pools"].keys():
            return key, "lab_candidate"
        return None, "no_lab_evidence"
    return None, "no_matching_panel"


def bounds(s):
    if not s:
        return None, None
    require(re.fullmatch(r"\d+(?:-\d+)?", s), "unit field")
    v = list(map(int, s.split("-")))
    return v[0], v[-1]


def credit_comparison(expected, record):
    lo, hi = bounds(expected)
    a, b = record["units_min"], record["units_max"]
    if None in (lo, hi, a, b):
        return "unknown"
    if lo == hi == a == b:
        return "exact"
    if hi < a or lo > b:
        return "disjoint"
    return "range_overlap"


def minute(v):
    h, m = map(int, v.split(":"))
    return h * 60 + m


def mask(record, gap=0):
    """A teaching-week projection. Right padding only, never crossing into another day."""
    require(record["fixed"] and record["intervals"], "unresolved time")
    result = 0
    for i in record["intervals"]:
        a, b = minute(i["start"]), min(1440, minute(i["end"]) + gap)
        require(0 <= a < b and i["days"], "time")
        for name in i["days"]:
            offset = "MTWRFSU".index(name) * 1440
            result |= ((1 << (b-a))-1) << (offset+a)
    return result


@dataclass(frozen=True)
class Candidate:
    course: str
    ids: tuple[str, ...]
    busy: int


def options(index, components, label, units, gap=0):
    """One section of each ordinary type. Exclude mixed structures pending link evidence."""
    key, method = match(label, index)
    result = {"label": label, "course": key, "match": method, "source": None,
              "basis": None, "retrieved": None, "components": None, "sections": None,
              "with_time": None, "shared_ids": None, "clearance_icons": None,
              "credit": None, "offered_units": None, "unknown_time_types": None,
              "candidate_products": None, "nonoverlap": None, "status": method,
              "verified_registration": None, "available_seats": None}
    if key is None:
        return result, []
    info = index[key]
    groups = defaultdict(list)
    rows = components[key]
    for row in rows:
        groups[row["component"]].append(row)
    anchors = [i for i in rows if i["component"].startswith("Lecture")]
    ratings = [credit_comparison(units, i) for i in anchors]
    rating = next((c for c in ("exact", "range_overlap", "unknown", "disjoint") if c in ratings), "unknown")
    unknown = sorted(name for name, rs in groups.items() if not any(r["fixed"] for r in rs))
    result.update(source=info["source"], retrieved=info["retrieved"], basis=info["basis"],
                  components=sorted(groups), sections=len(rows), with_time=sum(r["fixed"] for r in rows),
                  shared_ids=sum(r["listings_for_id"] > 1 for r in rows),
                  clearance_icons=sum(r["clearance_icon"] for r in rows), credit=rating,
                  offered_units=sorted({i["units"] for i in anchors}), unknown_time_types=unknown)
    if rating in ("unknown", "disjoint"):
        result["status"] = "units_" + rating
        return result, []
    if any(r["identity_conflict"] for r in rows) or len({r["section"] for r in rows}) != len(rows):
        result["status"] = "identity_review"
        return result, []
    if not ("Lecture" in groups and groups.keys() <= usc.TYPES or
            len(groups) == 1 and next(iter(groups)) in {"Lecture/Lab", "Lecture/Discussion"}):
        result["status"] = "mixed_structure"
        return result, []
    if any(i["units_max"] != 0 for i in rows if not i["component"].startswith("Lecture")):
        result["status"] = "nonzero_secondary_units"
        return result, []
    if unknown:
        result["status"] = "unresolved_time"
        return result, []
    pools = [[r for r in rs if r["fixed"] and (not r["component"].startswith("Lecture") or
              credit_comparison(units, r) in ("exact", "range_overlap"))] for rs in groups.values()]
    feasible, considered = [], 0
    times = {r["section"]: mask(r, gap) for rs in pools for r in rs}
    for bunch in product(*pools):
        considered += 1
        busy = 0
        for r in bunch:
            flags = times[r["section"]]
            if flags & busy:
                break
            busy |= flags
        else:
            feasible.append(Candidate(key, tuple(i["section"] for i in bunch), busy))
    result.update(candidate_products=considered, nonoverlap=len(feasible),
                  status="time_candidate" if feasible else
                  "no_matching_timed_units" if not considered else "within_course_time_conflict")
    return result, feasible


def witness(by_row):
    """Exact DFS on this restricted projection only. Keep shared section IDs single-use."""
    order = sorted(by_row, key=lambda k: (len(by_row[k]), k))
    def visit(j, busy, courses, used):
        if j == len(order):
            return {}
        i = order[j]
        for c in by_row[i]:
            if busy & c.busy or c.course in courses or not used.isdisjoint(c.ids):
                continue
            tail = visit(j+1, busy | c.busy, courses | {c.course}, used.union(c.ids))
            if tail is not None:
                return {i: (c.course, c.ids), **tail}
        return None
    return visit(0, 0, set(), set()) if order else None


def restricted(by_row):
    if not by_row:
        return "no_closed_label_rows", None
    if not all(by_row.values()):
        return "unresolved_rows", None
    w = witness(by_row)
    return ("weekly_witness", w) if w else ("no_weekly_combination", None)


def smallest_conflict(by_row):
    """First lexicographic smallest subset without a weekly tuple. Only rows with candidates."""
    active = sorted(r for r in by_row if by_row[r])
    if len(active) < 2 or witness({r: by_row[r] for r in active}):
        return None
    for n in range(2, len(active) + 1):
        for keys in combinations(active, n):
            if witness({r: by_row[r] for r in keys}) is None:
                return list(keys)
    raise AssertionError("failed conflict replay")


def run():
    groups = defaultdict(list)
    for r in usc.sections("campus"):
        groups[r["course"]].append(r)
    panels = list(usc.courses("campus"))
    index = {r["course"]: r for r in panels}
    require(len(index) == len(panels) and index.keys() == groups.keys(), "duplicate panel")
    cache = {}
    def lookup(code, u, g):
        if (code, u, g) not in cache:
            cache[code, u, g] = options(index, groups, code, u, g)
        return cache[code, u, g]

    cells, terms, details = [], {}, []
    scope = {k: v.load_paths() for k, v in SUBJECTS.items()}
    for row in slots(scope):
        record = {k: row[k] for k in ("edition", "path", "year", "row", "units")}
        for label in row["labels"]:
            info, _ = lookup(label, row["units"], 0)
            extra, _ = lookup(label, row["units"], 15)
            details.append({**record, **info, "with_15_min": extra["nonoverlap"]})
        hits = [lookup(c, row["units"], 0)[0] for c in row["labels"]]
        key = row["path"], row["year"]
        term = terms.setdefault(key, {k: row[k] for k in ("edition", "path", "year", "program", "scope")})
        row.update(listed=sum(bool(h["course"]) for h in hits),
                   time_candidates=sum(h["status"] == "time_candidate" for h in hits),
                   exceptions=sorted({h["status"] for h in hits if h["status"] != "time_candidate"}),
                   closed_labels=row["kind"] in {"single", "one_of", "menu"})
        cells.append(row)
        term.setdefault("rows", []).append(row)
    for term in terms.values():
        rows = term.pop("rows")
        closed = [r for r in rows if r["closed_labels"]]
        term.update(cells=len(rows), closed_labels=len(closed),
                    outside_screen=[r["row"] for r in rows if not r["closed_labels"]],
                    missing_options=[r["row"] for r in closed if not r["time_candidates"]],
                    partial_option_lists=[r["row"] for r in closed if 0 < r["time_candidates"] < len(r["labels"])],
                    registration_approved=None, N=None, K=None)
        for gap in GAPS:
            by_row = {r["row"]: [c for label in r["labels"]
                                 for c in lookup(label, r["units"], gap)[1]] for r in closed}
            status, w = restricted(by_row)
            term[f"screen_{gap}"] = status
            term[f"conflict_{gap}"] = smallest_conflict(by_row)
            term[f"domain_counts_{gap}"] = {str(i): len(v) for i, v in by_row.items()}
            term[f"weekly_example_{gap}"] = {str(i): [label, list(ids)] for i, (label, ids) in w.items()} if w else None
    return cells, details, list(terms.values())

def summarize(payload):
    cells, details, terms = payload
    records = ("cells", "labels", "terms")
    result = dict(version=VERSION, school_id="usc.edu", term="2026-fall",
                  links=[SUFFIX, usc.GUIDE, usc.LINKS],
                  sha256={k: digest("".join(packed(x)+"\n" for x in rows).encode())
                          for k, rows in zip(records, payload, strict=True)}, comparisons={})
    for key in SUBJECTS:
        local, refs, screens = [[r for r in rows if r["edition"] == key] for rows in payload]
        result["comparisons"][key] = {
            "directory_ids": len({p["program"] for p in screens}),
            "grids": len({p["path"] for p in screens}), "fall_columns": len(screens),
            "fall_cells": len(local), "closed_label_cells": sum(r["closed_labels"] for r in local),
            "references": len(refs), "unique_labels": len({r["label"] for r in refs}),
            "potential_panels": len({r["course"] for r in refs if r["course"]}),
            "match_method": dict(Counter(r["match"] for r in refs)),
            "unit_comparison": dict(Counter(r["credit"] or "no_match" for r in refs)),
            "gap_screen": {
                str(gap): {
                    "outcomes": dict(Counter(r[f"screen_{gap}"] for r in screens)),
                    "has_conflict_subset": sum(bool(r[f"conflict_{gap}"]) for r in screens),
                    "witness_without_outside_rows": sum(not r["outside_screen"] and
                         r[f"screen_{gap}"] == "weekly_witness" for r in screens)
                } for gap in GAPS
            },
            "candidate_status": dict(Counter(r["status"] for r in refs)),
            "verified_seat_count": None, "N": None, "K": None, "pass_95": None}
    return result


def tables(payload):
    cells, details, terms = payload
    m = summarize(payload)
    report = [["培养图与开课核对", "读数规则"],
              ["数据", "2026 秋季公开班次。与两个版本的本科招生示例按图对齐，均无人员分母。"],
              ["字面匹配", "按原课号、大小写、末尾 L 有实验组件的候选依次登记。见注册处标签说明。"],
              ["组件", "讨论、实验与测验各选其一。不能保证教学班准许这个组合。"],
              ["周时刻投影", "每周同一模式，测验时段全部保留。两档统一间隔均为假设。未核日期、资格、房间和席位。"],
              ["范围", "只对单列、明确多选一和列全课号的菜单检查。一栏可同时有未定行和已知行之间的冲突。"],
              ["空白", "没有证据或不适用。示例、冲突与剩余需求均不能用于学生可行率。"],
              ["后缀说明", SUFFIX], ["组件说明", usc.GUIDE], ["联选限制", usc.LINKS]]
    comparisons = [["版本", "专业数", "图", "秋季栏", "格", "逐项课号", "课号去重", "候选面板",
                    "假设间隔分钟", "存在周组合", "含未定行", "已知行全有候选但冲突", "无明确课号行",
                    "含冲突子集", "有周组合且无投影外行"]]
    for edition, item in m["comparisons"].items():
        for g, screen in item["gap_screen"].items():
            o = screen["outcomes"]
            comparisons.append([edition, item["directory_ids"], item["grids"], item["fall_columns"],
                                item["fall_cells"], item["references"], item["unique_labels"],
                                item["potential_panels"], int(g), o.get("weekly_witness", 0),
                                o.get("unresolved_rows", 0), o.get("no_weekly_combination", 0),
                                o.get("no_closed_label_rows", 0), screen["has_conflict_subset"],
                                screen["witness_without_outside_rows"]])
    def show(rows, fields, labels):
        def value(v):
            if isinstance(v, list):
                return " · ".join(map(str, v))
            return packed(v) if isinstance(v, dict) else v
        return [labels.split()] + [[value(r[f]) for f in fields.split()] for r in rows]
    return {
        "说明": report, "两个版本": comparisons,
        "逐格核对": show(cells, "edition path name track entry scope year row slot kind recommended labels units "
                         "listed time_candidates closed_labels exceptions page panel pdf program",
                         "版本 图号 学位 方向 入门 范围 年级 行 分类 类型 建议 字面课号 学分 有对应 面板有组合 "
                         "纳入周检查 缺口 PDF页 分图 来源 专业ID"),
        "课号与班次": show(details, "edition path year row label course match units offered_units credit "
                         "basis components sections shared_ids clearance_icons with_time unknown_time_types "
                         "candidate_products nonoverlap with_15_min status retrieved source",
                         "版本 图号 年级 行 图内课号 开课页代码 匹配 学分 开课学分 核对 组件结构 "
                         "组成 班号数 跨列号 D标记 已定时刻 缺时刻组件 组合数 周无重叠 间隔15分 诊断 采集UTC 开课来源"),
        "周时刻投影": show(terms, "edition path year cells closed_labels outside_screen missing_options "
                         "partial_option_lists screen_0 conflict_0 domain_counts_0 weekly_example_0 "
                         "screen_15 conflict_15 domain_counts_15 weekly_example_15 program",
                         "版本 图号 年级 总格数 检查格数 未纳入行 零间隔缺项行 部分选项行 周时刻 零间隔冲突行 "
                         "各行组合 零间隔例证 间隔15分 15分冲突行 各行15分组合 15分例证 专业ID"),
    }


def check_and_export(dest=None, *, deep=False):
    from .fall_check import replay
    from ...model import read_rows
    payload = run()
    expected = read_json(MANIFEST)
    require(summarize(payload) == expected, "snapshot changed")
    if dest:
        from ....reports import export_book
        dest.mkdir(parents=True, exist_ok=True)
        for key, data in zip(("cells", "labels", "terms"), payload, strict=True):
            path = dest / (key+".jsonl")
            write_rows(path, data)
            require(digest(path.read_bytes()) == expected["sha256"][key], "export changed")
        submitted = read_rows(dest / "terms.jsonl")
        export_book(dest / "fall-crosswalk.xlsx", tables(payload))
    else:
        submitted = payload[-1]
    return replay(submitted, exhaustive=deep)


def progress_rows():
    for edition, data in read_json(MANIFEST)["comparisons"].items():
        base = dict(school_id="usc.edu", term="2026-fall", run_id=VERSION+"-"+edition,
                    status="reference_only", blocker="no_link_approval_or_requests_or_authorized_seats",
                    artifact_path="university/catalogs/pathways/viterbi26/FALL.md")
        factual = {"directory_ids", "grids", "fall_columns", "fall_cells", "closed_label_cells",
                   "references", "unique_labels", "potential_panels", "match_method", "unit_comparison"}
        yield dict(base, scenario_id="viterbi_label_inventory", evidence_type="real_partial",
                   coverage={k: v for k, v in data.items() if k in factual})
        for g, screen in data["gap_screen"].items():
            yield dict(base, scenario_id="viterbi_weekly_gap_"+g, evidence_type="public_simulation",
                       coverage=screen)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deep", action="store_true")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    print(packed(check_and_export(args.out, deep=args.deep)))
