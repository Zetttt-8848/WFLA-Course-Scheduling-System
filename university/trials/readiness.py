"""Preposition complete packages without changing a single person's actual requests."""
from __future__ import annotations
from pathlib import Path
import argparse

from .registry import schools,variant
from .profile import generate
from .run import event_for,save_once
from .archive import stored,require,BASE,SHOCK_FIELDS
from ..campus.disrupt import impact
from ..campus.protocol import SPEC,digest,freeze,at_least
from ..campus.readiness import check_packages
from ..campus.runner import execute,environment,read,save
from ..campus.recovery import repair,changes,_limits
from ..campus.metrics import measure,comparison
from ..campus.witness import replay,compact,line
from ..reports import export_book


ROOT=Path(__file__).parent
DESIGN=read(ROOT/"readiness.json")
ID=DESIGN["id"]
DEST=ROOT/"evidence"/ID
EVENTS=["demand_surge."+level for level in SPEC["levels"]]


def references(key):
    phase=variant(key)
    d=generate(key)
    m=freeze(d,variant=phase)
    baseline,rows=stored(key)
    old,a=replay(d,m,baseline["normal"][BASE])
    require(a and a["valid"],"Initial witness missing")
    completed=sorted(u for u,outcome in a["outcomes"].items() if outcome["complete"])
    source={}
    for name in EVENTS:
        e=event_for(d,old,name,m["seed"])
        require(digest(e)==baseline["events"][name]["incident_hash"],"Different original event")
        source[name]=e
    reg=dict(study=ID,design_hash=digest(DESIGN),school_id=key,phase=phase,
             manifest_hash=digest(m),protected_hash=digest(completed),baseline_hash=digest(old),
             demand_increases={k:digest(v["new_students"]) for k,v in source.items()})
    return reg,d,m,old,a,completed,source,rows


def rebind(event,plan):
    return dict(event,original_hash=digest(plan))


def run(key,out):
    reg,d,m,_,_,completed,events,_=references(key)
    env=environment()
    require(env["commit"] and env["dirty"] is False,"Use an isolated revision")
    root=Path(out)/key
    save_once(root/"registration.json",dict(environment=env,fixed=reg))
    file=root/"normal.json"
    if not file.exists():
        bundle=execute(d,mode="balanced",variant=m["variant"],manifest=m,preserve=completed,
                       readiness=True,retain=True)
        save(file,compact(bundle))
    record=read(file)
    p,a=replay(d,m,record)
    if a and a["valid"]:
        check_packages(d,p,record["log"]["spare"],preserve=completed)
    print(key,"normal",record["summary"]["K"],"probes",len(record["log"].get("spare",{})),flush=True)
    for name,event in events.items():
        target=root/(name+".json")
        if target.exists():
            continue
        if not (a and a["valid"]):
            save(target,dict(skip="no_verified_plan"))
            continue
        e=rebind(event,p)
        live=impact(d,p,e)["changed"]
        save_once(root/"sealed"/(name+".json"),dict(event=digest(e),manifest=freeze(live,variant=m["variant"])))
        answer=repair(d,p,e,strategies=["global"],variant=m["variant"],service_first=True,
                      retain=True,match_before=True)
        b=answer["methods"]["global"]
        c=b["change"]
        save(target,dict(record=compact(b),detection=answer["detection_s"],elapsed=c["recovery_s"],
                         impact_hash=digest(answer["impact"]),change_hash=digest(c),event_hash=digest(e)))
        print(key,name,c.get("incumbent_K"),c.get("new_K"),c.get("new_N"),c["combined_threshold"],flush=True)


def collect(key,out):
    root=Path(out)/key
    data=dict(metadata=read(root/"registration.json"),normal=read(root/"normal.json"),events={})
    for name in EVENTS:
        info=read(root/(name+".json"))
        if not info.get("skip"):
            info["sealed"]=read(root/"sealed"/(name+".json"))
        data["events"][name]=info
    return data


def assess(key,obj):
    reg,d,m,old,a0,completed,events,rows=references(key)
    meta=obj["metadata"]
    require(meta["fixed"]==reg and meta["environment"]["commit"] and meta["environment"]["dirty"] is False
            and set(obj["events"])==set(EVENTS),"Different intervention or cohort")
    first=obj["normal"]
    raw=first["log"]
    require(raw.get("readiness") and raw.get("retain_incumbents") and raw["mode"]=="balanced" and
        raw["weights"]==[1,1] and all(raw[k]==v for k,v in m["limits"].items()),"Wrong baseline intervention")
    path=f"university/trials/evidence/{ID}/{key}.json"
    plan,a=replay(d,m,first)
    normal_info=dict(origin_K=a0["K"],origin_open=a0["open_count"],origin_required=a0["required_rate"],
                     origin_primary=a0["primary_rate"],split=m["variant"])
    valid=a and a["valid"]
    loads=None
    paired={}
    if valid:
        stats=check_packages(d,plan,raw["spare"],preserve=completed)
        require(all(a["outcomes"][uid]["complete"] for uid in completed),"Lost a completion before shock")
        for stage in raw["stages"]:
            if stage["name"]=="spare_full_baskets" and stage["status"]=="OPTIMAL":
                require(stage["value"]==-stats["simultaneous_probes"],"Probe count differs from decoded slots")
        loads=measure(d,a)
        paired=comparison(a0,a,measure(d,a0),loads)
        normal_info.update(**stats,changed_assignments=sum(plan["assignments"][u]!=v
                      for u,v in old["assignments"].items()),paired_hash=digest(paired),
                      lost_original=len(paired["lost"]),old_posts=a0["teachers_used"],
                      lost_required=len(paired["mandatory_losses"]),guard=paired["no_loss_guard"],
                      both_primary_improved=paired["both_primary_improved"])
    yield line(d,first,ID+"-normal",path,loads=loads,extra=normal_info),dict(paired=paired,audit=a)
    for name in EVENTS:
        saved=obj["events"][name]
        previous=next(r for r in rows if r["scenario_id"]==name and r["coverage"]["method"]=="global")
        if not valid:
            require(saved==dict(skip="no_verified_plan"),"Missing original solution")
            yield dict(school_id=key,scenario_id=name,term=d["term"],run_id=ID+"-recovery",
                       evidence_type="synthetic",pass_95=None,N=previous["N"],K=None,coverage={},
                       blocker="no_verified_plan",status="not_run",artifact_path=path),{}
            continue
        w=saved["record"]
        e=rebind(events[name],plan)
        x=impact(d,plan,e)
        live=x["changed"]
        frozen=freeze(live,variant=m["variant"])
        require(digest(e)==saved["event_hash"]==saved["sealed"]["event"] and
                frozen==saved["sealed"]["manifest"] and frozen["N"]==previous["N"] and
                digest({k:sorted(x[k]) for k in SHOCK_FIELDS})==saved["impact_hash"],"Wrong cohort or severity")
        raw=w["log"]
        budget=_limits(e)
        ceiling=round(100*budget["max_changed_share"])*len(plan["open"])//100
        require(raw.get("retain_incumbents") and raw.get("package_matching") and
                raw["change_ceiling"]==ceiling and raw["mode"]=="coverage" and
                raw["workers"]==frozen["limits"]["workers"] and raw["memory_mib"]==frozen["limits"]["memory_mib"]
                and raw["seconds"]<=budget["recovery_seconds"] and
                saved["elapsed"]+1e-5>=saved["detection"]+w["audit_s"]+raw["runtime_s"],"Wrong budget")
        p2,a2=replay(live,frozen,w,affected=x["affected"])
        b=dict(audit=a2,summary=w["summary"],solver={**raw,"plan":p2})
        c=changes(x,e,b,loads,budget,saved["elapsed"])
        require(digest(c)==saved["change_hash"],"Impact calculation changed")
        baseline=previous["coverage"]
        details=dict(split=m["variant"],original_N=previous["N"],original_K=previous["K"],
                     original_combined=baseline["combined_threshold"],original_new_K=baseline.get("new_K"),
                     original_new_N=baseline["new_N"],original_edits=baseline.get("changed_sections"),
                     original_open=a0["open_count"],current_open=a["open_count"],edit_limit=ceiling,
                     original_strict=bool(baseline["combined_threshold"] and
                         at_least(baseline["new_K"],baseline["new_N"])))
        details.update({k:c.get(k) for k in ("incumbent_N","incumbent_K","new_N","new_K","recovery_s",
             "combined_threshold","within_deadline","within_change_limit","previously_unaffected_students_changed",
             "previously_unaffected_instructors_changed")})
        require(details["original_new_N"]==len(x["entrants"])==c["new_N"],"Applicant drift")
        details["entry_threshold"]=at_least(c["new_K"],c["new_N"]) if c.get("new_K") is not None else None
        details["joint_plus_entry"]=bool(c["combined_threshold"] and details["entry_threshold"])
        details["group_hash"]=digest(a2["groups"]) if a2 and a2["valid"] else None
        r=line(live,w,ID+"-recovery",path,loads=measure(live,a2) if details["group_hash"] else None,
               changes=c,extra=details)
        if r["status"]=="observed_only" and not details["joint_plus_entry"]:
            r.update(status="diagnostic_gap",blocker="recovery_or_entrant_gap")
        yield r,dict(change=c,audit=a2)


def fetch(key):
    packet=read(DEST/(key+".json"))
    require(packet["digest"]==digest([packet["study"],packet["rows"]]) and
            len(packet["rows"])==1+len(EVENTS) and
            all(r["school_id"]==key and r["pass_95"] is None for r in packet["rows"]),"Damaged archive")
    return packet


def progress_rows():
    for key in schools():
        if (DEST/(key+".json")).exists():
            yield from fetch(key)["rows"]


def verify(key,out=None):
    data=collect(key,out) if out else fetch(key)["study"]
    entries=list(assess(key,data))
    rows=[r for r,v in entries]
    if out:
        save_once(DEST/(key+".json"),dict(study=data,rows=rows,digest=digest([data,rows])))
    else:
        require(rows==fetch(key)["rows"],"Outcomes do not match archive")
    return entries


def report(path):
    n=[["学校","原 K","新 K","N","原班","新班","原岗位","新岗位","同时可容纳额外组合","原完整者失配",
        "必修数量降低人数","原首选率","新首选率","学生 P95","教师 P95","负荷保护","双方改善","求解秒"]]
    e=[["学校","事故","原 K","新 K","同一 N","新增 N","原新增 K","新新增 K","既有人数","既有完整",
        "原变动","新变动","改班上限","原开班数","新开班数","原联合阈值","新联合阈值","原加验新增组",
        "新加验新增组","重排秒","硬违规","原无关人员变动","原无关教师变动"]]
    g=[["学校","事故","维度","标签","K","N","低于线","原因"]]
    p=[["学校","群体","共同人数","指标","原均值","新均值","原P95","新P95","差值中位数","差值P90",
        "差值P95","恶化","改善"]]
    for key in schools():
        for r,v in verify(key):
            c=r["coverage"]
            if r["scenario_id"]=="normal":
                n.append([key,c["origin_K"],r["K"],r["N"],c["origin_open"],c.get("open_count"),c.get("old_posts"),
                      c.get("teachers_used"),c.get("simultaneous_probes"),c.get("lost_original"),c.get("lost_required"),
                      c["origin_primary"],c.get("primary_rate"),r.get("student_load_p95"),r.get("instructor_load_p95"),
                      c.get("guard"),c.get("both_primary_improved"),r["runtime_s"]])
                for role in ("student","instructor"):
                    if not v["paired"]:
                        continue
                    h=v["paired"][role]
                    for metric,x in h["paired"].items():
                        p.append([key,role,h["common"],metric,x["before"]["mean"],x["after"]["mean"],
                                  x["before"]["p95"],x["after"]["p95"],x["difference"]["median"],
                                  x["difference"]["p90"],x["difference"]["p95"],x["worse"],x["improved"]])
            else:
                e.append([key,r["scenario_id"],c.get("original_K"),r["K"],r["N"],*[c.get(k) for k in (
                 "new_N","original_new_K","new_K","incumbent_N","incumbent_K","original_edits","changed_sections",
                 "edit_limit","original_open","current_open","original_combined","combined_threshold",
                 "original_strict","joint_plus_entry","recovery_s")],r.get("hard_violations"),
                 c.get("previously_unaffected_students_changed"),c.get("previously_unaffected_instructors_changed")])
            if v.get("audit") and v["audit"]["valid"]:
                for z in v["audit"]["groups"]:
                    g.append([key,r["scenario_id"],z["axis"]," · ".join(z["labels"]),z["K"],z["N"],
                             not z["threshold_met"],str(z["reasons"])])
    notes=[["解释","边界"],["人群","全部为原面板的模拟请求。每个情景的新增名册、许可和预算不变。"],
           ["原始","原表为 balanced-1-1，事件为同一组新增者和原 global 修复，包含原有失败。"],
           ["新","重新确定正常课表，再作优先满足整体服务要求和保持原获配者的修复，效果为整套策略差异。"],
           ["额外组合","仅作可用空间核查，与实际登记名册完全分开，绝不计入分子或分母。"],
           ["加验","全校、恢复、变动、预算四项阈值之外，额外检查新增组也达到 95%。"]]
    export_book(path,{"说明":notes,"常态":n,"事件":e,"分组":g,"配对":p})
    print(len(n)-1,len(e)-1,len(g)-1,len(p)-1)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("op",choices=["run","release","verify","report"])
    cli.add_argument("--out",type=Path)
    cli.add_argument("--parts",type=int,default=1)
    cli.add_argument("--partition",type=int,default=0)
    args=cli.parse_args()
    if args.op=="report":
        report(args.out or Path("output/research/readiness.xlsx"))
    else:
        if not 0<=args.partition<args.parts or args.op!="verify" and not args.out:
            cli.error("Use new folder and valid partition")
        for i,key in enumerate(schools()):
            if i%args.parts!=args.partition:
                continue
            if args.op=="run":
                run(key,args.out)
            else:
                pairs=verify(key,args.out if args.op=="release" else None)
                print(key,[r.get("K") for r,d in pairs],flush=True)
