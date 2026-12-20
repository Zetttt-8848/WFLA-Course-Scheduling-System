"""Filterable, independently reproducible evidence map. No official student outcomes."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import sys

from . import load_profiles


DATA = Path(__file__).with_name("evidence_index.json")
BASE = DATA.parents[1]
TERM = "2026-fall"
VERSION = "2026-12-20"
FIELDS = (
    "timed", "dated", "ug_timed", "ug_dated", "room_reference", "class_limit",
    "dated_limit", "joint_clock_room_limit", "links", "reservations",
)
EXTENTS = ("example", "legacy", "department", "division", "broad", "case")
LABELS = {
    "timed": "已列时刻",
    "dated": "同条起止日期",
    "ug_timed": "有本科依据的时段",
    "ug_dated": "本科依据且有日期",
    "room_reference": "时段有教室容量参考",
    "class_limit": "班次上限或分母",
    "dated_limit": "时段含日期及限额",
    "joint_clock_room_limit": "日期与时刻及班限和室容同条",
    "links": "明示联选或成组规则",
    "reservations": "明示预留或优先",
}


def _read(path):
    return json.loads((BASE / path).read_text("utf8"))


def _scope(key, extent, scope, guide, source, unit, count, timed, note, **metrics):
    """The denominator is local to the named source. Additional fields never borrow rows."""
    if (not key or extent not in EXTENTS or not scope or not note or not source.startswith("https://")
            or type(count) is not int or count < 1 or not (BASE / guide).is_file()
            or set(metrics) - set(FIELDS)):
        raise ValueError(f"Invalid source scope {key}")
    result = dict(dataset=key, extent=extent, scope=scope, unit=unit, records=count,
                  source_example=source, guide="university/" + guide, limitations=note)
    for field in FIELDS:
        result[field] = timed if field == "timed" else metrics.get(field)
    for field in FIELDS[:-2]:
        x = result[field]
        if x is not None and (type(x) is not int or x < 0):
            raise ValueError(f"Invalid evidence count {key} {field}")
    for child, parent in (("dated", "timed"), ("ug_timed", "timed"), ("ug_dated", "dated"),
                          ("ug_dated", "ug_timed"), ("room_reference", "timed"),
                          ("dated_limit", "dated"), ("joint_clock_room_limit", "dated_limit"),
                          ("joint_clock_room_limit", "room_reference")):
        if result[child] is not None and (result[parent] is None or result[child] > result[parent]):
            raise ValueError(f"Inconsistent {child} count in {key}")
    return result


def _broad(scopes):
    from ..observations import mit, review
    from . import offerings, rosters

    reviewed = {k: review.stats(list(review.times(k))) for k in
                ("mit.edu", "cornell.edu", "illinois.edu", "columbia.edu")}
    m = reviewed["mit.edu"]
    scopes["mit.edu"].append(_scope(
        "mit-ug", "broad", "注册处课表与目录 U 标记匹配", "observations/README.md",
        mit.PDF, "本科时间行", mit.summary()["section_lines"], m["meeting_patterns"],
        "剔除取消、测验等。850 条省略时长的时间行按一小时解释。部分原行拆为多段。",
        dated=m["dated"], ug_timed=m["meeting_patterns"], ug_dated=m["dated"]))
    for school in ("illinois.edu", "caltech.edu", "cornell.edu", "columbia.edu"):
        inventory = school in {"illinois.edu", "caltech.edu"}
        table = offerings if inventory else rosters
        summary = table.summarize(school)
        ug = reviewed.get(school, {})
        cap = {}
        if school == "columbia.edu":
            cap = {"class_limit": summary["sections_with_denominator"], "dated_limit": 0}
        label, limitation = {
            "cornell.edu": ("Cornell 课程名册 FA26",
                            "原分母混合校区与层次。本科时间限 MAIN、ITH、UG。迁移留出校，只核对事实。"),
            "illinois.edu": ("Course Explorer 秋季学科表",
                             "本科只按课程本科课时和明确限制过滤。教室名义容量不能证明当季开放。"),
            "columbia.edu": ("Columbia College Bulletin 院系页",
                             "本科时间取 UN、GU。限额按班号计公开分母，不合并共享席位。"),
            "caltech.edu": ("Caltech 秋季课表", "混合层次，缺逐班日期和本科筛选依据。"),
        }[school]
        places = {r["room_id"] for r in offerings.rooms(school) if r["capacity"] is not None}
        matches = sum(r["clock_status"] == "fixed" and r["room_id"] in places
                      for r in table.meetings(school))
        scopes[school].append(_scope(
            school.split(".")[0] + "-roster", "division" if school == "columbia.edu" else "broad",
            label, "policies/PUBLIC.md" if inventory else "policies/ROSTERS.md",
            next(table.meetings(school))["source"], "原课表行", summary["meeting_rows"],
            summary["timed_rows"], limitation, dated=summary["dated_timed_rows"],
            ug_timed=ug.get("meeting_patterns"), ug_dated=ug.get("dated"),
            room_reference=matches, links="注册组件分组" if school == "cornell.edu" else None,
            **cap))


def _southern(scopes):
    from . import atlanta, rice_cases, rice_data

    base = rice_data.summarize()
    scopes["rice.edu"].append(_scope(
        "rice-index", "broad", "Rice 202710 学科目录", "policies/RICE.md",
        next(rice_data.meetings())["source"], "原课表行", base["meeting_rows"], base["timed_rows"],
        "未用校历补逐班日期。另有三个系的重合明细，不能重复计数。", dated=0))
    for subject in rice_cases.subjects():
        listing = [r for r in rice_cases.meetings(subject) if r["primary"]]
        ug = sum(bool(r["ug_listed"]) for r in listing)
        scopes["rice.edu"].append(_scope(
            "rice-" + subject.lower(), "case", f"Rice {subject} 有时刻主班号",
            "policies/RICE_RESERVATIONS.md" if subject == "COMP" else "policies/RICE_CASES.md",
            listing[0]["source"], "主班号时刻行", len(listing), len(listing),
            "排除附加外部班号。仅显式列举本科资格的行计入本科时间，共享组需另查。",
            dated=sum(bool(r["first"] and r["last"]) for r in listing),
            ug_timed=ug, ug_dated=sum(bool(r["ug_listed"] and r["first"] and r["last"])
                                      for r in listing),
            class_limit=len({r["ref"] for r in listing if r["section_max"] is not None}),
            dated_limit=sum(bool(r["first"] and r["last"]) and r["section_max"] is not None
                            for r in listing), room_reference=0, joint_clock_room_limit=0,
            reservations="COMP 140 入学批次" if subject == "COMP" else None,
            links="官方跨列与共享上限"))
    slots = list(atlanta.meetings())
    scopes["gatech.edu"].append(_scope(
        "atlanta-math", "department", "Georgia Tech Atlanta 数学系", "policies/ATLANTA.md",
        slots[0]["source"], "班号", len(slots), sum(r["clock_status"] == "fixed" for r in slots),
        "本科目录仅证实课程层次。室容仅取 AV Seating，排除借用前后学期对照值。",
        ug_timed=sum(r["clock_status"] == "fixed" and bool(r["ug_catalog_listed"]) for r in slots),
        ug_dated=0, dated=0, links="指定数学课讲课与 Studio 同字母匹配",
        room_reference=sum(r["clock_status"] == "fixed" and r["nominal_capacity"] is not None
                           for r in slots)))


def _department(scopes):
    from . import enrollment, quarter

    for school, topic in (("ucsd.edu", "CSE"), ("nyu.edu", "CSCI-UA"), ("northwestern.edu", "STAT")):
        sub = enrollment.summarize(school)
        rows = list(enrollment.sections(school))
        extra = {}
        if school == "ucsd.edu":
            extra = dict(class_limit=sub["section_limit_candidates"], dated_limit=0,
                         reservations="候补优先与专业限制")
        elif school == "nyu.edu":
            extra = dict(links="仅限双向组件，保留矛盾")
        else:
            extra = dict(reservations="部分预先分配班次")
        scopes[school].append(_scope(
            "dept-" + topic.lower(), "department", topic + " 院系表", "policies/ENROLLMENT.md",
            rows[0]["source"], "院系行", len(rows), sub["timed_slots"],
            {"ucsd.edu": "限额为参考，排除两条 9999，缺时刻。",
             "nyu.edu": "有单向及相互矛盾的讨论班说明。与旧基线重叠。",
             "northwestern.edu": "与六院表有交集。部分讨论时刻与分班资格需核。"}[school],
            dated=0, ug_dated=0,
            ug_timed=sum(len(r["slots"]) for r in rows if r.get("audience") in {"UG", "UG/G"}),
            **extra))
    for school in quarter.IDS:
        base = quarter.summarize(school)
        rows = list(quarter.meetings(school))
        west = school == "ucla.edu"
        scopes[school].append(_scope(
            "ucla-phil-cs" if west else "dartmouth-eng", "department",
            "UCLA Philosophy 与 CS 31" if west else "Dartmouth Engineering",
            "policies/QUARTER.md", rows[0]["source"], "院系行", len(rows), base["timed"],
            ("本科栏仅指官方本科编号段。CS 31 按白天解释，候选组件未获授权。"
             if west else "本科栏按目录链接直接匹配。未将 X-hour 视为必到。"),
            dated=0, ug_dated=0, ug_timed=base.get("ug_catalog_band", base.get("timed_ug_catalog")),
            room_reference=base["room_capacity"], links=None if west else "四对跨列及跨学期连续要求"))


def _new(scopes):
    from . import berkeley, northwestern

    base = berkeley.summarize()
    rows = [r for r in berkeley.meetings() if r["start"]]
    ug = [r for r in rows if r["band"] in {"lower", "upper"}]
    limits = [r for r in rows if r["section_max"] is not None]
    scopes["berkeley.edu"].append(_scope(
        "berkeley-eecs", "department", "Berkeley EECS 双表与九班索引",
        "policies/BERKELEY.md", rows[0]["source"], "CCN 班号", base["ccns"], len(rows),
        "本科仅按官方编号段。9 条日期及限额来自约五个月前的索引，日期含复习周。室容与限额存在差异。",
        ug_timed=len(ug), dated=sum(bool(r["first"] and r["last"]) for r in rows),
        ug_dated=sum(bool(r["first"] and r["last"]) for r in ug),
        room_reference=base["with_room_reference"], class_limit=len(limits),
        dated_limit=sum(bool(r["first"] and r["last"]) for r in limits),
        joint_clock_room_limit=sum(bool(r["first"] and r["last"] and r["room_evidence"])
                                   for r in limits),
        reservations="早期索引预留对象", links="两个占位分班案例及本研对应课程"))
    nu = northwestern.summarize()
    scopes["northwestern.edu"].append(_scope(
        "northwestern-six", "division", "Northwestern 六院 5040",
        "policies/NORTHWESTERN.md", northwestern.ROOT, "班号", nu["class_numbers"],
        nu["timed_entries"] - nu["dated_exam_rows"],
        "扣除已确认的 18 条期中。其余未确认多时段仍可能包含考试或非常规活动。实验时刻不完整。",
        room_reference=nu["room_lookup"], dated=0,
        ug_timed=sum(bool(r["ug_catalog"]) and r["role"] != "midterm"
                     for r in northwestern.meetings()), ug_dated=0,
        links="化学八组双向班次要求，两条矛盾单列"))


def _legacy(scopes):
    from . import replay

    summary, rows = replay.check_snapshot()
    for item in summary:
        key = item["school_id"]
        scopes[key].append(_scope(
            "legacy-" + key.split(".")[0], "legacy", "2026-12-19 旧版时段子样本",
            "policies/README.md", next(r["url"] for r in rows if r["school_id"] == key),
            "旧课表行", item["meeting_rows"], item["meeting_rows"] - item["rows_missing_time"],
            "只用于重放和核对。与新版本可能重叠，不累计。",
            dated=item["rows_with_calendar"]))


def _simulations():
    # Keep experiments outside observation rows. Do not import school-wide success rates.
    links = _read("hybrid/registry.json")
    il = _read("illinois/preregistration.json")
    rows = []
    for school, info, scope, path in (
            ("rice.edu", links, "有条件的双课联选与预留假设", "hybrid"),
            ("gatech.edu", links, "两个 MATH 课号与 Studio 子集", "hybrid"),
            ("illinois.edu", il, "第三学期示例篮子与模拟请求", "illinois")):
        if (info["term"] != TERM or info["evidence_type"] != "public_simulation"
                or (path == "hybrid" and school not in info)
                or (path == "illinois" and info["school_id"] != school)):
            raise ValueError("Simulation registry changed")
        rows.append(dict(school_id=school, term=TERM, scope=scope, registry_id=info["id"],
                         evidence_type="public_simulation", guide=f"university/{path}/README.md",
                         actual_enrollment_outcome=None))
    return rows


def build():
    """Rebuild from approved, committed evidence. No network requests or solver runs."""
    from ..baseline.replay import payload
    from . import conflict_rules, offerings, travel

    profiles = load_profiles()
    names = {s["domain"]: s["cn"] for s in payload()["schools"]}
    if set(names) != set(profiles):
        raise ValueError("Check school identity")
    scopes = defaultdict(list)
    _broad(scopes)
    _southern(scopes)
    _department(scopes)
    _new(scopes)
    _legacy(scopes)
    if set(scopes) - set(profiles):
        raise ValueError("Unmapped school ID")
    rides = Counter(row["school_id"] for row in travel.routes())
    policies = Counter(c["school_id"] for c in conflict_rules.records() if c["layer"] != "gap")
    records = []
    for school, p in sorted(profiles.items()):
        c = p["calendar"]
        examples = []
        for sample in p["observed"]:
            src = p["sources"][sample["source"]]
            if src["edition"] not in ("Fall 2026", "Autumn 2026"):
                raise ValueError("Wrong observation term")
            examples.append(dict(days=sample["days"], start=sample["start"], end=sample["end"],
                                 scope=sample["label"], source=src["url"]))
        card = _scope(
            "example-" + school.split(".")[0], "example", "原始周内时刻示例",
            "policies/README.md", examples[0]["source"], "示例时段", len(examples), len(examples),
            "仅为公开局部示例，若与其他来源重合不得合计。")
        inventory = list(offerings.rooms(school))
        records.append(dict(
            school_id=school, name=names[school], system=p["system"], first=c["first"], last=c["last"],
            calendar_source=p["sources"][c["source"]]["url"],
            calendar_end_source=(p["sources"][c.get("last_source", c["source"])]["url"]
                                 if c["last"] is not None else None),
            weekly_templates=len(p["templates"]), sample_intervals=len(examples),
            observed_scopes=len(scopes[school]), nominal_rooms_in_first_inventory=sum(
                r["capacity"] is not None for r in inventory),
            conflict_cards=policies[school], travel_cards=rides[school],
            official_all_ug_section_count=None, actual_seat_availability=None,
            samples=examples, datasets=[card] + scopes[school]))
    return dict(version=VERSION, term=TERM, evidence_type="real_partial", schools=records,
                simulations=_simulations())


def load():
    return json.loads(DATA.read_text("utf8"))


def progress_rows():
    """One row per school. Field support counts only, never pooled enrollment outcomes."""
    data = load()
    for s in data["schools"]:
        rows = [d for d in s["datasets"] if d["extent"] != "example"]
        yield dict(
            school_id=s["school_id"], term=data["term"], scenario_id="offering_evidence_index",
            run_id="scope-v1-20261220", evidence_type="real_partial",
            status="reference_only", blocker="no_verified_enrollment_or_full_institution_denominator",
            artifact_path="university/policies/evidence_index.json",
            coverage={"example_intervals": s["sample_intervals"],
                      "dataset_keys": [d["dataset"] for d in rows],
                      "fields_with_support": [k for k in FIELDS if any(d[k] for d in rows)]},
        )


def select(data, *, school=None, extent=None, required=(), dataset=None):
    """All filters apply to the SAME dataset. Unsupported measurements are null."""
    if set(required) - set(FIELDS) or (extent is not None and extent not in EXTENTS):
        raise ValueError("Invalid evidence filter")
    matched = []
    for entry in data["schools"]:
        if school is not None and entry["school_id"] != school:
            continue
        for item in entry["datasets"]:
            if ((extent is not None and item["extent"] != extent)
                    or (dataset is not None and item["dataset"] != dataset)
                    or any(not item[k] for k in required)):
                continue
            matched.append(dict(school_id=entry["school_id"], name=entry["name"],
                                term=data["term"], evidence_type=data["evidence_type"], **item))
    return matched


def summary(data):
    return {"school_ids": len(data["schools"]), "source_groups": len(select(data)),
            "schools_beyond_examples": sum(bool(e["observed_scopes"]) for e in data["schools"]),
            "simulation_registries_by_school": len(data["simulations"]),
            "schools_with": {k: len({r["school_id"] for r in select(data, required=[k])})
                             for k in FIELDS}}


def _write_csv(path, rows):
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(rows[0])
        for row in rows[1:]:
            writer.writerow(["'" + x if isinstance(x, str) and x.lstrip().startswith(
                ("=", "+", "-", "@")) else x for x in row])


def _tables(data, selected):
    from ..inventory import as_table

    keep = {row["school_id"] for row in selected}
    basic, examples = [], []
    for item in data["schools"]:
        if item["school_id"] in keep:
            basic.append({k: v for k, v in item.items() if k not in ("datasets", "samples")})
            for sample in item["samples"]:
                examples.append(dict(school_id=item["school_id"], **sample))
    sims = [s for s in data["simulations"] if s["school_id"] in keep]
    sheets = {
        "本校资料": as_table(basic),
        "条件筛选": as_table(selected),
        "局部示例": as_table(examples),
        "字段说明": [["字段", "含义"], *([key, LABELS[key]] for key in FIELDS),
                   ["records", "分母以 unit 为准，跨来源不累加。"],
                   ["空值", "本来源未核实该字段。"],
                   ["0", "该范围没有检出相应证据。"],
                   ["public_simulation", "公开资料与模拟请求组成的局部实验。"]],
    }
    if sims:
        sheets["局部仿真"] = as_table(sims)
    return sheets


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--school")
    parser.add_argument("--extent", choices=EXTENTS)
    parser.add_argument("--dataset")
    parser.add_argument("--has", choices=FIELDS, action="append", default=[])
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--xlsx", type=Path)
    parser.add_argument("--snapshot", type=Path)
    args = parser.parse_args()
    if args.snapshot:
        data = build()
        args.snapshot.parent.mkdir(exist_ok=True, parents=True)
        with args.snapshot.open("x", encoding="utf8") as out:
            json.dump(data, out, ensure_ascii=False, indent=2)
            out.write("\n")
    else:
        data = load()
    if args.check and build() != data:
        raise SystemExit("Evidence changed; inspect source versions before replacing the index")
    selected = select(data, school=args.school, extent=args.extent, required=args.has,
                      dataset=args.dataset)
    if not selected:
        raise SystemExit("No dataset matched the filter")
    if args.csv or args.xlsx:
        tables = _tables(data, selected)
        if args.csv:
            _write_csv(args.csv, tables["条件筛选"])
        if args.xlsx:
            from ..reports import export_book
            export_book(args.xlsx, tables)
    result = selected if any((args.school, args.has, args.dataset, args.extent)) else summary(data)
    print(json.dumps(result, indent=2, ensure_ascii=not sys.stdout.encoding.lower().startswith("utf")))


if __name__ == "__main__":
    main()
