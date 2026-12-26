"""Service and paired quality records for the same synthetic input grid."""
from __future__ import annotations

import argparse
from pathlib import Path

from ..campus.protocol import digest
from ..campus.runner import read
from ..reports import export_book
from .design import HERE
from .equity import FAIR,DEST,validated,inputs

EXCHANGE=read(HERE/"exchange.json")


def records():
    result=read(DEST)
    yield from validated(result)["rows"]


def progress_rows():
    for row in records():
        key=row["case"]
        p=row["comparison"]
        s=row["summary"]
        r=row["raw"]
        if p:
            info={k:v for k,v in p.items() if k!="paired"}
            info["paired_peaks"]={role:x["paired"]["peak"] for role,x in p["paired"].items()}
            info.update(budget_met=s["threshold_met"],candidate_s=r["candidate_s"],peak_mib=r["peak_mib"])
        else:
            info=dict(reason=r.get("limit_reason"))
        reason="groups_below_line" if s.get("groups_below") else "not_a_published_schedule"
        yield dict(school_id="stress.example",term="2026-fall",scenario_id="diagram-"+key,
                   run_id=FAIR["id"],evidence_type="synthetic",N=s["N"],K=s["K"],
                   hard_violations=s["hard_violations"],coverage=info,status=s["status"],
                   student_load_p95=row["metrics"]["student"]["peak"]["p95"] if p else None,
                   instructor_load_p95=row["metrics"]["instructor"]["peak"]["p95"] if p else None,
                   runtime_s=r["runtime_s"],blocker=r.get("limit_reason",reason),
                   artifact_path="university/diagrams/balanced.json")
        yield dict(school_id="stress.example",term="2026-fall",scenario_id="diagram-"+key,
                   run_id=EXCHANGE["id"]+"-registered",evidence_type="synthetic",N=s["N"],
                   coverage=dict(policy=digest(EXCHANGE),reference=EXCHANGE["source"]),
                   status="registered",blocker="prepublication_swap_only",
                   artifact_path="university/diagrams/exchange.json")


def worksheets(rows,reference):
    main=[["合成情景","状态","N","原 K","新 K","原必修","新必修","原最差组","新最差组","独立上界","已达上界",
           "原低于线组数","新低于线组数","新完整","失去完整","必修增加人数","必修减少人数","硬违规","用时秒","峰值 MiB"]]
    details=[["情景","维度","组别","N","原 K","新 K","差值","原本达到","本轮达到"]]
    paired=[["情景","群体","共同人数","指标","共同原均值","共同新均值","差中位数","差 P90","差 P95","共同改善人数",
             "共同恶化人数","全体原 P95","全体新 P95","全体原最大","全体新最大"]]
    note=[["对象","口径"],["同一预算","与第一轮分层课表逐格比较，算例为合成请求。结果不能用于真实验收。"],
          ["变动","比较尚未公布的候选课表。逐人对照保留原完整者受损情况。"],
          ["分组","精确比较所有登记分组中的最低获配比例。标识跨维度重叠，不把低于阈值的组相加成人数。"],
          ["固定人员","原方案已达到硬席位上界。若保护所有原完整者，在原资源下无法再改变完整者集合。"],
          ["负荷","共同学生为两次都完整者，共同教师为两次都任教者。日峰值用强度乘分钟表示。"]]
    for row in rows:
        k=row["case"]
        p=row["comparison"]
        a=reference[k]
        b=row["summary"]
        first=a["summary"]
        raw=row["raw"]
        g=p["counts"] if p else {}
        main.append([k,raw["status"],b["N"],first["K"],b["K"],first.get("required_met"),b.get("required_met"),
                     *[(p or {}).get(i) for i in ("prior_min","minimum","upper","optimal","prior_below","below")],
                     *[g.get(i) for i in ("gained","lost","required_gain","required_loss")],
                     b["hard_violations"],raw["runtime_s"],raw["peak_mib"]])
        if not p:
            continue
        prior={(x["axis"],tuple(x["labels"])):x for x in a["metrics"]["groups"]}
        for x in row["metrics"]["groups"]:
            old=prior[x["axis"],tuple(x["labels"])]
            details.append([k,x["axis"]," / ".join(x["labels"]),x["N"],old["K"],x["K"],x["K"]-old["K"],
                            old["threshold_met"],x["threshold_met"]])
        for role,stats in p["paired"].items():
            for q,v in stats["paired"].items():
                u=stats["all_before"].get(q,{})
                w=stats["all_after"].get(q,{})
                paired.append([k,role,stats["common"],q,v["before"]["mean"],v["after"]["mean"],
                    *[v["difference"][f] for f in ("median","p90","p95")],v["improved"],v["worse"],
                    u.get("p95"),w.get("p95"),u.get("max"),w.get("max")])
    return {"说明":note,"完整获配与变动":main,"逐组比较":details,"师生配对":paired}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--xlsx",type=Path,required=True)
    export_book(cli.parse_args().xlsx,worksheets(records(),inputs()[2]))
