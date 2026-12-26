"""Audit the sixty-three unique USC room and capacity budgets as separate panels."""
from __future__ import annotations

import argparse
from pathlib import Path

from ..campus.runner import read
from ..reports import export_book
from .room_run import validate,ARCHIVE,panels,SPEC,DESIGN,IDS


def records():
    data=validate(read(ARCHIVE))
    for p,pair in zip(panels(),data["panels"],strict=True):
        for row in pair["runs"]:
            yield p,row


def classify(p,r):
    c=p["source"]
    n=c["cohort"]
    result=dict(original=c["scenario_id"],ise_n=n,authorized_per_382=p["increment"],
                policies=p["policies"],supply="expanded" if p["increment"] else "original")
    a=r.get("scores")
    if not a:
        return dict(**result,problem=r.get("blocked","unresolved"))
    s=r["summary"]
    b=a["budget"]
    issue=("budget" if not s["within_memory"] or r["raw"]["candidate_s"]>SPEC["limits"]["seconds"]
           else "upper_gap" if not a["bound_reached"] else "382_capacity" if a["ise"]<a["required_for_95"]
           else "382_residual" if a["ise"]<n else "conditional_only")
    return dict(**result,problem=issue,ise=a["ise"],before=a["prior_ise"],target=a["required_for_95"],
            other=a["other"],upper=a["ise_upper"],joint_sample_met=s["threshold_met"],
            target_count_met=a["ise"]>=a["required_for_95"],matched_bound=a["bound_reached"],
            attained_95_minimum=a["threshold_certified"],attained_complete_minimum=a["all_certified"],
            room_edits=b["moves"],retimed=b["clocks"],extra_per_component=b["added"])


def progress_rows():
    for p,r in records():
        c=p["source"]
        s=r.get("summary",{})
        x=r.get("scores")
        z=classify(p,r)
        yield dict(school_id=DESIGN["school_id"],term=DESIGN["term"],scenario_id=p["scenario_id"],
                  run_id=SPEC["id"]+"-"+r["mode"],evidence_type=SPEC["evidence"],coverage=z,
                  N=c["N"],K=s.get("K"),hard_violations=s.get("hard_violations"),
                  student_load_p95=x["student"]["peak"]["p95"] if x else None,
                  instructor_load_p95=x["instructor"]["peak"]["p95"] if x else None,
                  runtime_s=r.get("raw",{}).get("runtime_s"),status=s.get("status","not_run"),
                  blocker="unverified_room_approval_"+z["problem"],artifact_path="university/viterbi/room_runs.json")


def sheets():
    notes=[["对象","口径"],
        ["证据","USC 工业工程局部仿真。按四门具名位置共 16 学分登记，不代表全校。真实教室和联选权限未核。"],
        ["共同约束","原 29 个班、8 间教室、8 个假设岗位、原始教学日和授课时长、原始需求与保护者全部保留。"],
        ["换室许可","仅 382 讲课和讨论允许改到既有的 THH-208，和 315 在不同时间共用。同室无需转场，异室间隔保持。"],
        ["原容量","即使使用更大的教室，仍执行原班额。该组可与第一轮直接比较。"],
        ["扩容","增加报名上限另做实验，两种组件的每班上限均须单独增加。不能视同原容量结果。"],
        ["最小增额","q 名 ISE 目标与 b 名 382 锁班者须在两个组件都取得名额。每班缺额为 max(0, q+b−40)。"],
        ["达成下界","满足条件的排法恰好用到所需的增额下界才算认证。认证只在本组假设下有效，不能推断真实获准。"],
        ["方法","flow 与第一轮固定时刻方案比较，rest 与该预算的 flow 比较。上一轮目标 K 另列原固定教室联排人数。"],
        ["主要指标","日峰值为课程分钟乘假设强度。仅在共同完整者及共同任教者内部作配对，同时列全体 P95。"],
        ["课表","https://classes.usc.edu/term/20263/catalogue/program/ISE/school/ENGV"],
        ["教室","https://sites.usc.edu/roomfinder/"],["时段","https://arr.usc.edu/section-scheduling/"]]
    head=["条件","方法"]
    fields=head+["原组合","转场","每班增额上限","目标 N","原固定室联排 K","新目标 K","目标 95% 需","目标上界",
        "达到容量上界","目标人数过线","其他完整","合计 N","合计 K","合计满足人数和预算","最小 95% 增额可达",
        "最小全量增额可达","实际讲课增额","实际讨论增额","改时班号","换室班号","硬违规","状态","原因","求解秒","复核秒","内存 MiB"]
    original=[fields]
    expanded=[fields]
    seat=[head+["班号","安排","使用","许可","实际新增许可","换室","改时"]]
    group=[head+["维度","名称","总数","完整","人数达到"]]
    quality=[head+["对象","共同人数","指标","全体 P95","共同原均值","共同新均值","差中位数","差 P90","差 P95","改善","恶化"]]
    for p,r in records():
        a=r.get("scores")
        q=classify(p,r)
        c=p["source"]
        s=r.get("summary",{})
        raw=r.get("raw",{})
        k=[p["scenario_id"],r["mode"]]
        bucket=expanded if p["increment"] else original
        bucket.append(k+[c["scenario_id"],c["gap"],p["increment"],c["cohort"],q.get("before"),q.get("ise"),
            q.get("target"),q.get("upper"),q.get("matched_bound"),q.get("target_count_met"),q.get("other"),c["N"],
            s.get("K"),s.get("threshold_met"),q.get("attained_95_minimum"),q.get("attained_complete_minimum"),
            *[q.get("extra_per_component",{}).get(i) for i in IDS],
            ", ".join(q["retimed"]) if a else None,", ".join(q["room_edits"]) if a else None,
            s.get("hard_violations"),raw.get("status"),q["problem"],raw.get("runtime_s"),r.get("audit_s"),raw.get("peak_mib")])
        if not a:
            continue
        for sid,x in a["occupancy"].items():
            seat.append(k+[sid,r["packed"]["open"][sid],x["assigned"],x["capacity"],q["extra_per_component"].get(sid,0),
                           sid in q["room_edits"],sid in q["retimed"]])
        for item in a["groups"]:
            group.append(k+[item["axis"]," / ".join(item["labels"]),item["N"],item["K"],item["threshold_met"]])
        for role in ("student","instructor"):
            comp=a["comparison"][role]
            for label,x in comp["paired"].items():
                quality.append(k+[role,comp["common"],label,a[role][label]["p95"],x["before"]["mean"],
                                x["after"]["mean"],x["difference"]["median"],x["difference"]["p90"],
                                x["difference"]["p95"],x["improved"],x["worse"]])
    return {"说明及来源":notes,"原班额换室":original,"另批增额":expanded,"逐班使用":seat,
            "各组人数":group,"逐人负荷对照":quality}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--xlsx",type=Path,required=True)
    export_book(cli.parse_args().xlsx,sheets())
