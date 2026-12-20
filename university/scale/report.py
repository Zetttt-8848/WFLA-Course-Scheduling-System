"""Reaudit every roster before writing comparable tables. Preserve unknown real counts."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from .runner import HERE, replay, items, unit_path, _load, digest
from ..reports import export_book


def summarize(out,folder=None):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    folder=Path(folder) if folder else HERE/"evidence"
    labels=[["学校","年次标签","目录 ID","标签","目录单位线索","主修标签人数","第二标签人数",
             "年级未知或非学位","大一","大二","大三","大四","第五年","实际人数","校方目录"]]
    keycols=["学校","划分","实验条件"]
    runs=[keycols+["N","K","K/N","硬违规","合成阈值","低于线分组数","首选人数","获准替代",
            "未具备先修","无时间组合","有组合未获配","开班数","教师岗位","教室","跨标签岗位","跨标签教室",
            "学生峰值P95","教师峰值P95","墙钟秒","峰值MiB","状态","来源提交"]]
    bounds=[keycols+["目标人数","实验总席位","完整人数上界","K","缺席下界","新增实验班下界",
             "新增实验室下界","可证原预算不足","跨来源入学层偏差合计","未获配最严重分组","分组 K","分组 N"]]
    stages=[keycols+["入学层","2024 在册","模拟人数","偏差"]]
    group_header=keycols+["维度","标签","年级","N","K","K/N","组内线","未具备先修","无时间组合","有组合未获配"]
    group_count=0
    hashes={}
    def missed(counter):
        return [counter.get(k,0) for k in ("prerequisite","no_time_compatible_bundle","compatible_not_selected")]

    with (out/"groups.csv").open("w",newline="",encoding="utf-8-sig") as f:
        writer=csv.writer(f)
        writer.writerow(group_header)
        for key,scenario in items():
            path=unit_path(folder,key,scenario)
            result=replay(path,details=True)
            src=_load(path)
            d=result["input"]
            stats=result["summary"]
            a=result["ledger"]["audit"]
            seats=stats["bounds"]
            program={x["program_id"]:x for x in d["source"]["labels"]}
            checks=stats["coverage"]["strata"]
            pre=[key,stats["coverage"]["split"],scenario]
            demand_hash=digest(d["students"])
            if hashes.setdefault(key,demand_hash)!=demand_hash:
                raise ValueError("Different rosters under the two resource assumptions")
            if stats["pass_95"] is not None or stats["evidence_type"]!="synthetic":
                raise ValueError("Bad evidence")
            if scenario=="normal":
                for label,m in d["margins"]["programs"].items():
                    info=program.get(label,{})
                    labels.append([key,"simulated",label,info.get("name",label),
                                   " · ".join(info.get("unit_ids",[])),m["main"],m["second"],
                                   *m["year"],m["observed_count"],info.get("url")])
            k,n=stats["K"],stats["N"]
            runs.append(pre+[n,k,k/n if k is not None else None,stats["hard_violations"],
                stats["threshold_met"],stats["groups_below"],stats["preferred"],stats["alternatives"],
                *(missed(stats["counts"]) if stats["counts"] is not None else [None]*3),
                *[stats[name] for name in ("sections","teachers","rooms","shared_teachers","shared_rooms",
                "student_load_p95","instructor_load_p95","runtime_s")],src["run"]["timing"]["peak_mib"],
                stats["solver_status"],src["run"]["environment"]["revision"]])
            g=stats["worst"] or {}
            bounds.append(pre+[seats["target"],seats["room_lab_seats_upper"],seats["K_upper"],k,
                seats["minimum_additional_lab_seats_lower_bound"],seats["minimum_additional_lab_sections_lower_bound"],
                seats["minimum_additional_lab_rooms_lower_bound"],seats["below_95_proved_by_rooms"],
                sum(abs(x["delta"]) for x in checks.values())," · ".join(g.get("group",[])),g.get("K"),g.get("N")])
            for stage,val in checks.items():
                stages.append(pre+[stage,val["observed_2024"],val["synthetic"],val["delta"]])
            for g in a.get("groups",[]):
                axis,name,*extra=g["group"]
                writer.writerow(pre+[axis,name," · ".join(extra),g["N"],g["K"],g["K"]/g["N"],
                                g["threshold_met"],*missed(g["reasons"])])
                group_count+=1
    notes=[["界限","阅读提示"],["类别","纯合成压力测试。所有实际学期有请求人数和实际达标状态均未知。"],
           ["分母","每个学校独立，2024 IPEDS 在册数仅校准总量和四层。组内双标签可重叠。"],
           ["数据","2026 秋季校历与院校目录为参照，修读路径、人群分布、资源和授课条件系模型设定。"],
           ["组明细",f"同目录 groups.csv 共 {group_count:,} 条。专业与年级交叉组中的年级为模拟值。"],
           ["席位","缺额按每人都须上一门实验计算，向上取整为整班和整室。下界正则可证不足。"],
           ["负荷","数值为学生及教师活跃者的单日最高课堂强度分钟的最近秩 P95。强度假设统一为 1。"],
           ["规模","同一套模拟课程网络。该测试未验证真实全校开课复杂度。"]]
    export_book(out/"scale.xlsx",{"说明":notes,"逐校结果":runs,"容量上界":bounds,"入学层核对":stages,"目录标签":labels})
    return dict(arms=len(runs)-1,groups=group_count,labels=len(labels)-1,schools=len(hashes))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,default=Path("output/research/scale"))
    print(json.dumps(summarize(cli.parse_args().out)))
