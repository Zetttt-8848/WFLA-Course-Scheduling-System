"""A prospectively defined follow-up on a fixed development cohort."""
from __future__ import annotations
from pathlib import Path
import argparse
from .run import ROOT,EVIDENCE,review,require,save_once,_illinois_names
from ..campus.runner import read,save,environment,execute
from ..campus.protocol import digest
from ..campus.metrics import measure,comparison
from ..campus.witness import replay,compact,line
from ..reports import export_book

DESIGN=read(ROOT/"continuity.json")
ID=DESIGN["id"]
REDESIGN=read(ROOT/"matched.json")
STRICT=read(ROOT/"mandatory.json")


def inputs(name,matched=False,strict=False):
    require(DESIGN["scenarios"]==_illinois_names() and name in DESIGN["scenarios"],"Wrong study")
    original=read(EVIDENCE/(DESIGN["school_id"]+"-"+name+".json"))
    obj=original["experiment"]
    require(obj["id"]==DESIGN["source"] and obj["name"]==name and
            original["checksum"]==digest([obj,original["rows"]]),"Reference changed")
    pairs=list(review(obj))
    require([r for r,x in pairs]==original["rows"],"Mismatch in reference row")
    ref,free=(x for r,x in pairs)
    protected=sorted(k for k,o in ref["audit"]["outcomes"].items() if o["complete"])
    require(ref["audit"]["valid"] and free["audit"]["valid"] and
            ref["manifest"]["variant"]==DESIGN["variant"],"Invalid comparison input")
    seal=dict(study=ID,scenario=name,source_hash=original["checksum"],
              manifest_hash=digest(ref["manifest"]),design_hash=digest(DESIGN),
              baseline_hash=digest(ref["plan"]),protected_hash=digest(protected),protected=len(protected))
    if matched or strict:
        require(REDESIGN["original_design"]==ID,"Incompatible study")
        seal.update(study=REDESIGN["id"],redesign_hash=digest(REDESIGN))
    if strict:
        from ..campus.retention import guaranteed
        require(STRICT["prior"]==REDESIGN["id"],"Wrong continuation design")
        seal.update(study=STRICT["id"],guard_design=digest(STRICT),
                    floors_hash=digest(guaranteed(ref["doc"],ref["plan"])))
    return ref,free,protected,seal


def run(name,folder,matched=False,strict=False):
    ref,free,protected,seal=inputs(name,matched,strict)
    env=environment()
    require(env["commit"] and env["dirty"] is False,"Use a clean checkout")
    root=Path(folder)/name
    save_once(root/"manifest.json",dict(environment=env,registration=seal))
    for label,mode in DESIGN["arms"].items():
        target=root/(label+".json")
        if not target.exists():
            bundle=execute(ref["doc"],variant=DESIGN["variant"],manifest=ref["manifest"],mode=mode,
                           retain=True,before=ref["plan"],preserve=protected,weights=tuple(DESIGN["weights"]),
                           match_before=matched or strict,carry_mandatory=strict)
            save(target,compact(bundle))
        w=read(target)
        replay(ref["doc"],ref["manifest"],w)
        print(name,label,"initial",len(protected),"result K",w["summary"].get("K"),
              w["log"]["status"],w["log"].get("limit_reason",""),flush=True)


def assess(ref,free,protected,seal,label,w):
    m=ref["manifest"]
    d=ref["doc"]
    log=w["log"]
    strict=seal["study"]==STRICT["id"]
    require(log.get("package_matching",False)==(strict or seal["study"]==REDESIGN["id"]),"Wrong matching mode")
    require(("continuation" in log)==strict,"Missing mandatory protection")
    require(log["mode"]==DESIGN["arms"][label] and log["weights"]==DESIGN["weights"] and
            log.get("retain_incumbents") and log["scope"]=="restricted" and
            all(log[k]==v for k,v in m["limits"].items()),"Drift in method or budget")
    plan,a=replay(d,m,w)
    valid=bool(a and a["valid"])
    baseline=ref["plan"]
    details={}
    load=None
    values=dict(method=label,setting=seal["scenario"],protected=len(protected),reference=ref["audit"]["K"],
                free_K=free["audit"]["K"],free_lost=len(free["comparisons"]["published"]["lost"]),
                independent_upper=d["evidence"]["model_bounds"]["upper_bound_complete"])
    if valid:
        load=measure(d,a)
        require(all(a["outcomes"][uid]["complete"] for uid in protected),"Lost an incumbent")
        require(a["K"]<=values["independent_upper"],"Inconsistent component bound")
        for alternative,record in (("published",ref),("coverage",free)):
            details[alternative]=comparison(record["audit"],a,record["loads"],load)
        v=details["published"]
        require(not v["lost"],"Mismatched protection")
        changes=sum(baseline["open"].get(s)!=plan["open"].get(s)
                    for s in set(baseline["open"])|set(plan["open"]))
        assignments=sum(baseline["assignments"][u]!=plan["assignments"][u] for u in m["member_ids"])
        optima={r["name"]:r["value"] for r in log["stages"] if r["status"]=="OPTIMAL" and "value" in r}
        require(optima.get("student_changes",assignments)==assignments,"Matching cost is not attained")
        require(optima.get("section_changes",changes)==changes,"Section change count mismatch")
        values.update(lost=len(v["lost"]),newly_complete=a["K"]-len(protected),
                      section_changes=changes,assignment_changes=assignments,
                      mandatory_losses=len(v["mandatory_losses"]),no_loss_guard=v["no_loss_guard"],
                      both_primary_improved=v["both_primary_improved"],comparisons_digest=digest(details))
    if strict:
        from ..campus.retention import inspect,loss
        proof,existing,minima=inspect(d,baseline)
        require(proof==log["continuation"] and digest(minima)==seal["floors_hash"] and
                existing==set(protected),"Unverified request-level protection")
        values.update(upper_proof=proof,reference_mandatory=ref["audit"]["required_met"])
        if valid:
            require(not loss(d,baseline,plan) and not v["mandatory_losses"] and
                    a["required_met"]<=proof["mandatory_upper"] and a["K"]<=proof["K_upper"],
                    "Previously delivered requirement lost or inconsistent bound")
            if proof["zero_edit_optimum"]:
                require(plan==baseline and log.get("proof_type")=="seats_and_zero_edits" and
                        log["status"]=="OPTIMAL","Unverified stability certificate")
            values.update(current_mandatory=a["required_met"],lost_request_units=0,
                          identical_to_baseline=plan==baseline)
    path="university/hybrid/"+seal["study"]+"/"+seal["scenario"]+".json"
    r=line(d,w,seal["study"]+"-"+label,path,loads=load,extra=values)
    r["blocker"]="subset_only_hypothetical_rosters_and_supply"
    return r,details,a,load


def verify(name,source=None,matched=False,strict=False):
    args=inputs(name,matched,strict)
    seal=args[-1]
    dest=ROOT/seal["study"]
    if source:
        src=Path(source)/name
        packet=read(src/"manifest.json")
        packet["certificates"]={k:read(src/(k+".json")) for k in DESIGN["arms"]}
    else:
        archived=read(dest/(name+".json"))
        packet=archived["data"]
        require(archived["digest"]==digest(packet),"Broken archive")
    env=packet["environment"]
    require(env["commit"] and env["dirty"] is False and packet["registration"]==seal and
            set(packet["certificates"])==set(DESIGN["arms"]),"Unexpected run manifest")
    rows=[]
    for label in DESIGN["arms"]:
        result=assess(*args,label,packet["certificates"][label])
        rows.append(result[0])
        yield result
    if source:
        packet["rows"]=rows
        save_once(dest/(name+".json"),dict(data=packet,digest=digest(packet)))
    else:
        require(rows==packet["rows"],"Different certificate summaries")


def progress_rows():
    for study,name in ((s,n) for s in (ID,REDESIGN["id"],STRICT["id"]) for n in DESIGN["scenarios"]):
        f=ROOT/study/(name+".json")
        if not f.exists():
            continue
        item=read(f)
        require(item["digest"]==digest(item["data"]),"Invalid continuity file")
        require(item["data"]["registration"]["study"]==study,"Mixed repair versions")
        for r in item["data"]["rows"]:
            require(r["coverage"]["setting"]==name and r["pass_95"] is None and
                    r["evidence_type"]=="public_simulation","Inconsistent evidence")
            yield r


def report(path,matched=False,strict=False):
    cols=["情景","保护方案"]
    totals=[cols+["N","K","初始 K","自由 K","无保护下原完整者失配","保护下原完整者失配",
                  "新增完整","原必修数下降","变更班次","换班或换课人数","硬违规","无退化检查",
                  "双方峰值改善","求解秒","求解状态","样本阈值"]]
    groups=[cols+["维度","分组","K","N","组内算术线"]]
    pairs=[cols+["参照","对象","共同人数","指标","原均值","新均值","原 P95","新 P95",
                 "差值中位数","P90","P95","恶化人数","改善人数"]]
    ledger=[cols+["原必修获配","新必修获配","必修上界","丢失必修项","完整获配上界","零变更证明","与原表一致",
                  "必修瓶颈与最少缺额"]]
    for name in DESIGN["scenarios"]:
        for r,details,a,load in verify(name,matched=matched,strict=strict):
            v=r["coverage"]
            label=[name,v["method"]]
            if strict:
                q=v["upper_proof"]
                ledger.append(label+[v["reference_mandatory"],v.get("current_mandatory"),q["mandatory_upper"],
                  v.get("lost_request_units"),q["K_upper"],q["zero_edit_optimum"],v.get("identical_to_baseline"),
                  ", ".join(x["course"]+" "+str(x["mandatory_deficit"]) for x in q["cuts"])])
            totals.append(label+[r["N"],r["K"],v["reference"],v["free_K"],v["free_lost"],v.get("lost"),
                v.get("newly_complete"),v.get("mandatory_losses"),v.get("section_changes"),
                v.get("assignment_changes"),r["hard_violations"],v.get("no_loss_guard"),
                v.get("both_primary_improved"),r["runtime_s"],v["solver"],v["threshold_met"]])
            if load:
                for g in a["groups"]:
                    groups.append(label+[g["axis"]," · ".join(g["labels"]),g["K"],g["N"],g["threshold_met"]])
                for base,comp in details.items():
                    for role in ("student","instructor"):
                        cohort=comp[role]
                        for metric in ("peak","adjacent_high","longest_run","travel_minutes","unpopular"):
                            x=cohort["paired"][metric]
                            pairs.append(label+[base,role,cohort["common"],metric,x["before"]["mean"],
                                x["after"]["mean"],x["before"]["p95"],x["after"]["p95"],
                                *[x["difference"][k] for k in ("median","p90","p95")],x["worse"],x["improved"]])
    notes=[["Illinois · 公开课表局部仿真","说明"],["人群","按第三学期样表部分课号构建，未观测真实需求。"],
           ["初始","已归档 published 模式的同组请求。所有完整者受保护。"],
           ["自由","同组 coverage，无逐人保护。不同方案独立核验。"],
           ["变动","换班或换课按分配记录不同的人数计。原班改时另计班次。"],
           ["舒适","只统计共同人群的配对差。判断双方提升时另需全体指标与无退化保护。"]]
    sheets={"范围":notes,"对照":totals,"分组":groups,"负荷":pairs}
    if strict:
        sheets["必修保护"]=ledger
    export_book(path,sheets)
    print("Arms",len(totals)-1,"groups",len(groups)-1,"contrasts",len(pairs)-1)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("op",choices=("run","release","verify","report"))
    cli.add_argument("--out",type=Path)
    variant=cli.add_mutually_exclusive_group()
    variant.add_argument("--matched",action="store_true")
    variant.add_argument("--strict",action="store_true")
    args=cli.parse_args()
    if args.op=="report":
        name="illinois-matched.xlsx" if args.matched else "illinois-continuity.xlsx"
        if args.strict:
            name="illinois-requests.xlsx"
        report(args.out or Path("output/research")/name,args.matched,args.strict)
    else:
        if args.op!="verify" and not args.out:
            cli.error("Specify output folder")
        for name in DESIGN["scenarios"]:
            if args.op=="run":
                run(name,args.out,args.matched,args.strict)
            else:
                for r,_,_,_ in verify(name,args.out if args.op=="release" else None,args.matched,args.strict):
                    v=r["coverage"]
                    print(name,v["method"],r["K"],"lost",v.get("lost"),"changes",v.get("section_changes"))
