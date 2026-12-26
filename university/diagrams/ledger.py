"""Reconcile the sealed synthetic grid, including null outcomes and all group denominators."""
from __future__ import annotations

import argparse
from pathlib import Path

from ..campus.protocol import digest,at_least
from ..campus.runner import read
from ..reports import export_book
from .design import HERE,SPEC
from .run import ARCHIVE,inspect

FAIR=read(HERE/"fairness.json")


def records():
    archive=read(ARCHIVE)
    body=inspect(archive)
    for row in body["rows"]:
        mode=row["raw"]["mode"]
        case=next(c for c in SPEC["cases"] if c["id"]+"-"+mode==row["label"])
        raw=row["raw"]
        score=row["summary"]
        values=row["metrics"]
        if score["K"] is not None and (score["K"]>case["limit"] or
             score["threshold_met"]!=bool(at_least(score["K"],score["N"]) and
                              score["hard_violations"]==0 and score["within_memory"])):
            raise ValueError("Inconsistent score in synthetic grid")
        yield row,case,archive["hash"]


def progress_rows():
    for r,c,signature in records():
        s=r["summary"]
        m=r["metrics"]
        raw=r["raw"]
        scenario="diagram-"+c["id"]
        mode=raw["mode"]
        k=s.get("K")
        cut=c["limit"]
        why=(raw.get("limit_reason") or
             ("compulsory_seat_cut_below_95" if not at_least(cut,c["N"]) else
              "group_coverage_shortfall" if s.get("groups_below") else "synthetic_only"))
        coverage=dict(method=mode,sections_per_module=c["sections"],modules=c["modules"],tracks=c["tracks"],
                      upper=cut,achieved_upper=k==cut if k is not None else None,
                      local_threshold=s.get("threshold_met"),groups_below=s.get("groups_below"),
                      worst=s.get("worst"),required=s.get("required"),required_met=s.get("required_met"),
                      flow_arcs=raw.get("flow_arcs"),paths=raw.get("represented_paths") or raw.get("routes"),
                      candidate_s=raw.get("candidate_s"),peak_mib=raw["peak_mib"],archive=signature)
        yield dict(school_id="stress.example",term="2026-fall",scenario_id=scenario,
                   run_id=SPEC["id"]+"-"+mode,evidence_type="synthetic",N=s["N"],K=k,
                   hard_violations=s["hard_violations"],coverage=coverage,
                   student_load_p95=m["student"]["peak"]["p95"] if m else None,
                   instructor_load_p95=m["instructor"]["peak"]["p95"] if m else None,
                   runtime_s=raw["runtime_s"],status=s["status"],blocker=why,
                   artifact_path="university/diagrams/witnesses.json")
        if mode=="flow":
            yield dict(school_id="stress.example",term="2026-fall",scenario_id=scenario,
                       run_id=FAIR["id"]+"-registered",evidence_type="synthetic",N=s["N"],
                       coverage=dict(reference=signature,policy=digest(FAIR)),status="registered",
                       blocker="synthetic_only",artifact_path="university/diagrams/fairness.json")


def report(path):
    main=[["合成情景","方法","求解状态","学生数","完整人数","独立上界","硬违规","合成阈值","未过组数",
           "必修获配","必修总量","首选获配","已开班","教师","候选秒","运行秒","独立复核秒","峰值 MiB","限制"]]
    size=[["情景","方法","单元","平行班数","标签组数","可换时段","枚举或表示路径数","中间节点与起点",
           "网络边","最宽层","生成上限","上限单位","输入摘要","名册需求摘要"]]
    groups=[["情景","算法","维度","标签","N","K","K/N","本组达到阈值","未满足原因"]]
    loads=[["情景","算法","人群","统计人数","日峰值均值","中位数","P90","P95","最大","高负荷相邻合计"]]
    meta=[["字段","说明"],["证据","全表均为合成压力测试，不能用作真实全校验收。"],
          ["范围","20 个单元的 deep 用于测量组合规模。同一教学请求只有少数资格完全相同的组。"],
          ["限制","未判定留空。各方法使用不同的生成对象，未完成的枚举不能解释成排课无解。"],
          ["计时","候选解时间含模型与解码，独立核验另计。运行秒和峰值均来自每个方法单独的进程。"],
          ["指标","完整人数按原始学生逐一核验。负荷是合成强度与分钟的乘积。最差组另查分组表。"]]
    sources={i["scenario_id"]:i for i in read(ARCHIVE)["payload"]["registration"]["inputs"]}
    for r,c,_ in records():
        s,m,log=r["summary"],r["metrics"],r["raw"]
        key=c["id"]
        mode=log["mode"]
        src=sources["diagram-"+key]
        main.append([key,mode,log["status"],s["N"],s.get("K"),c["limit"],s["hard_violations"],
                     s["threshold_met"],s.get("groups_below"),s.get("required_met"),s.get("required"),s.get("first_choices"),
                     s.get("open_count"),s.get("teachers_used"),log["candidate_s"],log["runtime_s"],
                     r["audit_s"] if m else None,log["peak_mib"],log.get("limit_reason")])
        routes=log.get("represented_paths") or log.get("routes")
        size.append([key,mode,c["modules"],c["sections"],c["tracks"],c["shift"],
                     str(routes) if routes is not None else None,log.get("flow_nodes"),log.get("flow_arcs"),
                     log.get("max_flow_width"),SPEC["expansion_cap"],"决策边" if mode=="flow" else "路线",
                     src["input_hash"],src["demand_hash"]])
        if m:
            for g in m["groups"]:
                groups.append([key,mode,g["axis"]," / ".join(g["labels"]),g["N"],g["K"],g["rate"],g["threshold_met"],
                               "，".join(str(k)+" × "+str(v) for k,v in g["reasons"].items())])
            for role in ("student","instructor"):
                loads.append([key,mode,role,*(m[role]["peak"][k] for k in ("n","mean","median","p90","p95","max")),
                              m[role]["adjacent_high"]["total"]])
    export_book(path,{"读表说明":meta,"全部结果":main,"计算规模":size,"分组核对":groups,"师生负荷":loads})


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--xlsx",type=Path,required=True)
    report(parser.parse_args().xlsx)
