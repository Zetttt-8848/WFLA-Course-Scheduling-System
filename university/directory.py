"""Program-level links used by the browser, spreadsheet and JSON Lines export."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from functools import lru_cache
from pathlib import Path

from .baseline.replay import population
from .catalogs.model import BASE, read_json,read_rows,packed
from .catalogs.pathways.reach12 import coverage as previous
from .catalogs.pathways.reach13 import coverage as v13, editions
from .catalogs.pathways.reach14 import coverage as v14, decisions
from .catalogs.pathways.reach15 import coverage as reach, decisions as followup
from .census import entry
from .census.faculty_detail.extension.i3_latest import latest
from .reports import export_book
from .showcase.architecture import profiles as architecture_profiles

METRICS=tuple(reach.METRICS)
LABELS=("关联资料","具名课单","培养样表","年级课号","同表四年课号")
SCHOOL=("排名","学校 ID","学校")
SCOPE=("目录口径","发布总数","可与本期逐项同口径核对","核对记录数","扩展组织关联")
MISSING=("确认整专业建模","整专业参测","完整需求 N","本科可用教师工时","房间实际可用数","真实全校通过")
TOP=Path(__file__).parent
RELEASES={"current":reach,"previous":previous,"reach15":reach,"reach14":v14,"reach13":v13,"reach12":previous,
          reach.VERSION:reach,v14.VERSION:v14,v13.VERSION:v13,previous.VERSION:previous}
EDITION_SCOPE={"current":"有 2026–27 依据","historical_only":"仅旧版","future_only":"未来项目",
               "excluded":"归属待核","undated_only":"未标学年","cohort_only":"指定旧届起",
               "historical_undated":"历史及未标年","cohort_undated":"旧届起及未标年"}
EDITION_KIND={"ba_concentration":"专业方向","bfa_specialty":"表演方向","historical_major":"旧版专业",
              "optional_bs_track":"可选方向","exact_admissions_anchor":"招生页对应",
              "official_program_rename":"校方更名","blair_handbook":"Blair 培养样表",
              "peabody_catalog":"Peabody 课程菜单","future_degree":"未来项目",
              "program_review":"专业资料","archived_bulletin":"存档本科公告","official_revision":"专业修订文件",
              "academic_page":"学院培养说明","public_curriculum_json":"院系课程页","degree_history":"旧学位手册"}
REVIEW_STATUS={"linked":"有直接依据","index_only":"仅索引","excluded":"本科范围外","unresolved":"归属待核"}
EXCLUSIONS={"indexed_historical_text_no_live_pdf":"旧版索引有记录，原件未能核对",
            "no_current_name_match_bha_concentration_insufficient":"其他学位有同名方向，尚未确认对应关系",
            "different_additional_major_in_catalog":"目录为附加专业，尚未确认对应关系",
            "broad_intercollege_anchor_no_exact_curriculum_match":"跨院页面未定位到具体培养方案"}


def _edition(program, info, unresolved, *, current=False):
    """Attach dated evidence to the exact URLs that support each claim."""
    if info:
        refs=info["references"]
        if info["name"]!=program["name"] or sorted(x["url"] for x in refs)!=sorted(program["urls"]):
            raise ValueError("Program edition does not match the indexed sources")
        for m, positions in zip(METRICS, program["links"], strict=True):
            if {program["urls"][i] for i in positions or ()}!={x["url"] for x in refs if m in x["metrics"]}:
                raise ValueError("Program metric does not match the dated sources")
        note=dict(scope=info["scope"],references=[{**ref,"label":EDITION_KIND[ref["basis"]]} for ref in refs])
        if current:
            note["batch"]="reach15" if "review" in info else "reach14" if "observations" in info else "reach13"
            if "review" in info:
                note["review"]=info["review"]
            if note["batch"]!="reach13":
                note.update(finding=info["finding"],overlap=info["overlap"],status=info["status"])
                if not refs:
                    note.update(scope="excluded",reason=info["finding"])
        return note
    if unresolved:
        if program["urls"]:
            raise ValueError("Excluded identifier has acquired a source")
        return dict(scope="excluded",references=[],reason=EXCLUSIONS[unresolved])
    return None


def reviewed_summary(programs, *, latest_review=False):
    notes=[p["edition"] for p in programs if "edition" in p]
    if not notes:
        return None
    counts=Counter(r["scope"] for r in notes)
    result=dict(**{k:counts[k] for k in EDITION_SCOPE},
                added=sum(r["batch"] in ("reach14","reach15") and bool(r["references"]) for r in notes),
                reviewed=sum(r["batch"] in ("reach14","reach15") for r in notes),
                prior_added=sum(r["batch"]=="reach13" for r in notes),
                current_with_older_source=sum({"current","historical"}<={ref["period"] for ref in n["references"]}
                                              for n in notes))
    if latest_review:
        result.update(followup=sum(r["batch"]=="reach15" for r in notes),
                      newly_linked=sum(r["batch"]=="reach15" and bool(r["references"]) for r in notes),
                      semester_checks=sum("semester_check" in p for p in programs))
    return result


def source_term(ref):
    if ref["period"]=="future":
        return "拟 2027 春" if ref["edition"]=="2027-spring" else "最早 2027 秋"
    if ref["period"]=="cohort":
        return ref["edition"].replace("-fall-onward"," 秋起")
    return ref["edition"] or "未标学年"


@lru_cache(maxsize=5)
def by_school(version="current"):
    """The original 'previous' alias stays pinned to the release-12 certificate."""
    if version not in RELEASES:
        raise ValueError("Unknown directory release")
    release=RELEASES[version]
    index=read_json(release.SNAPSHOT)
    indexed=editions.index() if release is not previous else {}
    unresolved=editions.exclusions() if release is v13 else {}
    recent=decisions.index() if release in (v14,reach) else {}
    rechecked=followup.index() if release is reach else {}
    plans=architecture_profiles(index) if release is reach else {}
    if release is reach and rechecked.keys()!={pid for pid,item in recent.items() if not item["references"]}:
        raise ValueError("Recheck must use exactly the unlinked entries")
    if indexed.keys() & recent.keys():
        raise ValueError("Overlapping edition releases")
    if index["schema"]!=release.VERSION or tuple(release.METRICS)!=METRICS:
        raise ValueError("Incompatible directory release")
    coverage={s["school_id"]:s for s in index["schools"]}
    directory={r["school_id"]:r for r in read_json(BASE/"coverage.json")}
    units={r["unit_id"]:r for r in read_rows(BASE/"units.jsonl")}
    sources={r["source_id"]:r for r in read_json(BASE/"sources.json")}
    bands={row["school_id"]:row for row in latest()}
    ipeds={r["school_id"]:r for r in read_json(TOP/"census"/"institutions.json")}
    scope={s["domain"]:s for s in population()}
    enrollment=entry.panels()
    out={}
    for item in release.prior.reach.schools():
        k=item.school
        row,support=release.school_rows(item)
        if row!=coverage[k] or len(item.programs)!=directory[k]["verified_programs"]:
            raise ValueError(f"{k} changed, recheck the versioned coverage file")
        programs=[]
        totals=Counter()
        for pid,p in item.programs.items():
            src=sources[p["source_id"]]
            if src["school_id"]!=k or any(units[u]["school_id"]!=k for u in p["unit_ids"]):
                raise ValueError("University crossed in source map")
            urls=[]
            labels=[]
            for metric in METRICS:
                hits=sorted(support[metric].get(pid,()))
                if row["counts"][metric] is None:
                    if hits:
                        raise ValueError("Unknown presence with observed support")
                    labels.append(None)
                    continue
                refs=[]
                for url in hits:
                    if not url.startswith(("https://","http://")):
                        raise ValueError("Missing public reference")
                    if url not in urls:
                        urls.append(url)
                    refs.append(urls.index(url))
                labels.append(refs)
                totals[metric]+=bool(refs)
            programs.append(dict(id=pid,code=p.get("code"),name=p["name"],degree=p.get("degree"),
                        campus=p.get("campus"),kind=p["kind"],units=[units[u]["name"] for u in p["unit_ids"]],
                        expanded=pid in item.expanded_units,source=p["source_id"],term=src["term"],
                        accessed=src["accessed"],page=p["url"],locator=p["locator"],urls=urls,links=labels))
            note=_edition(programs[-1],rechecked.get(pid) or recent.get(pid) or indexed.get(pid),
                          unresolved.get(p["name"]) if k==editions.pittsburgh.SCHOOL else None,
                          current=release in (v14,reach))
            if note:
                programs[-1]["edition"]=note
            if pid in plans:
                programs[-1]["semester_check"]=plans[pid]
        if any(row["counts"][key] not in (None,totals[key]) for key in METRICS):
            raise ValueError("Program flags could not reconstruct coverage")
        if sum(p["expanded"] for p in programs)!=row["expanded_unit"]:
            raise ValueError("Organisation trace differs from archive")
        band={col:v for col,v in bands[k].items() if col!="source_file"}
        out[k]=dict(school_id=k,rank=scope[k]["rank"],name=scope[k]["en"],counts=row["counts"],
                    programs=sorted(programs,key=lambda x:(x["name"].casefold(),x["id"])),
                    coverage=row,catalog=directory[k],band=band,staff=ipeds[k],entry=enrollment[k])
        if release is v13:
            additions={pid:indexed[pid] for pid in item.programs if pid in indexed}
            out[k]["directory_version"]=release.VERSION
            if additions:
                out[k]["new_editions"]=dict(**editions.summary(additions),added=len(additions),
                    excluded=sum(p.get("edition",{}).get("scope")=="excluded" for p in programs))
        elif release in (v14,reach):
            out[k]["directory_version"]=release.VERSION
            summary=reviewed_summary(programs,latest_review=release is reach)
            if summary:
                out[k]["new_editions"]=summary
    if not set(out)==set(scope)==set(coverage)==set(directory)==set(bands)==set(ipeds)==set(enrollment):
        raise ValueError("Incomplete population")
    if release is v13 and (editions.summary(indexed)!=index["added_program_editions"] or
            sum(v.get("new_editions",{}).get("added",0) for v in out.values())!=len(indexed)):
        raise ValueError("Incomplete new-edition coverage")
    if release in (v14,reach):
        summary=decisions.summary(recent)
        total=Counter()
        for v in out.values():
            total.update(v.get("new_editions",{}))
        prior_snapshot=read_json(v14.SNAPSHOT) if release is reach else index
        if (summary!=prior_snapshot["added_program_editions"] or
            total["added"]!=summary["added"]["evidence"]+total["newly_linked"]
            or total["reviewed"]!=summary["reviewed"] or total["prior_added"]!=len(indexed)):
            raise ValueError("Incomplete two-release review")
        if release is reach:
            latest_counts=followup.summary(rechecked)
            if (latest_counts!=index["added_program_editions"] or total["followup"]!=latest_counts["reviewed"]
                or total["newly_linked"]!=latest_counts["added"]["evidence"] or total["semester_checks"]!=len(plans)):
                raise ValueError("Incomplete USC or program follow-up review")
    return out


def flags(record):
    return [bool(item) if item is not None else None for item in record["links"]]


def sheets(schools):
    versions={d.get("directory_version",previous.VERSION) for d in schools.values()}
    if len(versions)!=1 or not versions<={previous.VERSION,v13.VERSION,v14.VERSION,reach.VERSION}:
        raise ValueError("Mixed or unknown directory versions")
    version,=versions
    opening=[["本科专业和供给证据","口径与用法"],
             ["累计版本",version],
             ["范围","按 2027 版 National Universities 名次 ≤ 40 含并列的暂定名单。名次全表仍为二手交叉核对。"],
             ["核对顺序","选校后用专业 ID 对照目录和证据表。证据按 ID 去重，一本手册可支持不同路线。"],
             ["关联","广义关联包括项目网页、转入规则和表单索引。具名课单与培养样表独立计，不能相加。"],
             ["四年","同一份样表四个年级各有明确课号。没有按编号推断学生所在年级，也没有跨样表拼合。"],
             ["真假和空白","TRUE 为已关联，FALSE 为本次核对未找到，空白为未核验。空白不代表数量为零。"],
             ["专业口径","方向、联合学位、衔接路线等均按校方目录本地标识。参测标签与全专业建模分开。"],
             ["组织归属","逐项目单位列为目录名。扩展组织关联另外纳入后续学院或学科线索，不能直接推断授课关系。"],
             ["学生教师","IPEDS 总数按报告单位和表列年份。不可据此假定每一名学生有需求或每位教师均可排入。"],
             ["入学身份","CDS B1 按两种时制和四类身份分列。两种时制都有明数才合计该项。不能由身份推断学籍年级或选课需求。"],
             ["同年核对","UC 同年校区人数与 CDS 全体或攻读学位人数分别比较。同期 IPEDS 差只展示另行核过的同年对照。"],
             ["数据方式","published_archive 和 direct 为原表摘录，official_pdf_text_transcription 为人工转录，totals_only_earlier_review 只有此前核对的总量。"],
             ["班量","每校取最新可核七档主班分布。附属班不同年不挪用，学期题头与题干不一致另列。"],
             ["来源","目录网页见目录和原始索引页。培养证据各批日期及范围保留在对应文件中。班量链接指向 I3。"],
             ["缺口","学期模拟只表示假设资源下的一次实验。应按获准的真实全体需求、可用资源和独立留出学期验收。"]]
    totals=[[*SCHOOL,*SCOPE,*LABELS,"未关联",*MISSING,"适用范围","目录差异"]]
    public=[[*SCHOOL,"IPEDS 单位","在册年","在册总人数","本科人数","教职工统计年","教学人员","全职","兼职",
             "教学 FTE","教学助理","班量秋季年份","主班总数","同年附属班总数","题头年份冲突","主班来源"]]
    rows=[["学校 ID","专业 ID","目录名称","学位","课程或项目代码","校区","类型","目录单位","扩展组织关联",
           *LABELS,"目录来源 ID","原表版次","取数日期","目录定位","目录网址"]]
    evidence=[["学校 ID","专业 ID","名称","指标","证据网址"]]
    origins=[["学校 ID","目录来源 ID","目录表名","版次","取数日期","范围或字段","转换","原始索引页"]]
    layers=[["学校 ID","原目录年份","材料类别","批次","另期资料年份","仓库位置"]]
    dated=[["学校 ID","专业 ID","招生项目","本批项目范围","材料学年或日期","材料角色",*LABELS,"校方网址","保留原因"]]
    if version==v13.VERSION:
        opening.extend([["新增年版","仅含本版新增项目的逐项来源及本批未能确认的项目。按专业 ID 去重。一项可含新旧两份材料。"],
                        ["年份限制","当版按 2026–27 核对。历史、未来与未核年份分别保留。关联资料数不能解释为现行学位数。"]])
    if version in (v14.VERSION,reach.VERSION):
        opening.extend([["逐项年版","第十三版新增 27 条。第十四版追查另 115 条，有 105 条关联，10 条尚无可用依据。按专业 ID 去重。"],
                        ["适用年份","当版限 2026–27 或 2026 秋明示来源。旧届起、未标年和未来提案各自保留。"],
                        ["复核依据","含第十四版的初查与复核记录。索引、背景、失效与已排除资料不增加任何指标。"]])
        dated[0].extend(["核对版本","核对说明"])
        findings=[["学校 ID","专业 ID","招生项目","核对阶段","用途","读取方式","学年或日期","定位",
                   "观察与限制","计入指标","来源网址"]]
    if version==reach.VERSION:
        opening.extend([["第十五版","复查第十四版的十项缺口，补到一项 USC 学位。原 115 项中累计 106 项有关联，九项待核。"],
                        ["学期序号","学分表按原文第几学期记录，未代入秋春季。与含季节的培养样表统计分列。"],
                        ["秋季课号","用同一批秋季时刻核对样例里的全部院系课程链接。未匹配不等于未开课。房间、权限和可用名额未知。"]])
        term_rows=[["学校 ID","专业 ID","学位","学年","年级","学期序号","表头学分","列项下界","列项上界","核对结果","校方来源"]]
        fall_rows=[["学校 ID","专业 ID","年级","学期序号","号段","课号","秋季班号","周时刻","显示审批标志",
                    "本科可选","可用名额","教室","秋季来源","本科计分依据"]]
    for k,data in schools.items():
        cat=data["catalog"]
        row=data["coverage"]
        c=row["counts"]
        scope=[data["rank"],k,data["name"]]
        totals.append([*scope,cat["official_measure"],cat["official_total"],cat["comparable"],row["primary"],
              row["expanded_unit"],*[c[m] for m in METRICS],c["no_link_in_scope"],row["modeled_programs"],
              row["tested_programs"],None,None,None,None,cat["scope"],cat["gaps"]])
        s=data["staff"]
        z=data["band"]
        public.append([*scope,s["unitid"],s["enrollment_year"],s["students_total"],s["undergraduates"],
                       s["staff_year"],s["instructional_total"],s["instructional_full_time"],
                       s["instructional_part_time"],s["instructional_fte"],s["teaching_assistants"],
                       z["fall_year"],z["sections"],z["confirmed_subsections"],z["header_year_conflict"],z["source_url"]])
        for p in data["programs"]:
            rows.append([k,p["id"],p["name"],p["degree"],p["code"],p["campus"],p["kind"],
                         " · ".join(p["units"]) or None,p["expanded"],*flags(p),p["source"],p["term"],
                         p["accessed"],p["locator"],p["page"]])
            for i,b in enumerate(p["links"]):
                for n in b or ():
                    evidence.append([k,p["id"],p["name"],LABELS[i],p["urls"][n]])
            if info:=p.get("edition"):
                base=[k,p["id"],p["name"],EDITION_SCOPE[info["scope"]]]
                tail=[]
                if version in (v14.VERSION,reach.VERSION):
                    tail=[info["batch"],info.get("finding")]
                    if info["batch"] in ("reach14","reach15"):
                        if not info["references"]:
                            base[-1]=REVIEW_STATUS[info["status"]]
                        for x in decisions.index()[p["id"]]["observations"]:
                            findings.append([k,p["id"],p["name"],x["phase"],x["use"],x["via"],source_term(x),
                                x["section"],x["observation"],"、".join(LABELS[METRICS.index(m)] for m in x["metrics"]) or None,x["url"]])
                        if info["batch"]=="reach15":
                            x=info["review"]
                            ref=info["references"][0] if info["references"] else None
                            findings.append([k,p["id"],p["name"],"reach15",x["status"],x["access"],
                                source_term(ref) if ref else None,x["section"],x["finding"],
                                "、".join(LABELS[METRICS.index(m)] for m in ref["metrics"]) if ref else None,x["url"]])
                if not info["references"]:
                    dated.append([*base,None,None,*([None]*len(METRICS)),None,info["reason"],*tail])
                for ref in info["references"]:
                    term=source_term(ref)
                    dated.append([*base,term,ref["label"],*(key in ref["metrics"] for key in METRICS),ref["url"],None,*tail])
            if version==reach.VERSION and (plan:=p.get("semester_check")):
                for t in plan["terms"]:
                    label={"equal":"相符","within_range":"在区间内","unexplained":"差异待核"}[t["check"]]
                    term_rows.append([k,p["id"],plan["degree"],plan["edition"],t["year"],t["semester"],
                                      t["printed"],t["minimum"],t["maximum"],label,plan["source"]])
                if fall:=plan.get("fall"):
                    for c in fall["courses"]:
                        fall_rows.append([k,p["id"],c["year"],c["semester"],c["label"],c["code"],c["section"],
                                          c["schedule"],c["clearance_icon"],c["eligible"],c["available_seats"],
                                          c["room"],fall["source"],fall["policy"] if c["undergraduate_use_check"] else None])
        for file in row["prior_sources"]:
            layers.append([k,row["directory_term"],"前批"," / ".join(row["layers"]),None,"university/catalogs/"+file])
        for part in row["supplements"]:
            layers.append([k,row["directory_term"],"增补"," / ".join(row["layers"]),part["period"],part["artifact"]])
    for src in read_json(BASE/"sources.json"):
        origins.append([src["school_id"],src["source_id"],src["table"],src["term"],src["accessed"],
                        src["fields"],src["method"],src["url"]])
    result={"阅读说明":opening,"逐校缺口":totals,"师生与主班":public,"专业明细":rows,"培养证据":evidence,
            "目录来源":origins,"培养批次":layers,**entry.worksheets(schools)}
    if version==v13.VERSION:
        result["新增年版"]=dated
    if version in (v14.VERSION,reach.VERSION):
        result.update({"逐项年版":dated,"复核依据":findings})
    if version==reach.VERSION:
        result.update({"学期学分核对":term_rows,"秋季课号核查":fall_rows})
    return result


def build(dest, version="current"):
    data=by_school(version)
    dest.mkdir(exist_ok=True,parents=True)
    contents=sheets(data)
    export_book(dest/"program-coverage.xlsx",contents)
    with (dest/"entry.jsonl").open("w",encoding="utf8",newline="\n") as f:
        for k,row in data.items():
            f.write(packed(dict(school_id=k,**row["entry"]))+"\n")
    with (dest/"program-coverage.jsonl").open("w",encoding="utf8",newline="\n") as f:
        for k,row in data.items():
            for item in row["programs"]:
                support={key:None if v is None else [item["urls"][i] for i in v]
                         for key,v in zip(METRICS,item["links"],strict=True)}
                payload={field:value for field,value in item.items() if field not in ("links","urls")}
                if "directory_version" in row:
                    payload["directory_version"]=row["directory_version"]
                f.write(packed(dict(school_id=k,**payload,support=support))+"\n")
    print({k:len(v)-1 for k,v in contents.items()})


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,default=Path("output/research"))
    cli.add_argument("--version",choices=RELEASES,default="current")
    args=cli.parse_args()
    build(args.out,args.version)
