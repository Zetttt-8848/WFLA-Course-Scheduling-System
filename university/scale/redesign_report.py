"""Recompute each alternative and pair every group with its original budget."""
import argparse
import csv
from collections import Counter
from pathlib import Path

from .intervene import check, schools, inspect, released, DESIGN
from ..reports import export_book


def tabulate(out):
    out=Path(out)
    out.mkdir(exist_ok=True,parents=True)
    prefix=["学校","干预","原条件"]
    results=[prefix+["N","原 K","新 K","K/N","目标","差额 K−目标","合成过线","硬违规","新获配","原完整者失配",
                  "原低覆盖组","新低覆盖组","改善组数","转为过线组数","原首选","新首选","获准替代","无先修",
                  "无兼容组合","有组合未获配","求解状态","总秒","峰值 MiB","输入哈希","算法提交"]]
    budgets=[prefix+["增室下界","实际增加","实际增加实验席","迟开分钟","现席位上界","可证最小增室","原班数","新班数",
                  "原使用教室","新使用教室","原启用教师","新启用教师","原学生P95","新学生P95","原教师P95","新教师P95"]]
    totals={k:Counter() for k in DESIGN["variants"]}
    groupcount=0
    with (out/"alternate-groups.csv").open("w",newline="",encoding="utf-8-sig") as f:
        writer=csv.writer(f)
        writer.writerow(prefix+["分组","标签","年级","N","原 K","新 K","差值","原过线","新过线","不具先修",
                                "无兼容组合","有组合未获配","结构性未获配人数下界","分组人数理论上界低于线"])
        for key in schools():
            cohort=None
            for arm,item in released(key).items():
                x,a,old=inspect(key,arm,item)
                m=item["registration"]
                n,k=x["N"],x["K"]
                before=x["changes"]
                bounds=x["bounds"]
                goal=bounds["target"]
                hid=m["manifest"]["demand_hash"]
                check((cohort is None or cohort==hid) and a["valid"] and a["hard_violations"]==0 and
                      x["pass_95"] is None and x["evidence_type"]=="synthetic" and
                      before["lost"]==0 and goal==(95*n+99)//100,"Pair integrity")
                cohort=hid
                cols=[key,arm,before["source"]]
                missing=("prerequisite","no_time_compatible_bundle","compatible_not_selected")
                results.append(cols+[n,before["K_before"],k,k/n,goal,k-goal,x["threshold_met"],x["hard_violations"],
                    before["newly_complete"],before["lost"],before["groups_before"],x["groups_below"],
                    before["groups_improved"],before["groups_rescued"],before["primary_before"],x["preferred"],
                    x["alternatives"],*[x["counts"].get(i,0) for i in missing],x["solver_status"],x["runtime_s"],
                    item["result"]["timing"]["peak_mib"],m["manifest"]["input_hash"],m["environment"]["commit"]])
                budgets.append(cols+[before["lab_floor"],before["added_rooms"],before["added_seats"],before["delay"],
                    bounds["K_upper"],before["sharp_minimum_rooms"] if before["source"]=="lab_tight" else None,
                    before["sections_before"],x["sections"],before["rooms_before"],x["rooms"],before["teachers_before"],
                    x["teachers"],before["old_load_student"],x["student_load_p95"],before["old_load_instructor"],
                    x["instructor_load_p95"]])
                control={tuple(g["group"]):g for g in old["groups"]}
                t=totals[arm]
                t.update(units=1,met=int(x["threshold_met"]),gained=before["newly_complete"],lost=before["lost"],
                         groups=x["groups_below"],rescued=before["groups_rescued"],
                         worse_student=int(x["student_load_p95"]>before["old_load_student"]),
                         worse_staff=int(x["instructor_load_p95"]>before["old_load_instructor"]))
                for g in a["groups"]:
                    tag=tuple(g["group"])
                    prior=control[tag]
                    p,q,r=(g["reasons"].get(i,0) for i in missing)
                    ceiling=g["N"]-p-q
                    forced=100*ceiling<95*g["N"]
                    check(g["K"]+p+q+r==g["N"] and g["K"]>=prior["K"],"Group counts")
                    t["unavoidable"]+=int(forced)
                    writer.writerow(cols+[*tag[:2]," · ".join(tag[2:]),g["N"],prior["K"],g["K"],
                                  g["K"]-prior["K"],prior["threshold_met"],g["threshold_met"],p,q,r,p+q,forced])
                    groupcount+=1
                print(key,arm,k,n,x["threshold_met"],flush=True)
    overall=[["干预","学校数","合成达标学校","新增完整人次","原完整者损失","仍低覆盖组","不可能达标组下界",
              "转为过线组","学生P95上升校数","教师P95上升校数"]]
    for name,t in totals.items():
        overall.append([name,*[t[k] for k in ("units","met","gained","lost","groups","unavoidable","rescued",
                                                "worse_student","worse_staff")]])
    notes=[["范围","说明"],["证据","纯合成压力测试。校历和人数规模有公开依据，需求、资源、时段与强度为假设。"],
           ["比较","按学校独立计算，每个干预与指定原预算配对。原完整者不得失配，未要求保持原班或授课时间。"],
           ["room_floor","紧缺预算，增至实验室下界。每间两个时段，每时段 24 席。下界可达才可证最小。"],
           ["one_short","紧缺预算，比下界少增一间。没有新增教师，仍校验每名教师的时段和授课上限。"],
           ["delay","常态预算，仅将 C、D 选修时段推迟 10 分钟，需授权。"],
           ["combined","紧缺预算，同时增至实验室下界并延迟 C、D。每项是独立解，不能挑选或合并结果。"],
           ["负荷","活跃者最高单日课堂分钟最近秩 P95，统一强度 1。人员可发生改变，没有配对改善结论。"],
           ["分组",f"alternate-groups.csv 有 {groupcount:,} 条。分组可重叠，资格或时间无解者即使有空席也无法获配。"],
           ["上界","组人数减去无资格、无兼容组合者，仅在指定时间与课程选项中有效。其他缺额仍可能源于冲突。"]]
    export_book(out/"alternatives.xlsx",{"阅读说明":notes,"对照":overall,"逐校结果":results,"预算与负荷":budgets})
    return overall


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,default=Path("output/research/scale"))
    print(tabulate(p.parse_args().out))
