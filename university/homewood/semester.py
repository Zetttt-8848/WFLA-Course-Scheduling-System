"""Room continuity over the entire projected semester, with a separate expansion ledger."""
from __future__ import annotations

import argparse
from datetime import datetime,timezone
from pathlib import Path
from time import monotonic

from ..campus.protocol import digest
from ..campus.runner import read,save,environment,peak_mib
from ..reports import export_book
from .observation import STUDY,BASE
from .review import panels,amendments,VERSION
from .pressure import periods,layers,evaluate
from .check import check_mapping,verify_meeting,verify_histogram
from .fixed_rooms import construct,allocate,check_witness,MAXIMUM,SECONDS,SEED,WORKERS,MEMORY

ARCHIVE=BASE/"semester.json"
POLICY=dict(seed=SEED,attempts=1,maximum=MAXIMUM,seconds=SECONDS,workers=WORKERS,memory_mib=MEMORY,
            limit_scope="conditional CP-SAT step only; deterministic construction and audits timed separately")
CODE=("observation.py","review.py","check.py","pressure.py","fixed_rooms.py","semester.py",
      "../policies/hopkins_links.py","../policies/hopkins_map.py","../policies/hopkins.py","../policies/hopkins_rooms.py")


def spec():
    return dict(prior=digest(STUDY),conditions=digest(VERSION),limits=POLICY,
                code=digest({k:(BASE/k).read_text("utf8") for k in CODE}))


def evidence(head,arm,summary,verified,method):
    # Separate machine-dependent timing from the deterministically checkable payload.
    testing={k:v for k,v in method.items() if k!="cp_sat"}
    if method.get("cp_sat"):
        testing["cp_sat"]={k:v for k,v in method["cp_sat"].items() if k not in ("elapsed_s","engine_s")}
    physical=summary["peak_missing"]
    proof=testing.get("cp_sat",{})
    tightened=proof.get("status")=="INFEASIBLE" and proof.get("within")
    a,b=verified["zero"],verified["expanded"]
    if (testing["lower"]!=physical+int(bool(tightened)) or testing["upper"]<testing["lower"]
            or testing["exact"]!=(testing["upper"]==testing["lower"])
            or a["registration_keys"]!=b["registration_keys"]
            or a["missed_periods"]<physical or a["missing_room_minutes"]<summary["missing_room_minutes"]
            or b["overflow_minutes"]<summary["missing_room_minutes"] or a["overflow_periods"] or b["missed_periods"]
            or a["verified_conflicts"] or b["verified_conflicts"]
            or testing["candidates"][testing["basic"]][1]!=a["missed_periods"]):
        raise ValueError("Invalid fixed-room certificate")
    return dict(registration=digest(head),arm=arm,simultaneous=summary,checked=verified,construction=testing)


def process(action,source,folder,archive=ARCHIVE):
    if action not in {"run","resume","collect","verify"}:
        raise ValueError("Unexpected action")
    design=spec()
    if action=="run":
        folder.mkdir(exist_ok=False,parents=True)
        save(folder/"design.json",design,pretty=True)
    elif read(folder/"design.json")!=design:
        raise ValueError("Use the code, data and resource limits of the registered run")
    started=monotonic()
    env=environment()
    views,review=amendments(source)
    items=list(panels())
    outcome=[]
    details={}
    setup={}
    for demand,rows in views.items():
        for key in STUDY["scenarios"]:
            before=monotonic()
            classes=periods(rows,key)
            groups,meta=layers(classes)
            verified=check_mapping(rows,classes,groups,key)
            graph=construct(classes,groups)
            label=demand+"-"+key
            details[label]=dict(**meta,cliques=len(graph.cliques),edges=sum(x.bit_count() for x in graph.adjacent)//2,
                retained_keys=len(rows),courses=len({r["course"] for r in rows}))
            setup[label]=monotonic()-before
            normal={}
            for arm,rooms in items:
                if arm["demand"]!=demand or arm["identity"]!=key:
                    continue
                tick=monotonic()
                start=datetime.now(timezone.utc).isoformat()
                ref=normal[arm["capacity"]] if arm["closed"] else (None,None)
                summary,profile=evaluate(classes,groups,rooms,ref[1])
                if not arm["closed"]:
                    normal[arm["capacity"]]=summary,profile
                verify_meeting(verified,rooms,summary)
                verify_histogram(summary,meta,ref[0])
                head=dict(specification=design,arm=arm,classes=digest(details[label]),screening=digest(review))
                name=arm["scenario_id"]
                dst=folder/(name+".json")
                fresh=action=="run" or (action=="resume" and not dst.exists())
                if fresh:
                    create=monotonic()
                    plan,method=allocate(graph,rooms,summary["peak_missing"])
                    solving=monotonic()-create
                else:
                    saved=read(dst)
                    if saved["registration"]!=head:
                        raise ValueError("The frozen case differs")
                    method=saved["method"]
                    plan=saved["assignments"]
                check=monotonic()
                audit=check_witness(verified,rooms,plan)
                checked=monotonic()-check
                if method["upper"]!=len(plan["overflow"]):
                    raise ValueError("Overflow space missing")
                record=evidence(head,arm,summary,audit,method)
                if fresh:
                    log=dict(started_utc=start,environment=env,solve_s=solving,check_s=checked,total_s=monotonic()-tick,
                             cp_sat=method.get("cp_sat"),peak_mib=peak_mib())
                    save(dst,dict(registration=head,assignments=plan,method=method,hash=digest(record),log=log))
                else:
                    if saved["hash"]!=digest(record):
                        raise ValueError("Room-plan evidence differs from local replay")
                    log=saved["log"]
                outcome.append(dict(data=record,log=log))
                if not arm["closed"] or not method["exact"] or len(outcome)%16==0:
                    print(len(outcome),name,summary["peak_missing"],method["lower"],method["upper"],
                          audit["zero"]["missed_periods"],round(log["total_s"],3),flush=True)
    collection=dict(design=design,review=review,summary=details,results=outcome)
    result=dict(payload=collection,hash=digest(collection))
    validate(result)
    if action=="collect":
        save(archive,result)
    elif action=="verify" and result!=read(archive):
        raise ValueError("Stored semester evidence differs from local witnesses")
    print(action,len(outcome),round(monotonic()-started,3),"s",result["hash"],flush=True)
    if action in ("run","resume"):
        save(folder/("setup-"+action+"-"+str(len(list(folder.glob("setup-*.json"))))+".json"),
             dict(setup_s=setup,total_s=monotonic()-started))
    return result


def validate(result):
    data=result["payload"]
    if (digest(data)!=result["hash"] or data["design"]["conditions"]!=digest(VERSION)
            or data["design"]["prior"]!=digest(STUDY) or data["design"]["limits"]!=POLICY):
        raise ValueError("Archive integrity or study criteria changed")
    planned={a["scenario_id"]:a for a,_ in panels()}
    normal={}
    bounds={}
    for row in data["results"]:
        item=row["data"]
        arm=item["arm"]
        if planned.pop(arm["scenario_id"],None)!=arm:
            raise ValueError("Duplicate or changed school scenario")
        summary=item["simultaneous"]
        meta=data["summary"][arm["demand"]+"-"+arm["identity"]]
        header=dict(specification=data["design"],arm=arm,classes=digest(meta),screening=digest(data["review"]))
        if evidence(header,arm,summary,item["checked"],item["construction"])!=item:
            raise ValueError("Incorrect fixed-room counts")
        where=(arm["demand"],arm["identity"],arm["capacity"])
        ref=normal.get(where)
        if arm["closed"] and not ref:
            raise ValueError("Missing reference")
        if not arm["closed"]:
            normal[where]=summary
        verify_histogram(summary,meta,ref)
        w=summary["worst"]
        if max(0,w["required"]-w["eligible"])!=w["shortfall"] or w["shortfall"]!=summary["peak_missing"]:
            raise ValueError("Contradictory capacity cut")
        if any(z["registration_keys"]!=meta["retained_keys"] or z["requested_periods"]!=meta["physical_intervals"]
               for z in item["checked"].values()):
            raise ValueError("Wrong underlying scope")
        bounds[where,arm["closed"]]=item["construction"]
    if planned:
        raise ValueError("Incomplete closure grid")
    for (where,closed),c in bounds.items():
        if closed and c["upper"]<bounds[where,None]["lower"]:
            raise ValueError("A building closure cannot relax the demand")
    for demand in VERSION["demand"]:
        samples=[data["summary"][demand+"-"+key] for key in STUDY["scenarios"]]
        if len({r["requested_seat_minutes"] for r in samples})!=1:
            raise ValueError("Merged timetable lost requested seat minutes")
    return data


def workbook(result,output):
    payload=validate(result)
    scope=[["条件","Homewood 键","课号","原始组件","物理时段","日历场次","最大同时上课","冲突对数","名义席位分钟"]]
    for name,stats in payload["summary"].items():
        scope.append([name,*(stats[k] for k in ("retained_keys","courses","source_intervals","physical_intervals",
                                 "instances","max_concurrent","edges","requested_seat_minutes"))])
    base=[["情景","争议记录口径","合班假设","容量口径","停用楼","教室数","名义席位","逐时下界",
           "原预算无法放置时段数","原预算受影响登记键数","原预算缺少间分钟","构造方法","原预算课表摘要"]]
    extra=[["情景","假设额外单间容量","至少需增加间数","已构造增加间数","已证最小","受用额外空间时段数",
            "受用额外空间间分钟","构造方法","CP结果","执行秒","复核秒","峰值MiB","候选摘要"]]
    cuts=[["情景","日期","开始","结束","容量门槛","需求","供给","瞬时缺口","缺房间分钟","较常态增加间分钟"]]
    for r in payload["results"]:
        a=r["data"]["arm"]
        k=a["scenario_id"]
        v=r["data"]["simultaneous"]
        c=r["data"]["construction"]
        u=r["data"]["checked"]["zero"]
        b=r["data"]["checked"]["expanded"]
        base.append([k,a["demand"],a["identity"],a["capacity"],a["closed"] or "常态",a["rooms"],a["seats"],
                    v["peak_missing"],u["missed_periods"],u["keys_with_unplaced_meetings"],u["missing_room_minutes"],
                    c["basic"],u["assignment_hash"]])
        extra.append([k,MAXIMUM,c["lower"],c["upper"],c["exact"],b["overflow_periods"],b["overflow_minutes"],
                    c["construction"],c.get("cp_sat",{}).get("status"),r["log"]["solve_s"],r["log"]["check_s"],
                    r["log"]["peak_mib"],b["assignment_hash"]])
        w=v["worst"]
        cuts.append([k,w["date"],*(f"{w[f]//60:02d}:{w[f]%60:02d}" for f in ("start","end")),
            w["threshold"],w["required"],w["eligible"],v["peak_missing"],v["missing_room_minutes"],
            v["extra_missing_room_minutes"]])
    notes=[["口径","说明"],["对象","Johns Hopkins Homewood 两个本科层次的课程键，2026 秋"],
           ["原预算","构造的逐时段固定房间方案。未安排的时段仍保留。未证明原预算最大覆盖。"],
           ["条件扩容","新增仅是假设 460 座空间，借用量上下界相遇才称该模型下最少。"],
           ["分母","班表名义限额并非学生请求。真实 K、N、通过率均未核。"],
           ["限制","尚缺校内专属空间、设备、研究生占用、教师和实际需求。"]]
    export_book(output,{"阅读说明":notes,"口径与原始计数":scope,"原预算":base,"假设扩容":extra,"最坏时段":cuts})


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("run","resume","collect","verify","report"))
    parser.add_argument("--source",type=Path)
    parser.add_argument("--folder",type=Path)
    parser.add_argument("--archive",type=Path,default=ARCHIVE)
    parser.add_argument("--xlsx",type=Path)
    args=parser.parse_args()
    if args.action=="report":
        result=read(args.archive)
        print(len(validate(result)["results"]),result["hash"])
    else:
        if not args.source or not args.folder:
            parser.error("Supply the frozen search folder and a local witness directory")
        result=process(args.action,args.source,args.folder,args.archive)
    if args.xlsx:
        workbook(result,args.xlsx)
