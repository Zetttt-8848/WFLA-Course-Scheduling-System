"""Cost and replay a callable teaching reserve. Shadow resources remain allocated."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
from time import monotonic

from . import reserve as parent
from .archive import require
from .callable import (ID,DESIGN,room_bound,authorize_rooms,minimize_idle,certify_idle,
                       dispatch,charge,check_authority)
from .intake import context
from .readiness import EVENTS,schools
from .run import save_once
from .standby import certify,ceiling,fits
from ..campus.disrupt import impact
from ..campus.metrics import measure,comparison
from ..campus.protocol import digest,freeze,at_least
from ..campus.runner import environment,read,peak_mib,signpost
from ..campus.recovery import changes,_limits
from ..campus.witness import replay,compact,line
from ..reports import export_book

DEST=Path(__file__).parent/"evidence"/ID


def source(key):
    """Only consume the existing timetable and guarantees before arrivals."""
    fixed,d,m,original,prior,menu=parent.proposals(key)
    g,f=menu["standby"]
    data=parent.fetch(key)
    previous=data["data"]["runs"]["standby"]["initial"]
    w=previous["record"]
    plan,a=replay(g,f,w)
    tickets=w["log"]["tickets"]
    require(fixed==data["data"]["meta"]["fixed"] and
            certify(g,original,plan,tickets)==previous["trace"],"Parent normal plan mismatch")
    return g,f,original,previous,plan,a


def register(doc,manifest,old,prior):
    t=monotonic()
    bound=room_bound(doc)
    expand=prior["trace"]["certified"]<ceiling(doc) and bound["excluded"]
    new=authorize_rooms(doc) if expand else doc
    if expand:
        check_authority(doc,new)
    f=freeze(new,variant=manifest["variant"])
    require(f["demand_hash"]==manifest["demand_hash"] and new["students"]==doc["students"],
            "Demand drift")
    fixed=dict(design=digest(DESIGN),source=digest(prior),original=digest(old),room_change=expand,
               original_bound=bound,revised_bound=room_bound(new),manifest=digest(f))
    return fixed,new,f,monotonic()-t


def paid(g,f,old,previous,fixed,extra):
    require(fixed["room_change"]==(extra is not None),"Wrong activation authority")
    w=(extra or previous)["record"]
    require(all(w["log"][k]==v for k,v in f["limits"].items()) and
            w["log"]["mode"]=="prospective","Different reserve budget")
    full,a=replay(g,f,w)
    tickets=w["log"]["tickets"]
    summary=certify(g,old,full,tickets)
    require(summary==(extra or previous)["trace"],"Invalid active lease")
    return full,a,tickets


def normal(g,f,old,full,tickets,setup_s,base_s):
    stamp=datetime.now(timezone.utc).isoformat()
    t=monotonic()
    decision=minimize_idle(g,old,full,tickets)
    cold,a=certify_idle(g,old,full,tickets,decision)
    elapsed=base_s+setup_s+monotonic()-t
    raw=dict(mode="reserve_masks",status="EXHAUSTIVE",seed=f["seed"],**f["limits"],
             candidate_s=elapsed,runtime_s=elapsed,stages=[],peak_mib=peak_mib(),plan=cold,
             setup_s=setup_s,extra_s=base_s,mask_s=elapsed-base_s-setup_s,decision=decision)
    t=monotonic()
    b,result=signpost(g,f,raw)
    require(b["outcomes"]==a["outcomes"],"Different enrolments during activation audit")
    return compact(dict(manifest=f,solver=raw,audit=b,summary=result,started_utc=stamp,audit_s=monotonic()-t))


def run(key,root):
    root=Path(root)/key
    doc,m,old,prior,_,_=source(key)
    env=environment()
    require(env["commit"] and env["dirty"] is False,"Need an isolated source tree")
    fixed,g,f,setup=register(doc,m,old,prior)
    path=root/"registration.json"
    if not path.exists():
        save_once(path,dict(fixed=fixed,environment=env,setup_s=setup))
    recorded=read(path)
    require(recorded["fixed"]==fixed and recorded["environment"]==env,"Registration has changed")
    extra=None
    if fixed["room_change"]:
        path=root/"lease.json"
        if not path.exists():
            save_once(path,parent.normal(g,f,old))
        extra=read(path)
    full,a,tickets=paid(g,f,old,prior,fixed,extra)
    init=root/"normal.json"
    if not init.exists():
        save_once(init,normal(g,f,old,full,tickets,recorded["setup_s"],
                              extra["record"]["log"]["runtime_s"] if extra else 0))
    w=read(init)
    cold,a=replay(g,f,w)
    require(cold==certify_idle(g,old,full,tickets,w["log"]["decision"])[0],"Cold plan changed")
    print(key,"shared" if extra else "original",len(tickets),w["log"]["decision"]["minutes"],flush=True)
    # Only now open the archived event file.
    _,_,_,baseline,_,events=context(key)
    require(baseline==old,"Different baseline")
    for name,e in events.items():
        dest=root/name
        seal,bound=parent.incident(g,cold,old,f["variant"],e)
        save_once(dest/"registration.json",seal)
        path=dest/"response.json"
        if not path.exists():
            save_once(path,parent.respond(g,cold,tickets,bound,f["variant"],seal["max_edits"],
                                          reactivate_from=full))
        saved=read(path)
        print(key,name,saved["record"]["summary"]["K"],round(saved["elapsed"],3),flush=True)


def collect(key,out):
    root=Path(out)/key
    reg=read(root/"registration.json")
    return dict(meta=reg,lease=read(root/"lease.json") if reg["fixed"]["room_change"] else None,
                normal=read(root/"normal.json"),events={name:dict(seal=read(root/name/"registration.json"),
                    answer=read(root/name/"response.json")) for name in EVENTS})


def outcome(doc,a,g,b):
    before,after=measure(doc,a),measure(g,b)
    p=comparison(a,b,before,after)
    diff=dict(lost=len(p["lost"]),required_losses=len(p["mandatory_losses"]),
              preferred_delta=b["first_choices"]-a["first_choices"],
              both_primary_improved=p["both_primary_improved"],peak_guard=p["no_loss_guard"],
              paired_hash=digest(p))
    for k in ("instructor","student"):
        peak=p[k]["paired"]["peak"]
        diff[k+"_worse"]=peak["worse"]
        diff[k+"_better"]=peak["improved"]
        diff[k+"_was"]=before[k]["all"]["peak"]["p95"]
        diff[k+"_now"]=after[k]["all"]["peak"]["p95"]
    return diff,p,after


def room_trace(g,full,decision):
    by={s["id"]:s for s in g["sections"]}
    options={sid:next(o for o in by[sid]["options"] if o["id"]==oid) for sid,oid in full["open"].items()}
    pooled=sorted(sid for sid,o in options.items() if o["id"].startswith("pool-"))
    idle=decision["idle"]
    mins=charge(g,full)
    leases={sid:dict(room=options[sid]["room"],pattern=options[sid]["pattern"],
           teachers=options[sid]["teachers"],minutes=mins[sid],seats=options[sid]["capacity"],
           pooled=sid in pooled) for sid in idle}
    return dict(pooled=pooled,held=leases,held_seats=sum(x["seats"] for x in leases.values()),
                held_instructors=len({t for x in leases.values() for t in x["teachers"]}),
                held_rooms=len({x["room"] for x in leases.values()}),active_minutes=sum(mins.values()))


def assess(key,data):
    doc,m,old,prior,base_plan,base_a=source(key)
    fixed,g,f,_=register(doc,m,old,prior)
    env=data["meta"]["environment"]
    require(fixed==data["meta"]["fixed"] and env["commit"] and env["dirty"] is False and
            set(data["events"])==set(EVENTS),"Wrong activation experiment")
    full,active,tickets=paid(g,f,old,prior,fixed,data["lease"])
    w=data["normal"]
    log=w["log"]
    decision=minimize_idle(g,old,full,tickets)
    cold,a=certify_idle(g,old,full,tickets,decision)
    expected_base_s=data["lease"]["record"]["log"]["runtime_s"] if data["lease"] else 0
    require(log["decision"]==decision and log["mode"]=="reserve_masks" and
            all(log[k]==v for k,v in f["limits"].items()) and log["setup_s"]==data["meta"]["setup_s"]>=0
            and log["extra_s"]==expected_base_s and log["mask_s"]>=0 and
            abs(log["setup_s"]+log["extra_s"]+log["mask_s"]-log["runtime_s"])<1e-6 and
            log["candidate_s"]==log["runtime_s"],"Changed cold-start decision or preparation clock")
    plan,a0=replay(g,f,w)
    require(plan==cold and a["outcomes"]==a0["outcomes"],"Unexpected posted plan")
    vs_base,p,loads=outcome(doc,base_a,g,a)
    vs_full,shadow,_=outcome(g,active,g,a)
    require(not vs_full["lost"] and not vs_full["required_losses"] and not vs_full["preferred_delta"],
            "Cold demand changed")
    held=room_trace(g,full,decision)
    extra=dict(H=ceiling(g),certified=len(tickets),room_change=fixed["room_change"],
               qualified=w["summary"]["threshold_met"],prior_s=prior["record"]["log"]["runtime_s"],
               authority_hash=digest(fixed),lease_status=(data["lease"] or prior)["record"]["log"]["status"])
    coverage=dict(extra,eligible=len(decision["eligible"]),inactive=len(decision["idle"]),
                  deferred=decision["minutes"],parent_minutes=sum(charge(doc,base_plan).values()),
                  staffed_minutes=sum(charge(g,plan).values()),parent_K=base_a["K"],**vs_base,
                  pooled_count=len(held["pooled"]),**{k:v for k,v in held.items() if k!="held"},
                  groups_hash=digest(a["groups"]),vs_active=vs_full)
    path=f"university/trials/evidence/{ID}/{key}.json"
    r=line(g,w,ID,path,loads=loads,extra=coverage)
    if len(tickets)<ceiling(g):
        r["blocker"]="full_buffer_not_secured"
    yield r,dict(assessment=a,baseline=p,active=shadow,held=held["held"],decision=decision,
                 bounds={"original":room_bound(parent.generate(key)),"parent":fixed["original_bound"],
                         "call":fixed["revised_bound"]})
    packet=parent.fetch(key)
    comparison_rows={z["scenario_id"]:z for z in packet["rows"] if z["coverage"]["condition"]=="standby"}
    initial,raw,_,previous,_,events=context(key)
    require(previous==old,"Different source timetable")
    for name,e0 in events.items():
        seal,e=parent.incident(g,plan,old,f["variant"],e0)
        row=data["events"][name]
        result=row["answer"]
        require(seal==row["seal"] and result["detected"]>=0,"Demand shock differs")
        x=impact(g,plan,e)
        live=x["changed"]
        fm=freeze(live,variant=f["variant"])
        q=result["record"]
        y=q["log"]
        budget=_limits(e)
        require(not x["affected"] and y["seconds"]<=budget["recovery_seconds"] and
                all(y[k]==fm["limits"][k] for k in ("memory_mib","workers")) and
                result["elapsed"]+1e-5>=y["runtime_s"]+q["audit_s"],"Shock scope or time discrepancy")
        new,after=replay(live,fm,q)
        direct=fits(g,e["new_students"],tickets)
        if direct:
            expect=dispatch(plan,full,e["new_students"],tickets,live)
            require(y["mode"]=="activate_slots" and new==expect and result["detected"]<=y["runtime_s"] and
                    y["activated"]==sorted(set(new["open"])-set(plan["open"])),"Wrong activation")
        else:
            require(y["mode"]=="physical" and y["entrant_target"]==len(x["entrants"]) and y["retain_incumbents"]
                    and y["package_matching"] and y["change_ceiling"]==seal["max_edits"] and
                    result["elapsed"]+1e-5>=result["detected"]+y["runtime_s"]+q["audit_s"],"Fallback drift")
        b=dict(audit=after,solver=dict(y,plan=new),summary=q["summary"])
        c=changes(x,e,b,loads,budget,result["elapsed"])
        require(digest(c)==result["change_hash"],"Modified recovery assessment")
        ref=comparison_rows[name]
        prior_event=packet["data"]["runs"]["standby"]["events"][name]["answer"]["record"]
        _,parent_event=parent.incident(doc,base_plan,old,m["variant"],e0)
        base_doc=impact(doc,base_plan,parent_event)["changed"]
        _,ref_a=replay(base_doc,freeze(base_doc,variant=m["variant"]),prior_event)
        original=next(z for z in initial["rows"] if z["scenario_id"]==name)
        require(live["students"]==base_doc["students"] and ref["N"]==original["N"]==fm["N"]
                and ref_a["valid"] and ref_a["K"]==ref["K"],"Different subjects across trials")
        entry=at_least(c["new_K"],c["new_N"]) if c.get("new_K") is not None else None
        strict=bool(extra["qualified"] and c["combined_threshold"] and entry
                    and c["changed_sections"]<=seal["max_edits"])
        bounds={k:room_bound(v,e["new_students"]) for k,v in
                (("original",raw),("parent",doc),("call",g))}
        fields=dict(extra,entry_threshold=entry,strict=strict,direct=direct,max_edits=seal["max_edits"],
              original_K=original["K"],original_strict=original["coverage"]["joint_plus_entry"],
              parent_K=ref["K"],parent_new=ref["coverage"]["new_K"],
              parent_strict=ref["coverage"]["joint_plus_entry"],parent_recovery_s=ref["coverage"]["recovery_s"],
              parent_edits=ref["coverage"]["changed_sections"],parent_bound_excludes=bounds["parent"]["excluded"],
              bound_hash=digest(bounds),activated=y.get("activated"))
        fields.update({k:c.get(k) for k in ("incumbent_N","incumbent_K","new_K","new_N","recovery_s",
                       "combined_threshold","within_deadline","within_change_limit",
                       "previously_unaffected_students_changed","previously_unaffected_instructors_changed")})
        ll=paired=mask=None
        if after and after["valid"]:
            require(not c["newly_unserved"],"Protected students dropped")
            vs_parent,paired,ll=outcome(base_doc,ref_a,live,after)
            fields.update(vs_parent,staffed_minutes=sum(charge(live,new).values()),
                          groups_hash=digest(after["groups"]))
            if direct:
                require(after["K"]==after["N"] and not c["reallocated_ids"] and
                        c["changed_sections"]==len(y["activated"])<=seal["max_edits"],
                        "Unfulfilled cold start promise")
                active_plan=dispatch(full,full,e["new_students"],tickets,live)
                full_a=signpost(live,fm,dict(y,plan=active_plan))[0]
                require(full_a["valid"] and full_a["outcomes"]==after["outcomes"],
                        "Shadow dispatch did not use the same seats")
                diff,mask,_=outcome(live,full_a,live,after)
                fields.update(vs_active=diff,active_minutes=sum(charge(live,active_plan).values()))
        r=line(live,q,ID,path,changes=c,loads=ll,extra=fields)
        if not strict:
            r["blocker"]=("preparation_budget" if not extra["qualified"] else "no_valid_plan" if not ll
                          else "recovery_deadline" if not c["within_deadline"] else "activation_limit"
                          if c["changed_sections"]>seal["max_edits"] else "service_deficit")
        yield r,dict(assessment=after,baseline=paired,active=mask,change=c,bounds=bounds)


def fetch(key):
    packet=read(DEST/(key+".json"))
    require(digest([packet["data"],packet["rows"]])==packet["hash"] and
            [r["scenario_id"] for r in packet["rows"]]==["normal",*EVENTS] and all(
            r["school_id"]==key and r["evidence_type"]=="synthetic" and r["pass_95"] is None
            for r in packet["rows"]),"Unrecognized call-up record")
    return packet


def progress_rows():
    for key in schools():
        if (DEST/(key+".json")).exists():
            yield from fetch(key)["rows"]


def verify(key,root=None):
    data=collect(key,root) if root else fetch(key)["data"]
    items=list(assess(key,data))
    rows=[r for r,v in items]
    if root:
        save_once(DEST/(key+".json"),dict(data=data,rows=rows,hash=digest([data,rows])))
    else:
        require(rows==fetch(key)["rows"],"Reconstruction differs")
    return items


def report(dest):
    lead=["学校","场景"]
    summary=[["学校","许可调室","用到调室","基线 K","当前 K","N","保证","目标 H","可延后班","已延后班",
              "保留教室","保留教师","保留组件席","原授课分","全启用分","现授课分","延后分钟","原求解秒",
              "本次秒","硬违规","准备达标","全开时学生 P95","现学生 P95","全开时教师 P95","现教师 P95","原始输入"]]
    events=[lead+["原表 K","备用 K","本轮 K","N","既有 K","既有 N","前新增 K","新增 K","新增 N",
              "原表严格","备用严格","本轮严格","已延后班直接接纳","备用秒","本轮秒","原备用改班","改班","上限",
              "原有失配","无关学生受扰","无关教师受扰","全开授课分","实际启用分","硬违规","限制","输入哈希"]]
    bounds=[lead+["菜单","全方向最少讲课班","本次最少讲课班","物理上界","新增目标","新增上界","可排除目标",
                  "教室","分室上界","可并存模式","重叠模式及日期"]]
    resource=[["学校","暂缓班","原房间","时段","保留教师","保留组件席","授课分钟","调室权限"]]
    effects=[lead+["相对方案","角色","指标","配对人数","原均值","新均值","原 P95","新 P95","中位变化",
                   "更好人数","更差人数","峰值保护","双方主指标改善"]]
    groups=[lead+["维度","组","K","N","达标","原因"]]
    activation=[lead+["上界人数","状态数","本档最多改班","原上限","实际启用","需额外排课","保留原席"]]
    instructors=[lead+["教师","分钟变化","峰值变化","不受欢迎时段变化","偏好损失","新增冲突"]]
    table=Counter()
    for key in schools():
        items=verify(key)
        limits=items[0][1]["decision"]["budgets"]
        for r,v in items:
            c=r["coverage"]
            n=r["scenario_id"]
            k=[key,n]
            if n=="normal":
                shadow=c["vs_active"]
                summary.append([key,c["room_change"],c["pooled_count"],c["parent_K"],r["K"],r["N"],
                    c["certified"],c["H"],c["eligible"],c["inactive"],c["held_rooms"],c["held_instructors"],
                    c["held_seats"],c["parent_minutes"],c["active_minutes"],c["staffed_minutes"],c["deferred"],
                    c["prior_s"],r["runtime_s"],r["hard_violations"],c["qualified"],shadow["student_was"],
                    r["student_load_p95"],shadow["instructor_was"],r["instructor_load_p95"],c["input_hash"]])
                for sid,item in v["held"].items():
                    resource.append([key,sid,item["room"],item["pattern"]," / ".join(item["teachers"]),
                                     item["seats"],item["minutes"],item["pooled"]])
                table.update(schools=1,shift=c["room_change"],buffer=c["certified"]==c["H"],inactive=c["inactive"],
                             minutes=c["deferred"],qualified=c["qualified"])
            else:
                lim=limits[n.split(".")[1]]
                events.append(k+[c["original_K"],c["parent_K"],r["K"],r["N"],c["incumbent_K"],c["incumbent_N"],
                   c["parent_new"],c["new_K"],c["new_N"],c["original_strict"],c["parent_strict"],c["strict"],
                   c["direct"],c["parent_recovery_s"],c["recovery_s"],c["parent_edits"],c["changed_sections"],
                   c["max_edits"],r["newly_unserved"],c["previously_unaffected_students_changed"],
                   c["previously_unaffected_instructors_changed"],c.get("active_minutes"),c.get("staffed_minutes"),
                   r["hard_violations"],r["blocker"] if not c["strict"] else None,c["input_hash"]])
                activation.append(k+[lim["count"],lim["states"],lim["maximum"],lim["limit"],
                   " / ".join(c["activated"]) if c["direct"] else None,not c["direct"],
                   r["newly_unserved"]==0 if r["newly_unserved"] is not None else None])
                for tid,x in v["change"].get("instructor_effects",{}).items():
                    instructors.append(k+[tid,*[x[p] for p in ("minutes","peak","unpopular","preference_loss","conflicts")]])
                table.update(cases=1,direct=c["direct"],strict=c["strict"],admitted=c["new_K"] or 0,
                             incoming=c["new_N"],missing=c["new_K"] is None)
            for which,b in v["bounds"].items():
                for room,z in b["rooms"].items():
                    counts=[b["min_lectures"],None] if n=="normal" else [None,b["min_lectures"]]
                    bounds.append(k+[which,*counts,b["max_lectures"],b["entry_target"],b["new_upper"],b["excluded"],
                        room,z["limit"]," / ".join(z["independent"])," | ".join(" ".join(q) for q in z["overlaps"])])
            if v["assessment"] and v["assessment"]["valid"]:
                for gr in v["assessment"]["groups"]:
                    groups.append(k+[gr["axis"]," / ".join(gr["labels"]),gr["K"],gr["N"],
                                     gr["threshold_met"],str(gr["reasons"])])
            for name in ("baseline","active"):
                p=v[name]
                if p is not None:
                    for role in ("student","instructor"):
                        for metric,rec in p[role]["paired"].items():
                            effects.append(k+[name,role,metric,p[role]["common"],rec["before"]["mean"],
                               rec["after"]["mean"],rec["before"]["p95"],rec["after"]["p95"],
                               rec["difference"]["median"],rec["improved"],rec["worse"],p["no_loss_guard"],
                               p["both_primary_improved"]])
        print(key,flush=True)
    notes=[["延后启用实验","读表说明"],
           ["性质","全部为开发用合成回归。未验证真实学校的需求、使用权限、教师或正式留出学期。"],
           ["原表","readiness-v1。备用表为 advance-sections-v1 的 standby。两份原有结果均保留。"],
           ["时限","已存的备用方案作为输入，历史准备耗时单列。本次计入追加计算，事件时间包括检测、核验与修改评估。"],
           ["保留","只延后空班。房间、时段和教师仍须保留。延后分钟按教师课堂时间计，不能折算为薪酬或释放资源。"],
           ["改班","暂缓班的首次启用也算一次改班。按现有和历史较小分母计算各档上限。"],
           ["上界","original 为早期菜单，parent 为原备用权限，call 为本轮。室间未扣共享人员，给出必要条件。"],
           ["界限","常态检验同一方案对任意方向同时承诺 H，事件只检验本次组合的至少 95% 新增者。空白表示不适用或无可用名额组合。"],
           ["严格","限时、常态及突发全体门槛、硬违规、受损组、未受损者保护、改班上限以及新增者门槛同时满足。"],
           ["师生","baseline 对照各校原备用表，active 对照本轮同一时段和人员全开班。只比较共同完整学生和共同授课教师。"]]
    export_book(dest,{"说明":notes,"常态成本":summary,"冲击与恢复":events,"暂缓班":resource,"激活上限":activation,
                      "教室证明":bounds,"分组":groups,"负荷对照":effects,"教师变化":instructors})
    print(dict(table))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=["run","release","verify","report"])
    cli.add_argument("--out",type=Path)
    cli.add_argument("--parts",type=int,default=1)
    cli.add_argument("--partition",type=int,default=0)
    args=cli.parse_args()
    if args.action=="report":
        report(args.out or Path("output/research/callup.xlsx"))
    else:
        if not 0<=args.partition<args.parts or args.action!="verify" and not args.out:
            cli.error("Specify partition and output directory")
        for j,key in enumerate(schools()):
            if j%args.parts==args.partition:
                if args.action=="run":
                    run(key,args.out)
                else:
                    items=verify(key,args.out if args.action=="release" else None)
                    print(key,[r["coverage"].get("strict",r["K"]) for r,v in items],flush=True)
