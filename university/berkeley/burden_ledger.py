"""Paired comparison at exactly the same paid seats and recovered identities as v2a."""
from __future__ import annotations

import argparse
from pathlib import Path
from collections import defaultdict

from .burden_run import CFG,replay,read,ARCHIVE
from .econ_grid import evidence
from .econ_ledger import table


def progress_rows():
    for r,_,_ in replay(read(ARCHIVE)):
        yield dict(school_id=CFG["school_id"],term=CFG["term"],scenario_id=r["scenario_id"]+"-cancel-"+r["ccn"],
            run_id=CFG["version"]+"-"+r["policy"]+"-"+str(r["target"]),evidence_type=CFG["evidence_type"],
            coverage={k:r[k] for k in ("attainable","added","shifted_approvals","before_harmed","harmed",
                      "less_peak","more_peak","below","timely")},
            N=r["N"],K=r["K"],hard_violations=0,pass_95=None,affected=r["affected"],recovered=r["recovered"],
            newly_unserved=0,runtime_s=r["elapsed_s"],student_load_p95=r["student_p95"],
            instructor_load_p95=r["instructor_p95"],status="simulation_checked",
            blocker="conditional_registration_approvals_no_teacher_grading_data",
            artifact_path="university/berkeley/burden_results.json")


def summary(rows):
    groups=defaultdict(list)
    for r in rows:
        for label in ("ALL",r["course"]):
            groups[r["target"],r["policy"],label].append(r)
    for (target,policy,course),items in sorted(groups.items()):
        exposed=[r for r in items if r["affected"]]
        yield dict(target=target,policy=policy,course=course,events=len(items),exposed=len(exposed),
             no_exposure=len(items)-len(exposed),at_target=sum(r["attainable"] for r in exposed),
             with_recovery=sum(r["recovered"]>0 for r in exposed),
             with_initial_harm=sum(r["before_harmed"]>0 for r in exposed),
             with_final_harm=sum(r["harmed"]>0 for r in exposed),
             reduced=sum(r["harmed"]<r["before_harmed"] for r in exposed),
             removed=sum(r["before_harmed"]>0 and r["harmed"]==0 for r in exposed),
             higher=sum(r["before_harmed"]<r["harmed"] for r in exposed),
             before_person_events=sum(r["before_harmed"] for r in exposed),
             after_person_events=sum(r["harmed"] for r in exposed),
             improved_peak=sum(r["less_peak"] for r in exposed),
             worse_peak=sum(r["more_peak"] for r in exposed),
             improved_adj=sum(r["less_adjacent"] for r in exposed),
             worse_adj=sum(r["more_adjacent"] for r in exposed),
             approvals_moved=sum(r["shifted_approvals"]>0 for r in exposed),
             max_elapsed_s=max(r["elapsed_s"] for r in items),late=sum(not r["timely"] for r in items))


def books(archive,detail):
    rows=[]
    pairs=defaultdict(list)
    labels=evidence()[0]
    for r,_,score in replay(archive,full=detail):
        rows.append(dict(**r,course=labels[r["ccn"]]["course"]))
        if detail:
            for name,(better,worse,total) in score["against_v2a"].items():
                pairs[r["target"],r["policy"],name].append((better,worse,total,score["common"]))
    pair_table=[]
    for key,entries in sorted(pairs.items()):
        a,b,c,n=map(sum,zip(*entries,strict=True))
        pair_table.append((*key,n,a,n-a-b,b,c,c/n if n else None))
    return {"口径":[("项目","说明"),
        ("样本","Berkeley 公开课表仿真。基准是最低增额的两次目标。对应原分班人员、实际恢复名单、登记成本始终一致。"),
        ("计数","一个事件指一种需求、间隔、室容和撤掉一个讨论班。各事件独立，不合并成学生人数。"),
        ("基线伤害","before_harmed 指名额增量方案相较撤班前，按人计算课堂峰值或相邻长课上升。harmed 在新安排中按同样定义复算。"),
        ("增额","same_limits 保持每个班的增额。same_budget 允许把总额改批至有条件余量的其他班。未确认师资工作量和审批。"),
        ("人次比较","改排前后指最低增额方案和同名单优化方案。所有未动的共同获配者记零变化。计数基于事件人次。"),
        ("所有指标","负数为数值下降。到校日减少是否有利取决于偏好。均值不可抵消具体人员的恶化。教师时刻不动，批改和备课缺资料。"),
        ("运行时间","elapsed_s 是该次二次优化和独立验证的增量时长。基准计算与共享索引单计。"),
        ("SHA-256",archive["hash"])],
        "处理方式":table(summary(rows)),
        "同人次变化":[("目标","策略","指标","共同获配人次","下降","不变","上升","总变化","人次均差"),*pair_table],
        "全部复盘":table(rows)}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--xlsx",type=Path)
    args=cli.parse_args()
    book=books(read(ARCHIVE),args.xlsx is not None)
    if args.xlsx:
        from ..reports import export_book
        export_book(args.xlsx,book)
    for r in book["处理方式"]:
        if r[2] in ("ALL","course"):
            print(*r)
