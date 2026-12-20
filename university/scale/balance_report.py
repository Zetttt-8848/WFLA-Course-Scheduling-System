"""Three-way verified comparisons of the same synthetic population. No solver on replay."""
from __future__ import annotations
import argparse
from collections import Counter
import csv
from pathlib import Path

from .audit import audit
from .balance import DESIGN,TARGET
from .intervene import check,decode,compare,released as release1
from .followup import inspect,released
from .model import schools,manifest
from .paired import loads,contrasts,fairness
from ..campus.protocol import digest
from ..reports import export_book


def across(key,arm,item,old,guard=False):
    x,d,ref,plan,a=inspect(key,arm,item,guard)
    reg=old["registration"]
    check(reg["manifest"]==manifest(d) and reg["reference_hash"]==digest(ref["witness"])
          and reg["control"]==d["counterfactual"],"Prior study does not have exactly the same input")
    record=old["result"]
    base=ref["witness"]["assignments"]
    v1=decode(d,base,record["certificate"])
    b=audit(d,v1)
    y=compare(d,ref,v1,b,record["log"],record["timing"])
    check(b["valid"] and digest(b)==record["audit_hash"] and digest(v1)==record["plan_hash"]
          and digest(y)==digest(record["summary"]),"Prior solution did not replay")
    metrics={}
    if a["valid"]:
        current=loads(d,plan)
        for name,doc,p in (("original",ref["input"],ref["witness"]),("redesign1",d,v1)):
            metrics[name]=contrasts(loads(doc,p),current)
        check(not metrics["original"]["student"]["lost"] and
              metrics["redesign1"]["student"]["paired"]+metrics["redesign1"]["student"]["gained"]==x["K"],
              "Mismatched student cohort")
        if guard:
            check(not metrics["redesign1"]["student"]["lost"] and
                  not metrics["redesign1"]["student"]["metrics"]["peak"]["increased"] and
                  not metrics["original"]["student"]["metrics"]["peak"]["increased"],
                  "Lost person or worsened peak")
    return x,y,a,b,ref["ledger"]["audit"],metrics


def tabulate(dest,guard=False):
    dest=Path(dest)
    dest.mkdir(exist_ok=True,parents=True)
    prefix=["学校","改时条件"]
    service=[prefix+["N","原 K","第一轮 K","第二轮 K","与第一轮差额","第二轮比例","整数门槛","合成过线",
               "真实通过","硬违规","原完整者失配","第一轮至第二轮失配","第一轮至第二轮新增","原首选",
               "第一轮首选","第二轮首选","第二轮替代","使用教师","使用教室","班数","额外实验室数","状态","求解状态",
               "优化秒","含复核总秒","峰值 MiB","运行版本","输入哈希"]]
    caps=[prefix+["N","K","理想实验席上界","有独立可行课包人数","整班上界","K 达到上界","方向可行人数",
                "剩余可用段","超标下界","实际超标","超标达到下界","原完整者超标","增室下界可达",
                "原学生P95","第一轮学生P95","第二轮学生P95","原教师P95","第一轮教师P95","第二轮教师P95"]]
    groups=[prefix+["原低覆盖组","第一轮低覆盖组","第二轮低覆盖组","第一轮至本轮转为过线","第一轮至本轮跌破线",
                  "无独立组合导致未达标的组","仍有组合但未过线的组","第一轮缺额得分","本轮交换前","本轮交换后",
                  "等价组交换数","本轮最差组","组内 K","组内 N","可行课包未分配"]]
    spread_keys=["mean","median","p90","p95","max"]
    measures=[prefix+["比较基准","身份","指标","原活跃","新活跃","共同","新活跃者","退出活跃","数值上升","数值下降"]+
              [s+" "+k for s in ("原活跃","新活跃","共同原","共同新","配对差值") for k in spread_keys]]
    totals={arm:Counter() for arm in DESIGN["arms"]}
    protections=[prefix+["原始 K","第一轮 K","保护后 K","无人员保护上界","保留第一轮完整者时上界",
                  "达到人员保护上界","保护导致上界下降","必需实验班","无需超标的人数","必然超标的原完整者",
                  "实际超过 150","第一轮后失配","共同学生恶化","共同教师恶化","首个目标状态","阶段数"]]
    groupcount=0
    stem="protected" if guard else "balanced"
    with (dest/(stem+"-groups.csv")).open("w",newline="",encoding="utf-8-sig") as f:
        writer=csv.writer(f)
        writer.writerow(prefix+["维度","分组","年级","N","原 K","第一轮 K","第二轮 K","新过线","原过线",
                      "第一轮过线","无先修","无兼容时段","有组合未分配","上界","上界不足"])
        for key in schools():
            past=release1(key)
            for arm,item in released(key,guard).items():
                x,y,a,b,start,metrics=across(key,arm,item,past[arm],guard)
                before=x["changes"]
                m=item["manifest"]
                r=item["result"]
                log=r["log"]
                pops=metrics.get("redesign1",{}).get("student",{})
                cols=[key,arm]
                t=totals[arm]
                t["units"]+=1
                service.append(cols+[x["N"],start["K"],y["K"],x["K"],x["K"]-y["K"] if a["valid"] else None,
                    x["K"]/x["N"] if a["valid"] else None,x["bounds"]["target"],x["threshold_met"],x["pass_95"],
                    x["hard_violations"],before.get("lost"),pops.get("lost"),pops.get("gained"),start["preferred"],
                    y["preferred"],x["preferred"],x["alternatives"],x["teachers"],x["rooms"],x["sections"],
                    before["added_rooms"],x["status"],log["status"],log["optimization_s"],x["runtime_s"],
                    r["timing"]["peak_mib"],m["environment"]["commit"],m["registration"]["manifest"]["input_hash"]])
                if not a["valid"]:
                    print(key,arm,x["status"],flush=True)
                    continue
                p=x["comfort"]
                q=log["capacity"]
                if guard:
                    alt=metrics["redesign1"]
                    protections.append(cols+[start["K"],y["K"],a["K"],q["max_K"],p["restricted_upper"],
                          p["reached_restricted_upper"],q["max_K"]-p["restricted_upper"],str(p["constrained_slots"]),
                          q["can_stay_cool"],q["forced_protected_peak"],p["hot"],alt["student"]["lost"],
                          alt["student"]["metrics"]["peak"]["increased"],alt["instructor"]["metrics"]["peak"]["increased"],
                          log["stages"][0]["status"] if log["stages"] else None,len(log["stages"])])
                caps.append(cols+[x["N"],x["K"],x["bounds"]["room_lab_seats_upper"],q["compatible"],q["max_K"],
                    p["service_proven"],str(q["by_band"]),str(q["tail_segments"]),p["hot_floor"],p["hot"],p["hot_proven"],
                    p["protected_hot"],before["sharp_minimum_rooms"] if arm=="combined" else None,
                    *[s["student_load_p95"] for s in (start,y,x)],*[s["instructor_load_p95"] for s in (start,y,x)]])
                per={tuple(g["group"]):g for g in start["groups"]}
                alt={tuple(g["group"]):g for g in b["groups"]}
                rescued=slipped=impossible=0
                for g in a["groups"]:
                    labels=tuple(g["group"])
                    earlier,prev=per[labels],alt[labels]
                    check(g["N"]==earlier["N"]==prev["N"] and g["K"]>=earlier["K"],"Population or service drift")
                    rescued+=int(g["threshold_met"] and not prev["threshold_met"])
                    slipped+=int(prev["threshold_met"] and not g["threshold_met"])
                    i,j,k=(g["reasons"].get(tag,0) for tag in ("prerequisite","no_time_compatible_bundle",
                                                               "compatible_not_selected"))
                    upper=g["N"]-i-j
                    check(upper==g["K"]+k,"Unclassified group loss")
                    gap=upper*100<95*g["N"]
                    impossible+=gap
                    writer.writerow(cols+[*labels[:2]," · ".join(labels[2:]),g["N"],earlier["K"],prev["K"],g["K"],
                        g["threshold_met"],earlier["threshold_met"],prev["threshold_met"],i,j,k,upper,gap])
                    groupcount+=1
                check(a["groups_below"]==b["groups_below"]+slipped-rescued,"Inconsistent group changes")
                worst=a["worst"]
                groups.append(cols+[start["groups_below"],b["groups_below"],a["groups_below"],rescued,slipped,
                    impossible,a["groups_below"]-impossible,fairness(b),p["shortfall_before"],p["shortfall_after"],p["swaps"],
                    " · ".join(worst["group"]),worst["K"],worst["N"],a["counts"].get("compatible_not_selected",0)])
                for comparison,people in metrics.items():
                    for role,stat in people.items():
                        for indicator,z in stat["metrics"].items():
                            measures.append(cols+[comparison,role,indicator,
                                *[stat[k] for k in ("prior","current","paired","gained","lost")],
                                z["increased"],z["decreased"],*[z[k][h] for k in ("old_active","new_active","old_paired",
                                     "new_paired","differences") for h in spread_keys]])
                t.update(valid=1,met=int(x["threshold_met"]),optimal_K=int(p["service_proven"]),
                         optimal_hot=int(p["hot_proven"]),old_lost=before["lost"],v1_lost=pops["lost"],
                         v1_gained=pops["gained"],v1_primary=x["preferred"]-y["preferred"],
                         count_over=p["hot"],prior_over=p["protected_hot"],groups=a["groups_below"],blocked=impossible,
                         rescued=rescued,slipped=slipped,swaps=p["swaps"])
                for role in ("student","instructor"):
                    q=metrics["redesign1"][role]["metrics"]["peak"]
                    t[role+"_schools"]+=q["new_active"]["p95"]<q["old_active"]["p95"]
                    t[role+"_worse"]+=q["increased"]
                print(key,arm,x["K"],x["threshold_met"],p["hot"],flush=True)
    fields=["units","valid","met","optimal_K","optimal_hot","old_lost","v1_lost","v1_gained","v1_primary",
            "count_over","prior_over","student_schools","student_worse","instructor_schools","instructor_worse",
            "groups","blocked","rescued","slipped","swaps"]
    total=[["条件","学校数","有效","算术与预算过线","达到完整上界","达到超标下界","原完整者损失","第一轮失配",
            "第一轮后新增","首选变化","超标","原完整者超标","学生P95下降校","学生个人恶化","教师P95下降校",
            "教师个人恶化","仍低于线组","无独立组合所致","分组过线增加","组跌破线","类内交换"]]
    for arm,data in totals.items():
        total.append([arm,*[data[k] for k in fields]])
    notes=[["合成名册 · 同预算复测","说明"],
           ["证据","学生身份、需求与资源均为合成。该学期未作独立真实验收。全校真实通过一律为空。"],
           ["比较","original 是未经改时的原常态或实验室紧缺条件。redesign1 是相同改时资源第一轮。"],
           ["保障","保护 original 完整获配者。两次改时方案独立求解，配对原第一轮失配和新获配另列。"],
           ["时段","delay 只延迟两段选修，combined 用紧缺预算另补同类实验室至下界，同时延迟选修。"],
           ["负荷",f"peak 为有效教学日最高课堂分钟。超标指超过 {TARGET} 分钟，不代表实际难度或作业。"],
           ["统计","days 为有课日数，components 为获配组件或执教班次数。活跃教师与学生分别计算，个人变化只比较交集。"],
           ["组别",f"{stem}-groups.csv 共 {groupcount:,} 组。分组有重叠，不能将缺口直接相加成人数。"],
           ["分数","所有组距整数目标的正缺额平方分别除以 N 再求和。交换前后仅用于度量平手处理。"],
           ["限制","上界取每方向可行人数，按班额拆分后取前若干段。下界忽略其他人的竞争，未达界不证明失败。"]]
    tables={"使用说明":notes,"同预算汇总":total,"逐校服务":service,
            "上界与峰值":caps,"分组与公平性":groups,"全体与配对":measures}
    if guard:
        tables["完整者保护"]=protections
        notes.append(["第三轮","本次保护第一轮所有完整获配者。超标只有在该人没有其他时段可避免时才允许。"])
        for rows in tables.values():
            rows[0]=[name.replace("第二轮","第三轮").replace("原完整者超标","第一轮完整者超标") for name in rows[0]]
    export_book(dest/("protected.xlsx" if guard else "balance.xlsx"),tables)
    return total


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path("output/research/scale"))
    parser.add_argument("--guard",action="store_true")
    args=parser.parse_args()
    print(tabulate(args.out,args.guard))
