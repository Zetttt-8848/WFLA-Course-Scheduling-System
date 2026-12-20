"""Generate the coverage and evidence-gap ledger from versioned component records."""
from collections import defaultdict
from functools import lru_cache
import argparse
import json
from pathlib import Path

from .baseline.replay import population, payload, write
from .policies import load_profiles, coverage
from .policies.replay import check_snapshot
from .policies import offerings
from .policies.facilities import progress_rows as available_evidence
from .reports import export_book
from .catalogs.model import PRIMARY
from .pathways import grids,grouped_directory,more_plans

ROOT = Path(__file__).parent


@lru_cache(maxsize=1)
def public_snapshots():
    return {k:offerings.summarize(k) for k in offerings.school_ids()}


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
    directories=keyed("catalogs/coverage.json")
    curricular={r["school_id"]:r for r in [*grids(),*more_plans()]}
    cross={x["school_id"]:x for x in data("census/cds.json")}
    checks=keyed("census/reconciliation.json")
    profiles=load_profiles()
    old=payload()
    meeting_keys=defaultdict(set)
    for t in old["detail"]:
        meeting_keys[t["id"]].add((t["subject"],t["ref"]))
    for school in population():
        key=school["domain"]
        stats,review=census[key],checks[key]
        catalog=directories[key]
        profile=profiles[key]
        cal=coverage(profile)
        public=public_snapshots().get(key,{})
        row=dict(school_id=key, rank=school["rank"], name=school["en"], unitid=stats["unitid"],
                 calendar=profile["system"], term=profile["term"], population_year=stats["enrollment_year"],
                 undergraduates=stats["undergraduates"], instructional_fte=stats["instructional_fte"],
                 cip_observed=review["fields_present"], cip_review=review["fields_requiring_review"],
                 paths_sampled=len(school["majors"]), year_complete=sum(all(m["years"]) for m in school["majors"]),
                 cds_2025_undergraduates=cross.get(key,{}).get("undergraduates"),
                 official_programs=catalog["official_total"], denominator_comparable=catalog["comparable"],
                 official_program_measure=catalog["official_measure"],verified_programs=catalog["verified_programs"],
                 after_verified_aliases=len(grouped_directory(key)),
                 plan_pages_checked=curricular.get(key,{}).get("inspected"),
                 plan_pages_with_grids=curricular.get(key,{}).get("with_plan"),
                 plan_periods_explicit_year_term=curricular.get(key,{}).get("year_and_term"),
                 unit_mapped=catalog["mapped_programs"], modeled_programs=catalog["modeled_programs"],
                 tested_programs=catalog["tested_programs"],catalog_term=catalog["term"],program_gaps=catalog["gaps"],
                 bounds=cal["calendar_bounds"], template_slots=cal["template_slots"],
                 section_examples=cal["observed_rows"], batch_sections=len(meeting_keys[school["id"]]) or None,
                 public_room_records=public.get("room_records"),
                 public_all_levels_section_keys=public.get("section_keys"),
                 explicit_ug_credit_courses=public.get("explicit_ug_credit_courses"),
                 public_dated_room_match=public.get("complete_dated_room_sections"),
                 official_sections=cal["official_all_sections"],student_requests=None,
                 qualified_staff_hours=None, certified_rooms=None, official_pass=None)
        yield row


def progress_rows():
    yield from available_evidence()
    for r in data("census/detail.json"):
        yield dict(school_id=r["school_id"],term="2025-fall",scenario_id="campus_"+r["subject"],
                   run_id="detail-v1",evidence_type="real_partial",
                   coverage=dict(panels=len(r["panels"]),observations=sum(len(x["rows"]) for x in r["panels"].values()),
                                 differences=r["differences"]),
                   status="reference_only",blocker="unverified_enrollment_to_demand_linkage",
                   artifact_path="university/census/detail.json")
    for r in data("catalogs/coverage.json"):
        yield dict(school_id=r["school_id"],term=r["term"] or "undated",scenario_id="program_inventory",
                   run_id="directory-v1",evidence_type="real_partial",
                   coverage={k:r[k] for k in ("official_total","official_measure","comparable",
                             "verified_programs","mapped_programs","listed_units","modeled_programs","tested_programs")},
                   status="reference_only",blocker="directory_only_not_enrollment_or_requirements",
                   artifact_path="university/catalogs/"+r["program_file"])
    for name in ("cds","uc"):
        for obs in data("census/"+name+".json"):
            yield dict(school_id=obs["school_id"],term=str(obs.get("fall_year",2025))+"-fall",
                       scenario_id="population_statistics",run_id=name+"-crosscheck-v1",
                       evidence_type="real_partial",coverage={k:v for k,v in obs.items()
                                      if k not in ("school_id","extracted_utc","campus","fall_year")},
                       status="reference_only",blocker="not_term_enrollment_requests",
                       artifact_path="university/census/"+name+".json")
    for school,record in public_snapshots().items():
        if record["section_keys"] is None:
            continue
        yield dict(school_id=school,term=record["term"],scenario_id="public_times_and_rooms",
                   run_id="snapshot-1",evidence_type="real_partial",
                   coverage={k:v for k,v in record.items() if k not in ("school_id","term")},
                   status="reference_only",blocker="mixed_teaching_levels_and_unverified_eligibility",
                   artifact_path="university/policies/public/"+school+"/index.json")
    for school,record in keyed("census/discovery.json").items():
        yield dict(school_id=school,term="multiple-periods",scenario_id="source_review",
                   run_id="campus-entry-points-1",evidence_type="real_partial",
                   coverage={k:record[k]["evidence"] for k in ("enrollment","staff")},
                   status="reference_only",blocker="reference_does_not_establish_complete_data",
                   artifact_path="university/census/discovery.json")
    for r in check_snapshot()[0]:
        yield dict(school_id=r["school_id"],term="2026-fall",scenario_id="calendar_replay",
                   run_id="meeting-rows-1",evidence_type="real_partial",
                   coverage={k:v for k,v in r.items() if k!="school_id"},
                   status="reference_only",blocker="no_university_wide_sections_or_rosters",
                   artifact_path="university/policies/replay.py")
    for r in inventory():
        yield dict(school_id=r["school_id"],term="2024-fall",scenario_id="population_statistics",
                   run_id="ipeds-2024-provisional",evidence_type="real_partial",
                   coverage={key:r[key] for key in ("unitid","undergraduates","instructional_fte","cip_observed","cip_review")},
                   status="reference_only",blocker="headcount_not_demand_or_available_teaching_hours",
                   artifact_path="university/census/institutions.json")
    for folder in ("mit_enrollment", "gatech"):
        for obs in data("census/"+folder+".json"):
            if "primary" in obs:
                metrics=dict(undergraduates=obs["primary"]["total"],
                             second_major_registrations=obs["secondary"]["total"],
                             reported_years=obs["primary"]["by_year"])
            else:
                metrics=dict(undergraduates=obs["enrollment"]["undergraduates"],
                             reported_standing=obs["enrollment"]["by_standing"],
                             faculty=obs["faculty"]["total"],tenure_track=obs["tenure"]["totals"]["total"])
            yield dict(school_id=obs["school_id"],term=obs["term"].split()[1]+"-fall",
                       scenario_id="population_statistics",run_id="campus-tables-1",
                       evidence_type="real_partial",coverage=metrics,status="reference_only",
                       blocker="no_individual_joint_demand_or_assignable_teacher_hours",
                       artifact_path="university/census/"+folder+".json")


def supplemental():
    mit=[["学期","登记类型","学院","专业代码","专业","表中行","另列学院行","一年级","二年级",
          "三年级","四年级","五年级","总计","来源"]]
    for obs in data("census/mit_enrollment.json"):
        for category in ("primary","secondary"):
            area=obs[category]
            def item(subject,unit=None,title=None):
                mit.append([obs["term"],category,unit or subject.get("school"),subject.get("code"),
                            title or subject.get("title"),subject.get("source_row"),
                            ", ".join(str(r["source_row"]) for r in subject.get("duplicate_rows",[])),
                            *(subject.get("by_year",{}).get(str(y)) for y in range(1,6)),
                            subject["total"],obs["sources"][category]["url"]])
            item(area, "MIT", "全表合计")
            if category=="primary":
                item(dict(total=area["undesignated_sophomores"],by_year={"2":area["undesignated_sophomores"]}),
                     "MIT","二年级未定专业（已计入合计）")
            for prog in area["programs"]:
                item(prog)
    gt=[["学期","校方口径","单位或分组","子项","人数","PDF 页","来源"]]
    for obs in data("census/gatech.json"):
        def item(cat,unit,field,count):
            gt.append([obs["term"],cat,unit,field,count,obs["pdf_pages"][cat],obs["url"]])
        for key in ("by_standing","by_college"):
            item(key,"Georgia Tech","全体本科",obs["enrollment"]["undergraduates"])
            for name,count in obs["enrollment"][key].items():
                item(key,name,"本科",count)
        item("faculty","Georgia Tech","Faculty",obs["faculty"]["total"])
        for name,college in obs["faculty"]["units"].items():
            item("faculty",name,"Faculty",college["total"])
            for part,count in (college["departments"] or {}).items():
                item("faculty",name,part,count)
        for name,unit in {"Georgia Tech":obs["tenure"]["totals"],**obs["tenure"]["units"]}.items():
            for job,count in unit.items():
                item("tenure",name,job,count)
    entry_points=[dict(school_id=obs["school_id"],object=key,checked_utc=obs["checked_utc"],**obs[key])
                  for obs in data("census/discovery.json") for key in ("enrollment","staff")]
    panels=[]
    for r in data("census/detail.json"):
        for name,tab in r["panels"].items():
            for unit,values in [*tab["rows"].items(),(None,tab["total"])]:
                for label,value in zip(tab["columns"],values,strict=True):
                    panels.append(dict(school_id=r["school_id"],subject=r["subject"],term=r["term"],
                                       basis=r["basis"],panel=name,unit=unit,field=label,value=value,
                                       aggregate=unit is None,pdf_page=tab["pdf_page"],source=r["url"],
                                       checked_utc=r["checked_utc"]))
    return {"MIT 专业与年级":mit, "Georgia Tech 年级与师资":gt,
            "校方院系或年级明细":as_table(panels),
            "校方表内及跨表差异":as_table([{k:r[k] for k in ("school_id","term","subject","differences","url")}
                                     for r in data("census/detail.json")]),
            "各校统计来源核查":as_table(entry_points)}


def as_table(rows):
    cols=list(dict.fromkeys(k for row in rows for k in row))
    return [cols,*([json.dumps(r[k],ensure_ascii=False) if isinstance(r.get(k),(list,dict))
                    else r.get(k) for k in cols] for r in rows)]


def directory_report(folder):
    programs=[]
    def lines(name):
        return [json.loads(s) for s in (ROOT/"catalogs"/name).read_text("utf8").splitlines()]
    units=lines("units.jsonl")
    names={u["unit_id"]:u["name"] for u in units}
    for r in data("catalogs/coverage.json"):
        for p in lines(r["program_file"]):
            programs.append(dict(school_id=p["school_id"],name=p["name"],kind=p["kind"],
                           scope=r["term"],primary=p["kind"] in PRIMARY,
                           units=" | ".join(names[key] for key in p["unit_ids"]),**{
                           k:v for k,v in p.items() if k not in ("school_id","name","kind","identity")}))
    export_book(Path(folder)/"programs.xlsx",{"逐校目录口径":as_table(data("catalogs/coverage.json")),
                "主修及学位路径":as_table([p for p in programs if p["primary"]]),
                "其他目录条目":as_table([p for p in programs if not p["primary"]]),
                "单位与学科":as_table(units),"来源定位":as_table(data("catalogs/sources.json"))})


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
        if r["official_programs"] is not None and not r["denominator_comparable"]:
            gaps.append(dict(school_id=r["school_id"],field="program_definition",needed="公布总数与明细统计口径对齐",status="不可直接比较"))
        if r["program_gaps"]:
            gaps.append(dict(school_id=r["school_id"],field="program_detail",needed=r["program_gaps"],status="仍有限制"))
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
        "旧样本校历核对":as_table(check_snapshot()[0]),
        "公开时段与教室":as_table(list(public_snapshots().values())),
        "证据缺口":as_table(gaps),
        "IPEDS 报告单位":as_table(data("census/institutions.json")),
        "大类人数":as_table(data("census/field_counts.json")),
        "教学人员职级":as_table(data("census/rank_counts.json")),
        "Common Data Set":as_table(data("census/cds.json")),
        "CDS 取值位置":as_table(data("census/cds_sources.json")),
        "UC 校区在读":as_table(data("census/uc.json")),
        "UC 跨表核对":as_table(data("census/uc_differences.json")),
        "UC 校方来源":as_table([dict(key=key,**v) for key,v in data("census/uc_sources.json").items()]),
        **supplemental(),
        "复核":as_table(data("census/reconciliation.json")),
        "原始统计来源":refs,"IPEDS 字段":fields,
        "口径说明":[["用途","口径"],
            ["基线","2027 National Universities 按名次及并列规则选择。政策覆盖为 2026 秋。"],
            ["公开课表","原始数据可能混合本科及研究生班次。只把有明确本科证据的记录用于本科分析，教学楼匹配不代表有名额。"],
            ["IPEDS","2024 秋在读人数，2024 年 11 月 1 日人事统计。不同学期和报告单位不能直接替代校区数据。"],
            ["空白","未核实或不适用。专题样本和学校目录总数分别记录。"],
            ["目录分母","8 校有明示数值，只有 Harvard 和 Caltech 可与本次目录口径直接比较。条目详见 programs.xlsx。"],
            ["跨表","CDS 2025–26 和 UC 秋季统计各自保留。校区数值不一致时记录差异，不作合并校准。"],
            ["大类","同一人可能归入多个大类。Duke 52.0000 转入原表数高于全校转入，保留原值，暂不用于校准。"],
            ["教师","职级只统计指定身份的全职教学人员。未推断特定专业教师或实际可授课时数。"],
            ["MIT","一年级仅提供总数。联合专业只列一次。第二专业属于登记数，不增加独立人数。"],
            ["Georgia Tech","年级按累计学分。2024 秋校方本科比 IPEDS 多 1，研究生少 1。总人数相同，原因待查。"],
            ["Georgia Tech 师资","Faculty 单位总数含下属部门。tenure 仅列 Tenured 和 Tenure-Track。不能重复求和。"],
            ["正式验收","公开人员规模与示例课表不构成全校封存需求，不能算 K/N。"]]})
    return len(rows),len(gaps)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",default="output/research")
    out=cli.parse_args().out
    print("schools, gaps",report(out))
    directory_report(out)
