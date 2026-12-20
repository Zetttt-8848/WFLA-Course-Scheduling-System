"""Cross-link directory rows and dated study plans without turning suggestions into rules."""
from __future__ import annotations
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
import json
from .catalogs.model import PRIMARY
from .reports import export_book

ROOT=Path(__file__).resolve().parent/"catalogs"
LEAF=Path("requirements/leaf")


def catalog_slice(source):
    return json.loads((ROOT/LEAF/source/"coverage.json").read_text("utf-8"))


def more_plans():
    programs={r["school_id"]:r for r in catalog_slice("programs")}
    for r in catalog_slice("grids"):
        key=r["school_id"]
        linked=0
        for f in r["files"]:
            for page in records(LEAF/"grids"/f["file"]):
                linked+=any(c[4] for table in page["plans"] for period in table["periods"] for c in period["cells"])
        yield dict(**r,inspected=r["pages_checked"],with_plan=r["pages_with_grid"],
                   directory_entries=programs[key]["directory_entries"],with_linked_code=linked,
                   tables=r["grids"],linked_codes=r["linked_occurrences"],period_blocks=r["periods"],
                   year_only=sum(r["native_year_labels"].values())-r["year_and_term"])


def additional_pages(school=None):
    for scope in catalog_slice("grids"):
        key=scope["school_id"]
        if school and school!=key:
            continue
        for f in scope["files"]:
            for page in records(LEAF/"grids"/f["file"]):
                yield dict(page,school_id=key,program_id=" | ".join(page["program_ids"]))


def records(path):
    with (ROOT/path).open(encoding="utf8") as f:
        for line in f:
            yield json.loads(line)


def grouped_directory(school):
    """Collapse only reviewed duplicate chart links, keeping both department identifiers."""
    details=json.loads((ROOT/"coverage.json").read_text("utf8"))
    row=next(r for r in details if r["school_id"]==school)
    groups={}
    for r in records(row["program_file"]):
        if r["kind"] not in PRIMARY:
            continue
        key=r["program_id"]
        # At MIT one chart URL per degree. Elsewhere the same page may describe several degrees.
        if school=="mit.edu" and r.get("url","").startswith("https://catalog.mit.edu/degree-charts/"):
            key=(r["url"],r["code"])
        if key not in groups:
            groups[key]=dict(school_id=school,program_id=r["program_id"],name=r["name"],
                             degree=r["degree"],code=r["code"],url=r["url"],program_ids=[],unit_ids=[])
        target=groups[key]
        target["program_ids"].append(r["program_id"])
        target["unit_ids"]=sorted(set(target["unit_ids"])|set(r["unit_ids"]))
    return list(groups.values())


def grids():
    return json.loads((ROOT/"plans"/"coverage.json").read_text("utf8"))


def iter_pages(school=None):
    for scope in grids():
        if school and school!=scope["school_id"]:
            continue
        for f in scope["files"]:
            for rec in records(Path("plans")/f["file"]):
                if rec["school_id"]!=scope["school_id"]:
                    raise ValueError("School mismatch in official plan")
                yield rec


def periods(school=None,*,supplement=False):
    from itertools import chain
    for rec in chain(iter_pages(school),additional_pages(school) if supplement else ()):
        for plan in rec["plans"]:
            for index,per in enumerate(plan["periods"],1):
                yield dict(school_id=rec["school_id"],program_id=rec["program_id"],url=rec["url"],
                           accessed=rec["accessed"],section=plan["section"],table=plan["table"],
                           period=index,unit=plan["unit"],plan_check=plan["check"],**per)


def supplemental_progress():
    for source in ("programs","grids","courses"):
        for s in catalog_slice(source):
            yield dict(school_id=s["school_id"],term=s["edition"],scenario_id="curriculum_"+source,
                       run_id=s["schema"],evidence_type="real_partial",
                       coverage={k:v for k,v in s.items() if type(v) is int},
                       status="reference_only",blocker="no_full_degree_or_student_eligibility_audit",
                       artifact_path=f"university/catalogs/requirements/leaf/{source}/coverage.json")


def progress_rows():
    for s in grids():
        yield dict(school_id=s["school_id"],term=s["edition"],scenario_id="curriculum_grid",
                   run_id=s["schema"],evidence_type="real_partial",
                   coverage={k:s[k] for k in ("directory_entries","inspected","with_plan","with_linked_code",
                                           "tables","period_blocks","year_and_term","year_only","term_only",
                                           "linked_codes","subtotal_checks","total_checks")},
                   status="reference_only",blocker="published_sequence_not_transcript_or_binding_rule",
                   artifact_path="university/catalogs/plans/coverage.json")


def export(dest):
    summary=[["学校","范围","目录条目","已查页","有规划表","有课号","表数","课号出现次数",
              "年级及学期共现","仅年级","仅学期","小计差异","可核总计一致"]]
    for s in [*grids(),*more_plans()]:
        summary.append([s[k] for k in ("school_id","scope","directory_entries","inspected","with_plan",
                       "with_linked_code","tables","linked_codes","year_and_term","year_only","term_only")]+[
                       s["subtotal_checks"].get("difference",0),s["total_checks"].get("equal",0)])
    detail=[["学校","目录路径 ID","原年级","原学期","表序","栏序","单位","印刷小计","核对","已列课号",
             "无代码格","表单定位","来源","提取日"]]
    for t in periods(supplement=True):
        detail.append([t["school_id"],t["program_id"],t["year"],t["term"],t["table"],t["period"],t["unit"],
                       t["subtotal"],t["check"]," · ".join(" / ".join(c[4]) for c in t["cells"] if c[4]),
                       sum(not c[4] for c in t["cells"]),t["section"],t["url"],t["accessed"]])
    repeats=[["学校","代码","原表名称","合并目录 ID","所有单位标识","共用链接","处理"]]
    for item in grouped_directory("mit.edu"):
        if len(item["program_ids"])>1:
            repeats.append(["mit.edu",item["code"],item["name"]," | ".join(item["program_ids"]),
                            " | ".join(item["unit_ids"]),item["url"],"同一学位图，保留两个学院"])
    tabs={"规划表覆盖":summary,"学期和年级观察":detail}
    for name,title in (("programs","专业要求表"),("courses","先修条件核查")):
        panel=catalog_slice(name)
        keys=["school_id","scope","edition"]+[k for k,v in panel[0].items() if type(v) is int]
        tabs[title]=[keys,*[[r[k] for k in keys] for r in panel]]
    export_book(Path(dest),{**tabs,
                "小计差异":[detail[0],*(row for row in detail[1:] if row[8]=="difference")],
                "重复学位图":repeats,
                "解释":[["字段","口径"],["范围","原始 2026–27 规划表。未找到对应表不代表学校没有培养要求。"],
                        ["年级","仅原样记录表中明示年级。只见学期序号时留空。"],
                        ["已列课号","斜线分隔同一单元格的课号。须回到原表区分并列、替代及说明。"],
                        ["空白","未明确。无代码格可能包括通识、方向、自由选修、写作或其他学分。"],
                        ["总计","逐次出现计数，不能当作学生、实际开班或不同课程的数量。"]]})


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",default="output/research/pathways.xlsx")
    export(parser.parse_args().out)
