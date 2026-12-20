"""Run and independently reconstruct advance-sections-v1 on all exposed profiles."""
from __future__ import annotations
import argparse
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
from time import monotonic

from .archive import require,SHOCK_FIELDS
from .expansion import fetch as grants
from .intake import context,fetch as readiness,assess as originals
from .readiness import EVENTS,schools,variant,generate
from .run import save_once
from .standby import (DESIGN,ID,ARMS,activate,ceiling,certify,check_menu,
                      fits,lower_bound,prepare,redesign)
from ..campus.disrupt import impact
from ..campus.protocol import digest,freeze,at_least
from ..campus.runner import environment,read,peak_mib,signpost,execute
from ..campus.recovery import changes,_limits
from ..campus.metrics import measure,comparison
from ..campus.witness import replay,compact,line
from ..reports import export_book


ROOT=Path(__file__).parent
DEST=ROOT/"evidence"/ID


def source(key):
    """Read only the pre-term baseline information to construct both proposals."""
    d=generate(key)
    m=freeze(d,variant=variant(key))
    approved=readiness(key)["study"]["normal"]
    p,a=replay(d,m,approved)
    require(a and a["valid"],"Unverified reference")
    return d,m,p,a


def proposals(key):
    d,m,p,a=source(key)
    cards={}
    menu={}
    for arm in ARMS:
        g=redesign(d,arm)
        check_menu(d,g,arm)
        f=freeze(g,variant=m["variant"])
        require(f["demand_hash"]==m["demand_hash"] and f["N"]==m["N"] and g["students"]==d["students"],
                "Inconsistent denominator")
        cards[arm]=dict(frozen=digest(f),ceiling=ceiling(g),floor=lower_bound(g))
        menu[arm]=(g,f)
    fixed=dict(original_input=digest(d),baseline=digest(p),design=digest(DESIGN),arms=cards,
               term=d["term"],phase=m["variant"],school_id=key)
    return fixed,d,m,p,a,menu


def normal(d,m,before):
    timestamp=datetime.now(timezone.utc).isoformat()
    raw=prepare(d,before,m)
    start=monotonic()
    trace=certify(d,before,raw["plan"],raw["tickets"])
    raw["peak_mib"]=peak_mib()
    a,s=signpost(d,m,raw)
    w=compact(dict(manifest=m,solver=raw,audit=a,summary=s,started_utc=timestamp,audit_s=monotonic()-start))
    return dict(record=w,trace=trace)


def incident(d,plan,old,variant_name,source_event):
    e=dict(source_event,input_hash=digest(d),original_hash=digest(plan))
    x=impact(d,plan,e)
    f=freeze(x["changed"],variant=variant_name)
    n=min(len(plan["open"]),len(old["open"]))
    cap=round(100*_limits(e)["max_changed_share"])*n//100
    seal=dict(event_hash=digest(e),input_hash=digest(d),prior_hash=digest(plan),frozen=digest(f),
              arrivals=digest(e["new_students"]),impact=digest({k:sorted(x[k]) for k in SHOCK_FIELDS}),
              max_edits=cap)
    return seal,e


def respond(d,plan,tickets,e,variant_name,max_edits,*,reactivate_from=None):
    """Use a verified slot when it covers the entire group. Otherwise solve once."""
    start=monotonic()
    timestamp=datetime.now(timezone.utc).isoformat()
    x=impact(d,plan,e)
    live=x["changed"]
    f=freeze(live,variant=variant_name)
    oldloads=measure(d,x["before"])
    limits=_limits(e)
    direct=fits(d,e["new_students"],tickets)
    detected=monotonic()-start
    if direct:
        if reactivate_from is not None:
            from .callable import dispatch
            new=dispatch(plan,reactivate_from,e["new_students"],tickets,live)
        else:
            new=activate(plan,e["new_students"],tickets,live)
        t=monotonic()-start
        raw=dict(mode="assign_slots",seed=f["seed"],**f["limits"],status="ALLOCATED",plan=new,
                 candidate_s=t,runtime_s=t,stages=[],peak_mib=peak_mib())
        raw["seconds"]=min(raw["seconds"],limits["recovery_seconds"])
        if reactivate_from is not None:
            raw.update(mode="activate_slots",activated=sorted(new["open"].keys()-plan["open"].keys()))
        audit_start=monotonic()
        a,s=signpost(live,f,raw,affected=x["affected"])
        b=dict(manifest=f,solver=raw,audit=a,summary=s,started_utc=timestamp,audit_s=monotonic()-audit_start)
    else:
        left=limits["recovery_seconds"]-detected-1.0
        b=execute(live,manifest=f,variant=variant_name,mode="physical",affected=x["affected"],before=plan,
                  preserve=x["intact"],seconds_left=left,change_ceiling=max_edits,retain=True,match_before=True,
                  entrant_target=x["entrants"])
    c=changes(x,e,b,oldloads,limits,monotonic()-start)
    elapsed=monotonic()-start
    if elapsed>limits["recovery_seconds"] and c.get("within_deadline"):
        c=changes(x,e,b,oldloads,limits,elapsed)
    c["recovery_s"]=elapsed
    return dict(record=compact(b),change_hash=digest(c),elapsed=elapsed,detected=detected)


def run(key,root):
    fixed,d,m,p,prior,menu=proposals(key)
    env=environment()
    require(env["commit"] and env["dirty"] is False,"Use the frozen revision")
    parent=Path(root)/key
    save_once(parent/"registration.json",dict(fixed=fixed,environment=env))
    starts={}
    for arm,(g,f) in menu.items():
        loc=parent/arm/"normal.json"
        if not loc.exists():
            save_once(loc,normal(g,f,p))
        saved=read(loc)
        w=saved["record"]
        plan,a=replay(g,f,w)
        tickets=w["log"]["tickets"]
        require(certify(g,p,plan,tickets)==saved["trace"],"Pre-term schedule is not reproducible")
        starts[arm]=(plan,tickets)
        print(key,arm,"normal",a["K"],len(tickets),ceiling(g),w["log"]["status"],flush=True)
    # Both prospective plans have already been frozen and verified.
    packet,doc,_,old,_,events=context(key)
    require(d==doc and p==old,"Different source events")
    for arm,(g,f) in menu.items():
        start,tickets=starts[arm]
        for name,e in events.items():
            loc=parent/arm/name
            seal,bound=incident(g,start,old,f["variant"],e)
            save_once(loc/"registration.json",seal)
            file=loc/"response.json"
            if file.exists():
                continue
            result=respond(g,start,tickets,bound,f["variant"],seal["max_edits"])
            save_once(file,result)
            z=result["record"]
            print(key,arm,name,z["log"]["mode"],z["summary"]["K"],z["summary"]["N"],
                  z["log"]["status"],round(result["elapsed"],3),flush=True)


def collect(key,root):
    root=Path(root)/key
    runs={}
    for arm in ARMS:
        folder=root/arm
        events={name:dict(seal=read(folder/name/"registration.json"),answer=read(folder/name/"response.json"))
                for name in EVENTS}
        runs[arm]=dict(initial=read(folder/"normal.json"),events=events)
    return dict(meta=read(root/"registration.json"),runs=runs)


def assess(key,data):
    fixed,d,m,old,prior,menu=proposals(key)
    meta=data["meta"]
    require(fixed==meta["fixed"] and meta["environment"]["commit"] and meta["environment"]["dirty"] is False
            and set(data["runs"])==set(ARMS),"Pre-term registration drift")
    packet,doc,_,approved,_,events=context(key)
    require(doc==d and approved==old,"Historical schedule mismatch")
    orig=list(originals(key,packet["study"]))
    require(packet["rows"]==[row for row,value in orig],"Reference cannot be verified")
    previous=dict(zip(EVENTS,orig[1:],strict=True))
    controls={(r["scenario_id"],r["coverage"]["condition"]):r for r in grants(key)["rows"]}
    path=f"university/trials/evidence/{ID}/{key}.json"
    for arm,(g,f) in menu.items():
        run=data["runs"][arm]
        w=run["initial"]["record"]
        log=w["log"]
        require(log["mode"]=="prospective" and all(log[k]==v for k,v in f["limits"].items()) and
                set(run["events"])==set(EVENTS),"Changed intervention or missing events")
        start,a=replay(g,f,w)
        tickets=log["tickets"]
        trace=certify(g,old,start,tickets)
        require(trace==run["initial"]["trace"] and (not log["carried"] or
                 start==dict(old,input_hash=digest(g)) and not tickets),"Pre-term certificate mismatch")
        if log["stages"] and log["stages"][0]["status"]=="OPTIMAL":
            require(log["stages"][0]["value"]==-len(tickets),"Different reserve result")
        before=measure(g,a)
        pairing=comparison(prior,a,measure(d,prior),before)
        require(not pairing["lost"] and not pairing["mandatory_losses"],"A pre-term guarantee was lost")
        extra=dict(trace,prior_only=log["carried"],condition=arm,moves=trace["incumbent_moves"],
                   peak_guard=pairing["no_loss_guard"],both_primary_improved=pairing["both_primary_improved"],
                   paired_hash=digest(pairing),preferred_delta=a["first_choices"]-prior["first_choices"],
                   groups_hash=digest(a["groups"]),normal_qualified=w["summary"]["threshold_met"])
        r=line(g,w,ID+"-"+arm,path,loads=before,extra=extra)
        if log["carried"]:
            r.update(status="carried_prior",blocker="full_branch_failed_or_inconclusive")
        yield r,dict(paired=pairing,audit=a,change=None)
        for name,initial in events.items():
            reference,details=previous[name]
            record=run["events"][name]
            result=record["answer"]
            seal,e=incident(g,start,old,f["variant"],initial)
            require(seal==record["seal"],"Different demand or budget")
            q=result["record"]
            y=q["log"]
            limits=_limits(e)
            x=impact(g,start,e)
            live=x["changed"]
            fm=freeze(live,variant=f["variant"])
            require(reference["N"]==fm["N"] and y["workers"]==fm["limits"]["workers"] and
                y["memory_mib"]==fm["limits"]["memory_mib"] and y["seconds"]<=limits["recovery_seconds"]
                and not x["affected"] and len(x["entrants"])==reference["coverage"]["new_N"] and
                result["elapsed"]+1e-5>=y["runtime_s"]+q["audit_s"] and result["detected"]>=0,
                "Wrong response roster or limits")
            plan,a2=replay(live,fm,q,affected=x["affected"])
            direct=fits(g,e["new_students"],tickets)
            if direct:
                require(y["mode"]=="assign_slots" and result["detected"]<=y["runtime_s"] and
                        plan==activate(start,e["new_students"],tickets,live),"Slot assignment changed")
            else:
                require(y["mode"]=="physical" and y["entrant_target"]==len(x["entrants"]) and
                        y["retain_incumbents"] and y["package_matching"] and y["change_ceiling"]==seal["max_edits"] and
                        y["runtime_s"]+q["audit_s"]+result["detected"]<=result["elapsed"]+1e-5,"Changed fallback")
            bundle=dict(audit=a2,summary=q["summary"],solver={**y,"plan":plan})
            c=changes(x,e,bundle,before,limits,result["elapsed"])
            require(digest(c)==result["change_hash"],"Response report changed")
            nc=c.get("new_K")
            gate=at_least(nc,c["new_N"]) if nc is not None else None
            edit=c.get("changed_sections")
            strict=bool(w["summary"]["threshold_met"] and c["combined_threshold"] and
                        gate and edit is not None and edit<=seal["max_edits"])
            other={arm:controls[name,arm]["coverage"]["joint_plus_entry"] for arm in ("release","floor")}
            fields=dict(condition=arm,direct_dispatch=direct,entry_threshold=gate,joint_plus_entry=strict,
                        edit_limit=seal["max_edits"],original_K=reference["K"],
                        original_new_K=reference["coverage"]["new_K"],
                        original_joint_plus_entry=reference["coverage"]["joint_plus_entry"],
                        normal_qualified=w["summary"]["threshold_met"],controls=other,
                        prior_only=log["carried"],H=trace["H"],certified=trace["certified"])
            fields.update({k:c.get(k) for k in ("incumbent_N","incumbent_K","new_K","new_N","recovery_s",
                    "combined_threshold","within_deadline","within_change_limit","previously_unaffected_students_changed",
                    "previously_unaffected_instructors_changed")})
            loads=paired=None
            if a2 and a2["valid"]:
                require(not c["newly_unserved"],"A protected student was dropped")
                if direct:
                    require(a2["N"]==a2["K"] and not edit and not c["reallocated_ids"] and
                            not c["instructors_changed"],"Standby promise did not hold")
                loads=measure(live,a2)
                ref=details["audit"]
                base=impact(d,old,dict(initial,original_hash=digest(old)))["changed"]
                require(base["students"]==live["students"],"Membership changed")
                paired=comparison(ref,a2,measure(base,ref),loads)
                fields.update(lost_from_reference=len(paired["lost"]),required_losses=len(paired["mandatory_losses"]),
                         preferred_delta=a2["first_choices"]-ref["first_choices"],both_primary_improved=paired["both_primary_improved"],
                         paired_hash=digest(paired),groups_hash=digest(a2["groups"]))
            r=line(live,q,ID+"-"+arm,path,loads=loads,changes=c,extra=fields)
            if not strict:
                if r["status"]=="observed_only":
                    r.update(status="diagnostic_gap")
                reason=("normal_failed" if not fields["normal_qualified"] else "no_valid_plan" if not loads
                        else "time_or_memory" if not c["within_deadline"] else "edit_limit" if edit>seal["max_edits"]
                        else "recovery_or_service")
                r.update(blocker=reason)
            yield r,dict(audit=a2,paired=paired,change=c)


def fetch(key):
    z=read(DEST/(key+".json"))
    require(z["digest"]==digest([z["data"],z["rows"]]) and len(z["rows"])==len(ARMS)*(1+len(EVENTS)) and
            all(r["school_id"]==key and r["evidence_type"]=="synthetic" and r["pass_95"] is None
                for r in z["rows"]),"Damaged advance study archive")
    return z


def progress_rows():
    for key in schools():
        if (DEST/(key+".json")).exists():
            yield from fetch(key)["rows"]


def verify(key,out=None):
    data=collect(key,out) if out else fetch(key)["data"]
    items=list(assess(key,data))
    rows=[r for r,v in items]
    if out:
        save_once(DEST/(key+".json"),dict(data=data,rows=rows,digest=digest([data,rows])))
    else:
        require(fetch(key)["rows"]==rows,"Generated outcomes differ from known certificate")
    return items


def report(dest):
    lead=["学校","试验"]
    normal=[lead+["N","原 K","新 K","沿用原课表","拟应对人数","保证人数","原开班","新开班","新增授权班",
         "新增组件席","其中空余","新增空班","全保障至少新增班","全保障至少新增席","新增授课分钟","改班数",
         "原学生换包","首选变化","学生 P95","教师 P95","硬违规","求解秒","求解状态","输入哈希"]]
    outcomes=[lead+["强度","原 K","K","N","已有完整","已有 N","新增 K","新增 N","预排直接接纳","原严格",
              "原表仅放余座严格","原表增容严格","新联合","新严格","改班","改班上限","恢复秒","原完整失配",
              "原无关学生波及","原无关教师波及","硬违规","求解状态","未过原因","输入哈希"]]
    groups=[lead+["事件","维度","分组","完整","总数","达到 95%","原因"]]
    loads=[lead+["事件","与原对应方案相比失配","已获必修数下降","首选人次变化","无退化保护","双方 P95 改善",
                 "角色","指标","共同人数","原均值","新均值","原 P95","新 P95","差值中位数","恶化人数","改善人数"]]
    details=[lead+["事件","班号","调整前","调整后"]]
    changes_by_staff=[lead+["事件","教师","分钟变化","峰值变化","不受欢迎时段变化","偏好损失","冲突"]]
    stats={(arm,name):Counter() for arm in ARMS for name in ("normal",*EVENTS)}
    for key in schools():
        for r,v in verify(key):
            c=r["coverage"]
            name=r["scenario_id"]
            arm=c["condition"]
            start=[key,arm]
            z=stats[arm,name]
            z.update(units=1,valid=r["hard_violations"]==0,carried=c["prior_only"],
                     normal=c["normal_qualified"] is True,arithmetic=c["threshold_met"] is True,
                     full_guarantee=c["certified"]==c["H"],optimal=c["solver"]=="OPTIMAL")
            take=lambda *fields:[c.get(k) for k in fields]
            if name=="normal":
                normal.append(start+[r["N"],c["original_K"],r["K"],*take("prior_only","H","certified",
                  "prior_open","open_count","new_sections","new_component_seats","vacant_on_new","empty_on_new",
                  "lower_classes","lower_seats","extra_teaching_minutes","edit_count","incumbent_moves","preferred_delta"),
                  r["student_load_p95"],r["instructor_load_p95"],r["hard_violations"],r["runtime_s"],
                  c["solver"],c["input_hash"]])
                z.update(new=c["new_sections"],vacant=c["empty_on_new"],minutes=c["extra_teaching_minutes"],
                         original=c["original_K"]*100>=r["N"]*95,met=c["normal_qualified"] is True)
            else:
                outcomes.append(start+[name,c["original_K"],r["K"],r["N"],*take("incumbent_K","incumbent_N","new_K",
                     "new_N","direct_dispatch","original_joint_plus_entry"),c["controls"]["release"],c["controls"]["floor"],
                     *take("combined_threshold","joint_plus_entry","changed_sections","edit_limit","recovery_s"),
                     r["newly_unserved"],*take("previously_unaffected_students_changed",
                     "previously_unaffected_instructors_changed"),r["hard_violations"],c["solver"],
                     None if c["joint_plus_entry"] else r["blocker"],c["input_hash"]])
                z.update(direct=c["direct_dispatch"],original=c["original_joint_plus_entry"],met=c["joint_plus_entry"],
                         joint=c["combined_threshold"],drops=c["original_joint_plus_entry"] and not c["joint_plus_entry"],
                         floor_drops=c["controls"]["floor"] and not c["joint_plus_entry"],
                         enrolled=c["new_N"],completed=c["new_K"] or 0,missing=c["new_K"] is None,
                         lost=r["newly_unserved"] or 0)
                for row in v["change"].get("edits",[]):
                    details.append(start+[name,row["section"],row["before"],row["after"]])
                for tid,x in v["change"].get("instructor_effects",{}).items():
                    changes_by_staff.append(start+[name,tid,*[x[k] for k in ("minutes","peak","unpopular",
                                                                      "preference_loss","conflicts")]])
            if v["paired"]:
                for group in v["audit"]["groups"]:
                    groups.append(start+[name,group["axis"]," · ".join(group["labels"]),group["K"],group["N"],
                                         group["threshold_met"],str(group["reasons"])])
                p=v["paired"]
                for role in ("student","instructor"):
                    for metric,summary in p[role]["paired"].items():
                        loads.append(start+[name,len(p["lost"]),len(p["mandatory_losses"]),c["preferred_delta"],
                              p["no_loss_guard"],p["both_primary_improved"],role,metric,p[role]["common"],
                              summary["before"]["mean"],summary["after"]["mean"],summary["before"]["p95"],
                              summary["after"]["p95"],summary["difference"]["median"],summary["worse"],summary["improved"]])
        print(key,flush=True)
    totals=[["试验","原事件","单元数","已核有效","沿用原表","保证 H","原目标达成","现目标达成","退化例",
             "相对增容退化例","直接安置","新增总人次","可核新增完整","未获得新增结果例","新开班次","其中空班",
             "新增授课分钟"]]
    for (arm,name),x in stats.items():
        totals.append([arm,name,*[x[k] for k in ("units","valid","carried","full_guarantee","original","met")],
            *([None]*6 if name=="normal" else [x[k] for k in ("drops","floor_drops","direct","enrolled","completed","missing")]),
            *([x[k] for k in ("new","vacant","minutes")] if name=="normal" else [None]*3)])
    notes=[["开学前确定的备用安排","说明"],
      ["证据","四方向共同课程网络。全部为合成回归，未取得真实授权、真实需求或留出学期。"],
      ["基线","原表为 readiness-v1。两种新安排都保留原既有完整者和逐项必修下限。"],
      ["方案","rotations 使用原场地与原教师组合、原班额和同校日历模板调整时段。standby 另授权备用班。"],
      ["保护","按原定重档比例设 H。要求同一常态表在新增者任意分流下提供共同核心与选修席位。备用承诺不计入 N。"],
      ["恢复","够用时按预核验组合直接安置全体新增者，否则进行一次整体重排，不按事后结果挑解。"],
      ["门槛","常态为同一学校每人完整率至少 95%。突发再要求限时、受损、无额外失配、原改班上限和新增人数过线。"],
      ["资源","新开班即使空置也计入开班成本。授课分钟含共同教学，不等于教师总工作量。"],
      ["配对","常态比较原预置表，事件比较同一名册的原预置恢复表。分别统计共同完整学生和共同授课教师。"],
      ["空白","不适用或未核实。可核新增完整只对有候选结果的记录相加，缺失事件不能记为通过。"]]
    export_book(dest,{"说明":notes,"汇总":totals,"常态与成本":normal,"事件":outcomes,"分组":groups,
                      "师生负荷":loads,"班次调整":details,"教师变化":changes_by_staff})
    print(totals)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=["run","release","verify","report"])
    cli.add_argument("--out",type=Path)
    cli.add_argument("--parts",type=int,default=1)
    cli.add_argument("--partition",type=int,default=0)
    args=cli.parse_args()
    if args.action=="report":
        report(args.out or Path("output/research/standby.xlsx"))
    else:
        if not 0<=args.partition<args.parts or args.action!="verify" and not args.out:
            cli.error("Specify partition and output directory")
        for i,key in enumerate(schools()):
            if i%args.parts==args.partition:
                if args.action=="run":
                    run(key,args.out)
                else:
                    items=verify(key,args.out if args.action=="release" else None)
                    print(key,[z["coverage"].get("joint_plus_entry",z["K"]) for z,_ in items],flush=True)
