"""Generate the coverage and evidence-gap ledger from versioned component records."""
from collections import defaultdict
import argparse
import json
from pathlib import Path

from .baseline.replay import population, payload, write
from .policies import load_profiles, coverage
from .reports import export_book

ROOT = Path(__file__).parent


def data(path):
    return json.loads((ROOT / path).read_text("utf8"))


def keyed(path):
    rows=data(path)
    mapping={r["school_id"]:r for r in rows}
    if len(mapping)!=len(rows) or set(mapping)!={s["domain"] for s in population()}:
        raise ValueError("Crosswalk mismatch in "+path)
    return mapping


def inventory():
    census=keyed("census/institutions.json")
    checks=keyed("census/reconciliation.json")
    profiles=load_profiles()
    old=payload()
    meeting_keys=defaultdict(set)
    for t in old["detail"]:
        meeting_keys[t["id"]].add((t["subject"],t["ref"]))
    for school in population():
        key=school["domain"]
        stats,review=census[key],checks[key]
        profile=profiles[key]
        cal=coverage(profile)
        row=dict(school_id=key, rank=school["rank"], name=school["en"], unitid=stats["unitid"],
                 calendar=profile["system"], term=profile["term"], population_year=stats["enrollment_year"],
                 undergraduates=stats["undergraduates"], instructional_fte=stats["instructional_fte"],
                 cip_observed=review["fields_present"], cip_review=review["fields_requiring_review"],
                 paths_sampled=len(school["majors"]), year_complete=sum(all(m["years"]) for m in school["majors"]),
                 official_programs=None, verified_programs=None, modeled_programs=None, tested_programs=None,
                 bounds=cal["calendar_bounds"], template_slots=cal["template_slots"],
                 section_examples=cal["observed_rows"], batch_sections=len(meeting_keys[school["id"]]) or None,
                 official_sections=cal["official_all_sections"],student_requests=None,
                 qualified_staff_hours=None, certified_rooms=None, official_pass=None)
        yield row


def progress_rows():
    for r in inventory():
        yield dict(school_id=r["school_id"],term="2024-fall",scenario_id="population_statistics",
                   run_id="ipeds-2024-provisional",evidence_type="real_partial",
                   coverage={key:r[key] for key in ("unitid","undergraduates","instructional_fte","cip_observed","cip_review")},
                   status="reference_only",blocker="headcount_not_demand_or_available_teaching_hours",
                   artifact_path="university/census/institutions.json")


def as_table(rows):
    cols=list(rows[0])
    return [cols,*([json.dumps(r[k],ensure_ascii=False) if isinstance(r[k],(list,dict))
                    else r[k] for k in cols] for r in rows)]


def report(folder):
    folder=Path(folder)
    folder.mkdir(exist_ok=True,parents=True)
    rows=list(inventory())
    write(folder / "coverage.json",rows)
    missing={"official_programs":"全校可比的本科专业目录分母",
             "verified_programs":"按官方目录核对的本科专业数",
             "modeled_programs":"完整建模的培养计划数","tested_programs":"实际全校参测专业数",
             "official_sections":"完整学期班次及联选关系","student_requests":"全体本科志愿与资格",
             "qualified_staff_hours":"教师资质与合同可用工时","certified_rooms":"可用场地设备及容量"}
    gaps=[]
    for r in rows:
        for k,why in missing.items():
            if r[k] is None:
                gaps.append(dict(school_id=r["school_id"],field=k,needed=why,status="未核实"))
        if r["bounds"]<2:
            gaps.append(dict(school_id=r["school_id"],field="calendar_end",needed="明确的最后授课日",status="未核实"))
        if r["cip_review"]:
            gaps.append(dict(school_id=r["school_id"],field="cip_review",needed="大类口径冲突，排除出校准",status="待复核"))
    write(folder / "gaps.json",gaps)
    sources=data("census/sources.json")
    refs=[["表名","来源","原始文件","日期","版本","统计单位"]]
    for k,v in sources["files"].items():
        refs.append([k,v["url"],v["member"],sources["extracted_utc"],sources["release"],sources["term"]])
    dictionary=data("census/dictionary.json")
    fields=[["对象","字段","口径或来源定位"]]
    for key,node in dictionary.items():
        for k,v in (node.items() if isinstance(node,dict) else [("说明",node)]):
            fields.append([key,k,json.dumps(v,ensure_ascii=False) if not isinstance(v,str) else v])
    export_book(folder / "coverage.xlsx",{
        "学校覆盖矩阵":as_table(rows),
        "证据缺口":as_table(gaps),
        "IPEDS 报告单位":as_table(data("census/institutions.json")),
        "大类人数":as_table(data("census/field_counts.json")),
        "教学人员职级":as_table(data("census/rank_counts.json")),
        "复核":as_table(data("census/reconciliation.json")),
        "原始统计来源":refs,"IPEDS 字段":fields,
        "口径说明":[["用途","口径"],
            ["基线","2027 National Universities 按名次及并列规则选择。政策覆盖为 2026 秋。"],
            ["IPEDS","2024 秋在读人数，2024 年 11 月 1 日人事统计。不同学期和报告单位不能直接替代校区数据。"],
            ["空白","未核实或不适用。专题样本和学校目录总数分别记录。"],
            ["大类","同一人可能归入多个大类。Duke 52.0000 转入原表数高于全校转入，保留原值，暂不用于校准。"],
            ["教师","职级只统计指定身份的全职教学人员。未推断特定专业教师或实际可授课时数。"],
            ["正式验收","公开人员规模与示例课表不构成全校封存需求，不能算 K/N。"]]})
    return len(rows),len(gaps)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",default="output/research")
    print("schools, gaps",report(cli.parse_args().out))
