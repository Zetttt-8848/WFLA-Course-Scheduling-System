"""Versioned non-additive Fall 2026 evidence inventory. All computations are offline."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import sys

from . import evidence_index as prior


DEFAULT = "engineering"
EDITIONS = (DEFAULT, "campus")
ROLES = ("anchor", "supplement", "earlier", "example", "context")
FIELDS, EXTENTS = prior.FIELDS, prior.EXTENTS
BASE = Path(__file__).parent


@dataclass(frozen=True)
class Keys:
    """IDs are comparable within one school, one term and one explicit namespace only."""
    namespace: str
    basis: str
    values: set
    clocks: set


def _keys(namespace, basis, rows, key, clock):
    identity = set()
    with_clock = set()
    for row in rows:
        value = key(row)
        if value is None or value == "" or isinstance(value, tuple) and any(v is None or v == "" for v in value):
            raise ValueError(f"Missing identifier in {namespace}")
        identity.add(value)
        if clock(row):
            with_clock.add(value)
    if not identity:
        raise ValueError(f"No identifiers in {namespace}")
    return Keys(namespace, basis, identity, with_clock)


def _attr(key):
    return lambda r: r[key]


def _timed(row):
    return bool(row.get("days") and row.get("start") and row.get("end"))


def _previous_keys():
    """Retain source denominators. Within-key observations may have several weekly intervals."""
    from . import (atlanta, berkeley, enrollment, northwestern, offerings, quarter, replay,
                   rice_cases, rice_data, rosters)

    keys = {}
    for sid in ("caltech.edu", "illinois.edu", "columbia.edu", "cornell.edu"):
        table = offerings if sid in {"caltech.edu", "illinois.edu"} else rosters
        keys[sid.split(".")[0] + "-roster"] = _keys(
            "ref", "公开课表 ref，可能包括合列或跨校区", table.meetings(sid), _attr("ref"),
            lambda r: r["clock_status"] == "fixed")
    keys["northwestern-six"] = _keys("class_number", "5040 学期 class number",
                                     northwestern.sections(), _attr("class_number"),
                                     lambda r: any(_timed(t) and t["role"] != "midterm" for t in r["slots"]))
    keys["rice-index"] = _keys("crn", "CRN", rice_data.meetings(), _attr("ref"),
                               lambda r: r["clock_status"] == "fixed")
    for subject in rice_cases.subjects():
        rows = (r for r in rice_cases.meetings(subject) if r["primary"])
        keys["rice-" + subject.lower()] = _keys("crn", "主 CRN", rows, _attr("ref"), _timed)
    for dataset, iterator, key in (
            ("atlanta-math", atlanta.meetings(), "ref"),
            ("berkeley-eecs", berkeley.meetings(), "ccn")):
        keys[dataset] = _keys(key, key, iterator, _attr(key), _timed)
    keys["dept-csci-ua"] = _keys("ref", "院系班号", enrollment.sections("nyu.edu"), _attr("ref"), _attr("slots"))
    keys["ucla-phil-cs"] = _keys("course_component_section", "课号与组件及班别",
                                 quarter.meetings("ucla.edu"),
                                 lambda r: (r["course"], r["component"], r["section"]), _timed)
    legacy, rows = replay.check_snapshot()
    for record in legacy:
        sid = record["school_id"]
        subset = (r for r in rows if r["school_id"] == sid)
        keys["legacy-" + sid.split(".")[0]] = _keys("ref", "旧版 ref", subset, _attr("ref"), _timed)
    return keys


def _add(schools, keys, sid, scope, *, ids=None, role="anchor", batch, note=None):
    record = dict(scope, release=batch, coverage_role=role, method_note=note)
    schools[sid]["datasets"].append(record)
    if ids:
        keys[scope["dataset"]] = ids


def _fall(schools, keys):
    from . import boston, brown, components, departments, emory, michigan, term_tables, tufts, yale
    scope = prior._scope
    for sid, slug, title, description, relationship in (
            ("princeton.edu", "princeton-cos", "Princeton 九门课",
             "排除九个取消班。31 个注册处班号和另 14 条 COS 126 课程表时段。空位并非上限。",
             "COS 126 小班制度及逐课联选条件"),
            ("stanford.edu", "stanford-math", "Stanford 数学及 MATH 51",
             "已消除两个页面的五条重复。只有 23 行有班别。", "MATH 51 须选讨论班"),
            ("nd.edu", "nd-calculus", "Notre Dame 数学 10350 与 12350",
             "按日间解释时刻，未证实具体配对权。", "两个本科课号互为同修")):
        m = components.summarize(sid)
        rows = list(components.meetings(sid))
        ids = None
        if sid != "stanford.edu":
            ids = _keys("course_section", "课号与班别", rows, lambda r: (r["course"], r["section"]), _timed)
        _add(schools, keys, sid, scope(
            slug, "department", title, "policies/COMPONENTS.md", rows[0]["source"], "课程表行",
            len(rows), m["timed"], description, dated=0, room_reference=m["room_capacity"],
            ug_timed=m["timed"] if sid == "nd.edu" else None, ug_dated=0 if sid == "nd.edu" else None,
            links=relationship, reservations="研究生及年级预留实例" if sid == "princeton.edu" else None),
            ids=ids, batch="P18")
    y = [r for r in yale.grouped() if r["suffix"] == "a"]
    count = sum(len(r["intervals"]) for r in y)
    _add(schools, keys, "yale.edu", scope(
        "yale-college", "division", "Yale College 明确限秋季的目录组", "policies/YALE.md",
        y[0]["listings"][0]["source"], "完整跨列组", len(y), count,
        "排除春秋未拆的组。一个组可能有多个时段。目录未给班号，不能计算班数。",
        dated=0, ug_timed=count, ug_dated=0), batch="P19",
        ids=_keys("aliases", "完整课程别名集合", y, lambda r: tuple(r["codes"]), _attr("intervals")))
    t = list(tufts.meetings())
    dates = [r for r in t if _timed(r) and r["first"] and r["last"]]
    _add(schools, keys, "tufts.edu", scope(
        "tufts-cs", "department", "Tufts CS", "policies/TUFTS.md", t[0]["source"],
        "课号与班别", len(list(tufts.sections())), sum(map(_timed, t)),
        "本科列为历史本科目录对照。只有 CS 118 注册渠道明列日期。另保留日历差异。",
        dated=len(dates), ug_timed=sum(_timed(r) and bool(r["code_in_ug_history"]) for r in t),
        ug_dated=sum(bool(r["code_in_ug_history"]) for r in dates),
        links="部分班别有实验要求"), batch="P20",
        ids=_keys("course_section", "课号与班别", t, _attr("key"), _timed))
    for sid, slug, title, note in (
            ("ufl.edu", "florida-hamilton", "Florida Hamilton School", "部分时段按本校节号展开。混合层次。"),
            ("uci.edu", "irvine-travel", "UC Irvine 交通相关课", "课程计划，含双层次合授，未列班号。"),
            ("georgetown.edu", "georgetown-sociology", "Georgetown 社会学", "六条有班别，按本科号段识别。"),
            ("wustl.edu", "washu-anthro", "WashU 人类学", "本科开课表标题为层次依据。"),
            ("vanderbilt.edu", "vanderbilt-visits", "Vanderbilt 访课选项",
             "访客清单仅作背景。271 条访课时刻不进入授课供给。")):
        m = departments.summarize(sid)
        rows = list(departments.records(sid))
        visitors = sid == "vanderbilt.edu"
        ug = sum(v for k, v in m["clock_level"].items() if k.startswith("undergraduate") or k == "dual_level")
        _add(schools, keys, sid, scope(
            slug, "case" if visitors else "department", title, "policies/DEPARTMENTS.md", rows[0]["source"],
            "访课选项" if visitors else "院系行", len(rows), m["timed_intervals"], note, dated=0,
            ug_timed=ug if not visitors else None, ug_dated=0 if not visitors else None),
            batch="P21", role="context" if visitors else "anchor",
            ids=_keys("class_number", "班号", rows, _attr("number"), _attr("intervals")) if sid == "ufl.edu" else None)
    r = list(brown.meetings())
    _add(schools, keys, "brown.edu", scope(
        "brown-cs", "department", "Brown 计算机科学", "policies/BROWN.md", r[0]["source"], "CRN",
        len(r), sum(map(_timed, r)), "含本研混合。Full 与班额保留，不能据此推算剩余名额。",
        dated=0, ug_timed=sum(_timed(v) and v["level_band"] in {"undergraduate", "both"} for v in r),
        ug_dated=0, class_limit=sum(v["section_max"] is not None for v in r), dated_limit=0),
        batch="P22", ids=_keys("crn", "CRN", r, _attr("crn"), _timed))
    bu = [r for r in boston.meetings() if r["role"] != "exam_window"]
    _add(schools, keys, "bu.edu", scope(
        "bu-cs", "department", "Boston University CAS 计算机科学 13 课", "policies/BOSTON.md",
        bu[0]["source"], "课程内班别", len(bu), sum(map(_timed, bu)),
        "排除三条考试预留。五条逐日讲课计划以计划首末日计。",
        dated=sum(bool(r["first"] and r["last"]) and r["date_basis"] == "syllabus" for r in bu),
        room_reference=sum(r["room_capacity"] is not None for r in bu), links="十课有明确组件要求"),
        batch="P23", ids=_keys("course_section", "课号与班别", bu, lambda r: (r["course"], r["section"]), _timed))
    for version, slug in (("2026-08-18", "michigan-aug"), ("2026-04-30", "michigan-apr")):
        rows = list(michigan.meetings(version))
        ids = _keys("class_id", "CSP class ID", rows, _attr("class_id"), _timed)
        _add(schools, keys, "umich.edu", scope(
            slug, "case", "Michigan Ann Arbor CSP " + version, "policies/MICHIGAN.md",
            rows[0]["source"], "班号", len(ids.values), sum(map(_timed, rows)),
            "仅为特殊项目表。没有全系供给和逐对对应关系。两版的差异不能确认撤班。",
            dated=0, links="指定讲课由讨论班自动带入", reservations="部分院系合作班为 CSP 预留"),
            batch="P24", ids=ids, role="anchor" if version.endswith("08-18") else "earlier")
    em = list(emory.meetings())
    ids = _keys("course_section", "课号与班别", em, _attr("section_key"), _attr("clock_usable"))
    _add(schools, keys, "emory.edu", scope(
        "emory-nbb", "department", "Emory NBB 本科项目", "policies/EMORY.md", em[0]["source"],
        "课程内班别", len(em), len(ids.clocks),
        "重复行按课号和班别合并，另有互注异号，不能视为独立供给。", dated=0,
        ug_timed=len(ids.clocks), ug_dated=0, links="NBB 201 与 BIOL 141 同修"), ids=ids, batch="P25")
    for sid, name, title, note in (
            ("ucdavis.edu", "davis-math", "UC Davis 数学本科表", "扣除取消班。同一 CRN 可有两段。"),
            ("jhu.edu", "hopkins-math", "Johns Hopkins 数学本科表", "扣除取消班。余下全部标为 Closed。"),
            ("unc.edu", "unc-classics", "UNC Chapel Hill 古典学", "四条多值 Seats 不取和。混合层次。")):
        info = term_tables.summarize(sid)
        rows = list(term_tables.sections(sid))
        ids = _keys("course_section", "课号与班别", rows, lambda r: (r["course"], r["section"]),
                    _attr("weekly_time_known")) if sid == "jhu.edu" else _keys(
                        "class_id", "班号", rows, _attr("class_id"), _attr("weekly_time_known"))
        ug = sid != "unc.edu"
        _add(schools, keys, sid, scope(
            name, "department", title, "policies/TERM_TABLES.md", rows[0]["source"], "已排除取消的班别",
            len(rows), info["timed_intervals"], note, dated=0,
            ug_timed=info["timed_intervals"] if ug else None, ug_dated=0 if ug else None,
            room_reference=info["room_references"], class_limit=info["listed_limits"], dated_limit=0,
            links="同一 CRN 续行，含讲课与讨论实证" if sid == "ucdavis.edu" else None),
            batch="P28", ids=ids)

def _usc(schools, keys, edition):
    from . import usc, usc_cases, usc_levels

    sid = "usc.edu"
    for release in ((DEFAULT,) if edition == DEFAULT else (edition, DEFAULT)):
        pilot = release == DEFAULT
        rows = list(usc.identities(release))
        ids = _keys("usc_section", "公开五位班号", rows, _attr("section"),
                    lambda r: r["intervals"] and all(_timed(v) for v in r["intervals"]))
        ug = sum(r["section"] in ids.clocks and any(
            usc_levels.undergraduate_band(c) for c in r["courses"]) for r in rows)
        _add(schools, keys, sid, prior._scope(
            "usc-" + release, "division" if pilot else "broad",
            "USC 19 个项目" if pilot else "USC 校级目录可核实项目",
            "policies/USC.md" if pilot else "policies/USC_CAMPUS.md", rows[0]["sources"][0],
            "唯一班号", len(rows), len(ids.clocks),
            "同号合并。时刻要求全部区间完整且同号数据一致。含考试保留窗口。"
            "本科按同号中至少一个 100–499 号段，不推断资格、联选或共享名额。",
            dated=0, ug_timed=ug, ug_dated=0, class_limit=sum(r["section_max"] is not None for r in rows),
            dated_limit=0, room_reference=0, links="通用组件规则，具体班别配对未证实"),
            batch="P26" if pilot else "USC-campus", ids=ids, note=usc_levels.SOURCE,
            role="anchor" if release == edition else "earlier")
    rows = list(usc_cases.components())
    ids = _keys("usc_section", "公开五位班号", rows, _attr("section"), _timed)
    _add(schools, keys, sid, prior._scope(
        "usc-four-courses", "case", "USC 四门课的独立大纲核验", "policies/USC_CASES.md",
        rows[0]["source"], "注册组件", len(rows), len(ids.clocks),
        "大纲日期仅部分组件明确，不作整学期首末日。教室为独立参考。所有班号均在 engineering 中。",
        ug_timed=sum(_timed(r) and usc_levels.undergraduate_band(r["course"]) for r in rows),
        ug_dated=0, dated=0, class_limit=sum(r["section_max"] is not None for r in rows),
        dated_limit=0, room_reference=sum(_timed(r) and r["room_capacity"] is not None for r in rows)),
        batch="P27", role="supplement", ids=ids, note=usc_levels.SOURCE)


def _cases(schools, keys):
    from . import course_cases as cases

    for sid, label, explanation in (
            (cases.BC, "MKTG 1021", "三个学分，二选一先修。仅限检索索引明确提供完整字段的记录。"),
            (cases.CMU, "计算机本科三课", "排除部分周五活动、考试和没有起止时刻的检查。"),
            (cases.UT, "M 408D", "讲课和讨论按同一个报名号成组。四个班号共用两个讲课时段。"),
            (cases.VU, "七个英语学分认可班", "与访客资格清单分开。一个班号也在 MHS 表内。"),
            (cases.UVA, "拉丁美洲研究", "仅有课号的教学行。KICH 远程时段按中部时间。层次待核实。"),
            (cases.HU, "CS 50 讲课日期", "每行单次讲课。小班候选、展示和测验另查。勿扩展为每周。"),
            (cases.UW, "翻译文学", "同标签的不同标题分别保留。缺星期的讨论班不算入时段。")):
        m = cases.summarize(sid)
        rows = list(cases.meetings(sid))
        ids = None
        if sid in (cases.BC, cases.VU):
            ids = _keys("course_section", "课号与班别", rows, _attr("public_section_label"), _attr("timed"))
        if sid == cases.UT:
            ids = _keys("unique_number", "Unique number", rows, _attr("registration_key"), _attr("timed"))
        if sid == cases.HU:
            ids = _keys("lecture_date", "单次讲课日期", rows, _attr("date"), _attr("timed"))
        if sid == cases.UW:
            ids = _keys("heading_code", "标题序号与课号及班别标签", rows,
                        lambda r: (r["heading"], r["course"], r["section"] or "not_listed"), _attr("timed"))
        _add(schools, keys, sid, prior._scope(
            sid.split(".")[0] + "-teaching", "case", label, "policies/COURSE_CASES.md", rows[0]["source"],
            "单次讲课日期" if sid == cases.HU else "课程表行", len(rows), m["timed"], explanation,
            dated=m["dated"], ug_timed=m["timed_ug"] if sid in cases.UG else None,
            ug_dated=m["dated"] if sid in cases.UG else None,
            links="同一编号按讲课和讨论合并" if sid == cases.UT else None),
            batch="P29", ids=ids)


def _san_diego(schools, keys):
    """Only for the enlarged campus edition. Keep the original CSE capacity table as a supplement."""
    from . import enrollment, san_diego

    sid = san_diego.SCHOOL
    previous, = [r for r in schools[sid]["datasets"] if r["dataset"] == "dept-cse"]
    previous.update(coverage_role="supplement",
                    method_note="原表 46 行中 45 行有完整班别。无班别的 CSE-090 不进入标识键集合。")
    complete = (r for r in enrollment.sections(sid) if r["section"])
    keys["dept-cse"] = _keys("course_section", "有完整班别的课号与班别", complete,
                             lambda r: (r["course"], r["section"]), _attr("slots"))
    rows = list(san_diego.meetings())
    lectures = [r for r in rows if r["component"] == "lecture"]
    ids = _keys("course_section", "讲课课号与完整班别", lectures,
                lambda r: (r["course"], r["section"]), _timed)
    if ids.values - keys["dept-cse"].values:
        raise ValueError("CSE lecture keys must match the original capacity table")
    dated = [r for r in rows if r["dates"] and _timed(r)]
    limits = [r for r in dated if r["section_max"] is not None]
    _add(schools, keys, sid, prior._scope(
        "ucsd-calendar", "case", "UC San Diego 三门 CSE 课程主页对照",
        "policies/SAN_DIEGO.md", lectures[0]["source"], "讲课班号", len(lectures), sum(map(_timed, rows)),
        "按 001 班别与院系主页路径核对。限额是目标。只对讲课计日期和限额。"
        "讨论段缺独立班号。日期是逐次进度，班号全部在 CSE 原始表内。",
        dated=len(dated), ug_timed=sum(map(_timed, rows)), ug_dated=len(dated),
        room_reference=sum(_timed(r) and r["nominal_capacity"] is not None for r in rows),
        class_limit=sum(r["section_max"] is not None for r in lectures), dated_limit=len(limits),
        joint_clock_room_limit=sum(r["nominal_capacity"] is not None for r in limits)),
        batch="P31", ids=ids)


def _pathways(schools, keys):
    from ..catalogs.pathways.wharton_sections import records as wharton

    duke = prior._read("catalogs/pathways/departments/data.json")["schools"]["duke.edu"]
    rows = [r for r in duke["sections"] if r["term"] == "Fall 2026"]
    _add(schools, keys, "duke.edu", prior._scope(
        "duke-cs", "department", "Duke 计算机系秋季课程表",
        "catalogs/pathways/departments/README.md", duke["sources"]["sections"]["url"],
        "院系行", len(rows), sum(bool(r["meeting"]) for r in rows),
        "本科按学校 100–499 编号规则。后缀不自动绑定组件。", dated=0, ug_dated=0,
        ug_timed=sum(bool(r["meeting"]) and r["numbering"] == "undergraduate" for r in rows)),
        batch="pathways/departments", ids=_keys("course_section", "课号与班别", rows,
                                               lambda r: (r["code"], r["section"]), _attr("meeting")))
    chicago = prior._read("catalogs/pathways/chicago/data/coverage.json")
    source = prior.BASE / "catalogs/pathways/chicago/data/sections.jsonl"
    rows = [r for r in map(json.loads, source.read_text("utf8").splitlines()) if r["term"] == "Autumn 2026"]
    fixed = [r for r in rows if r["main"]["status"] == "listed"]
    _add(schools, keys, "uchicago.edu", prior._scope(
        "chicago-cs", "department", "Chicago 计算机系主时段", "catalogs/pathways/chicago/README.md",
        chicago["sources"]["overview"]["url"], "sectionID", len(rows), len(fixed),
        "只计主时段。辅导及实验另列，不推断组合。roomSize 来自班表而非房屋清单。"
        "本科只按明确的 CMSC 候补号段。", dated=0, ug_dated=0,
        ug_timed=sum(r["waitlist_level"] == "undergraduate" for r in fixed),
        room_reference=sum(r["roomSize"] is not None and bool(r["main"]["room"]) for r in fixed),
        class_limit=sum(r["limit"] is not None for r in rows), dated_limit=0), batch="pathways/chicago",
        ids=_keys("section_id", "sectionID", rows, _attr("section"),
                  lambda r: r["main"]["status"] == "listed"))
    rows = list(wharton.sections("202630"))
    slots = list(wharton.meetings("202630"))
    dated = sum(bool(r["first"] and r["last"]) for r in slots)
    counts = Counter(r["clock_status"] for r in rows)
    note = (f"校内另一表核实上下午及日期的 {len(slots)} 条才计入时段。"
            f"按校规唯一候选 {counts['unique_policy_candidate']} 条，多候选 "
            f"{counts['multiple_policy_candidates']} 条，两表冲突 {counts['source_conflict']} 条。")
    _add(schools, keys, "upenn.edu", prior._scope(
        "wharton-ug", "division", "Penn Wharton 本科班表", "catalogs/pathways/wharton_sections/README.md",
        rows[0]["source"], "section_id", len(rows), len(slots), note, dated=dated,
        ug_timed=len(slots), ug_dated=dated), batch="pathways/wharton_sections",
        ids=_keys("section_id", "section_id", rows, _attr("section_id"),
                  lambda r: r["clock_status"] == "independent_ampm"))

def _annotate(school, keys):
    records = school["datasets"]
    anchors = [r for r in records if r["coverage_role"] == "anchor"]
    if len(anchors) != 1:
        raise ValueError("Review reference dataset for " + school["school_id"])
    anchor = anchors[0]["dataset"]
    reference = keys.get(anchor)
    seen, clocks = set(), set()
    reconciled = 0
    for record in records:
        key = keys.get(record["dataset"])
        comparable = reference is not None and key is not None and reference.namespace == key.namespace
        record.update(
            anchor_dataset=anchor, key_basis=key.basis if key else None,
            id_count=len(key.values) if key else None, ids_with_clock=len(key.clocks) if key else None,
            common_with_anchor=len(key.values & reference.values) if comparable else None,
            outside_anchor=len(key.values - reference.values) if comparable else None,
            add_to_anchor=False)
        if comparable:
            seen |= key.values
            clocks |= key.clocks
            reconciled += 1
        if key and (len(key.clocks) > record["timed"] or len(key.values) > record["records"]):
            raise ValueError(f"Reconcile source and identifier units in {record['dataset']}")
        if record["coverage_role"] == "context" and (record["timed"] or key):
            raise ValueError("Context-only entry leaked into teaching counts")
    support = [r for r in records if r["coverage_role"] not in ("example", "context")]
    school.update(observed_scopes=len(support), anchor_dataset=anchor,
                  anchor_key_basis=reference.basis if reference else None,
                  anchor_ids=len(reference.values) if reference else None,
                  anchor_ids_with_clock=len(reference.clocks) if reference else None,
                  comparable_sources=reconciled, incomparable_sources=len(support) - reconciled,
                  historical_ids=len(seen) if reference else None,
                  historical_ids_with_clock=len(clocks) if reference else None)


def build(edition=DEFAULT):
    """Rebuild by reading frozen inputs. No web traffic, API keys, student data or solver calls."""
    if edition not in EDITIONS:
        raise ValueError("Unsupported edition")
    data = prior.load()
    schools = {s["school_id"]: s for s in data["schools"]}
    keys = _previous_keys()
    for school in schools.values():
        for scope in school["datasets"]:
            dataset = scope["dataset"]
            if scope["extent"] == "example":
                role = "example"
            elif scope["extent"] == "legacy" and dataset != "legacy-wfu":
                role = "earlier"
            elif dataset in ("dept-stat", "rice-cmor", "rice-comp", "rice-econ"):
                role = "supplement"
            else:
                role = "anchor"
            scope.update(release="P17", coverage_role=role, method_note=None)
    _fall(schools, keys)
    _usc(schools, keys, edition)
    _cases(schools, keys)
    _pathways(schools, keys)
    if edition == "campus":
        _san_diego(schools, keys)
    for school in schools.values():
        _annotate(school, keys)
    all_datasets = [r["dataset"] for r in prior.select(data)]
    if len(set(all_datasets)) != len(all_datasets) or set(keys) - set(all_datasets):
        raise ValueError("Duplicate or detached dataset")
    data.update(edition=edition, schema="evidence-union/v1", parent_index="university/policies/evidence_index.json")
    return data


def _file(edition):
    if edition not in EDITIONS:
        raise ValueError("Unsupported edition")
    return BASE / ("evidence_union.json" if edition == DEFAULT else "evidence_union-campus.json")


def load(edition=DEFAULT):
    data = json.loads(_file(edition).read_text(encoding="utf8"))
    if data["edition"] != edition or data["schema"] != "evidence-union/v1":
        raise ValueError("Check inventory version")
    return data


def select(data, *, school=None, extent=None, required=(), dataset=None, role=None, release=None):
    if role is not None and role not in ROLES:
        raise ValueError("Unrecognized role")
    rows = prior.select(data, school=school, extent=extent, required=required, dataset=dataset)
    return [r for r in rows if (role is None or r["coverage_role"] == role)
            and (release is None or r["release"] == release)]


def summary(data):
    result = prior.summary(data)
    anchor = select(data, role="anchor")
    result.update(
        edition=data["edition"], coverage_roles=dict(Counter(r["coverage_role"] for r in select(data))),
        anchors_with_time=sum(bool(r["timed"]) for r in anchor),
        anchors_with_ug_time=sum(bool(r["ug_timed"]) for r in anchor),
        anchors_with_keys=sum(r["id_count"] is not None for r in anchor),
        schools_with_overlapping_keys=sum(s["comparable_sources"] > 1 for s in data["schools"]),
        verified_school_wide_registration=None)
    return result


def progress_rows(edition=DEFAULT):
    data = load(edition)
    for s in data["schools"]:
        support = [r for r in s["datasets"] if r["coverage_role"] not in ("example", "context")]
        yield dict(school_id=s["school_id"], term=data["term"], scenario_id="offering_evidence_union",
                   run_id=f"scope-{edition}-union-v1-20261220", status="reference_only",
                   evidence_type="real_partial", blocker="no_verified_enrollment_or_full_institution_denominator",
                   artifact_path="university/policies/" + _file(edition).name,
                   coverage=dict(example_intervals=s["sample_intervals"],
                                 dataset_keys=[r["dataset"] for r in support],
                                 fields_with_support=[k for k in FIELDS if any(r[k] for r in support)],
                                 anchor_dataset=s["anchor_dataset"], anchor_ids=s["anchor_ids"],
                                 key_basis=s["anchor_key_basis"], historical_ids=s["historical_ids"],
                                 comparable_sources=s["comparable_sources"]))


def _tables(data, rows):
    tables = prior._tables(data, rows)
    tables["字段说明"].extend([
        ["edition", data["edition"]],
        ["coverage_role", "anchor 主参考，supplement 补充，earlier 旧版，example 示例，context 背景。"],
        ["id_count", "来源内部按 key_basis 去重，可能是班号、课程词组或日期。"],
        ["ids_with_clock", "至少一个可用时段的键。USC 须同号一致且全部时刻完整。"],
        ["common_with_anchor", "当前来源与主参考的同名空间键交集。不可比时为空。"],
        ["outside_anchor", "当前来源可比键中不在主参考的数量，不说明新增或撤班。"],
        ["historical_ids", "同校同学期与主参考可比的全部公开键并集。含早期版本，不能当作当期供给。"],
        ["historical_ids_with_clock", "可比来源中至少一次具备可读时段的键并集。"],
        ["add_to_anchor", "所有来源均不得直接相加，包括有别名和重复登记的来源。"],
        ["筛选", "只筛选条件页。本校资料保留该校全部版本并集，示例和旧版仿真另列。"],
    ])
    return tables


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    cli.add_argument("--edition", choices=EDITIONS, default=DEFAULT)
    cli.add_argument("--school")
    cli.add_argument("--extent", choices=EXTENTS)
    cli.add_argument("--dataset")
    cli.add_argument("--has", choices=FIELDS, action="append", default=[])
    cli.add_argument("--role", choices=ROLES)
    cli.add_argument("--release")
    cli.add_argument("--csv", type=Path)
    cli.add_argument("--xlsx", type=Path)
    cli.add_argument("--snapshot", type=Path)
    args = cli.parse_args()
    if args.snapshot:
        data = build(args.edition)
        args.snapshot.parent.mkdir(exist_ok=True, parents=True)
        with args.snapshot.open("x", encoding="utf8") as out:
            json.dump(data, out, indent=2, ensure_ascii=False)
            out.write("\n")
    else:
        data = load(args.edition)
    if args.check and (prior.load() != prior.build() or data != build(args.edition)):
        raise SystemExit("Input changed. Inspect source versions before preparing a new edition.")
    rows = select(data, school=args.school, extent=args.extent, required=args.has, dataset=args.dataset,
                  role=args.role, release=args.release)
    if not rows:
        raise SystemExit("No dataset matched")
    if args.xlsx or args.csv:
        tables = _tables(data, rows)
        if args.csv:
            prior._write_csv(args.csv, tables["条件筛选"])
        if args.xlsx:
            from ..reports import export_book
            export_book(args.xlsx, tables)
    filtered = any((args.school, args.extent, args.has, args.dataset, args.role, args.release))
    print(json.dumps(rows if filtered else summary(data), indent=2,
                     ensure_ascii=not sys.stdout.encoding.lower().startswith("utf")))


if __name__ == "__main__":
    main()
