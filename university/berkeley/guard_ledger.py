"""Pair every protected workload metric across both reference schedules at equal cost."""
from __future__ import annotations

import argparse
from collections import Counter,defaultdict
from pathlib import Path

from .guard_run import CFG,ARCHIVE,replay,read
from .econ_grid import evidence
from .econ_ledger import table


def progress_rows():
    for r,_,_ in replay(read(ARCHIVE)):
        yield dict(school_id=CFG["school_id"],term=CFG["term"],scenario_id=r["scenario_id"]+"-cancel-"+r["ccn"],
            run_id=CFG["version"]+"-"+r["policy"]+"-"+str(r["target"]),evidence_type=CFG["evidence_type"],
            coverage={k:r[k] for k in ("attainable","added","shifted_approvals","before_harmed","unprotected",
                      "harmed","less_peak","more_peak","below","timely")},N=r["N"],K=r["K"],hard_violations=0,
            pass_95=None,affected=r["affected"],recovered=r["recovered"],newly_unserved=0,runtime_s=r["elapsed_s"],
            student_load_p95=r["student_p95"],instructor_load_p95=r["instructor_p95"],status="simulation_checked",
            blocker="simulation_only_no_approval_or_ta_assignments",artifact_path="university/berkeley/guard_results.json")


def distribution(hist):
    n=sum(hist.values())
    if not n:
        raise ValueError("No paired measurements")
    def value(index):
        for k,t in sorted(hist.items()):
            index-=t
            if index<=0:
                return k
        raise ValueError("Order statistic")
    delta=sum(k*t for k,t in hist.items())
    return dict(n=n,less=sum(t for k,t in hist.items() if k<0),unchanged=hist[0],
                more=sum(t for k,t in hist.items() if k>0),total=delta,mean=delta/n,
                median=(value((n+1)//2)+value((n+2)//2))/2,
                p90=value((90*n+99)//100),p95=value((95*n+99)//100),minimum=value(1),maximum=value(n))


def grouped(data):
    bins=defaultdict(list)
    for r in data:
        for label in ("ALL",r["course"]):
            bins[r["target"],r["policy"],label].append(r)
    for (target,mode,course),rows in sorted(bins.items()):
        exposed=[r for r in rows if r["affected"]]
        def amount(field):
            return sum(r[field] for r in rows)
        baseline=amount("before_harmed")
        residual=amount("harmed")
        available=baseline-amount("unprotected")
        yield dict(target=target,policy=mode,course=course,events=len(rows),exposed=len(exposed),
                   at_target=sum(r["attainable"] for r in exposed),recovered=amount("recovered"),
                   bill=amount("added"),decreased=sum(r["harmed"]<r["before_harmed"] for r in exposed),
                   without_harm=sum(r["harmed"]==0 and r["before_harmed"]>0 for r in exposed),
                   maintained_gain=sum(r["harmed"]==r["unprotected"]<r["before_harmed"] for r in exposed),
                   sacrificed=sum(r["harmed"]>r["unprotected"] for r in exposed),
                   baseline=baseline,unprotected=amount("unprotected"),protected=residual,
                   improvement=baseline-residual,retained=(baseline-residual)/available if available else None,
                   peak_better=amount("less_peak"),peak_worse=amount("more_peak"),
                   adjacent_better=amount("less_adjacent"),adjacent_worse=amount("more_adjacent"),
                   transferred=sum(r["shifted_approvals"]>0 for r in rows),changes=amount("changed"),
                   late=sum(not r["timely"] for r in rows),max_elapsed_s=max(r["elapsed_s"] for r in rows))


def books(archive,full):
    runs=[]
    histograms=defaultdict(Counter)
    labels=evidence()[0]
    for r,_,details in replay(archive,full=full):
        runs.append(dict(**r,course=labels[r["ccn"]]["course"]))
        if full:
            for ref,fields in details["paired"].items():
                for metric,h in fields.items():
                    affected=Counter(dict(h))
                    if sum(affected.values())!=r["recovered"]:
                        raise ValueError("Missing affected comparisons")
                    if ref=="approval" and metric in CFG["modes"][r["policy"]] and any(k>0 for k in affected):
                        raise ValueError("A promised protection failed")
                    key=r["target"],r["policy"],ref,metric
                    histograms[key+("recovered",)].update(affected)
                    common=histograms[key+("common",)]
                    common.update(affected)
                    common[0]+=r["K"]-r["recovered"]
    pairs=[]
    for (target,policy,ref,indicator,cohort),bins in sorted(histograms.items()):
        pairs.append(dict(target=target,policy=policy,reference=ref,indicator=indicator,cohort=cohort,
                          **distribution(bins)))
    sheets={"说明":[("项目","口径"),
        ("范围","Berkeley 2026 秋公开课表和模拟需求。18 个需求与转场等设置各撤销 173 个讨论班。涉及多人次重复，不能视为真实在读人数。"),
        ("对照","pre 为撤班前完整安排，approval 为最低增额下同一获配名单。各次固定目标、同一批被恢复人、其他所有人的选择和增额总数。"),
        ("保护","two 对日峰值和紧邻长课次数，nine 对九种课表指标逐人设限。保留最低增额方案，不准保护指标相对此方案上升。"),
        ("主要指标","baseline、unprotected、protected 均按个人日峰值或紧邻长课任一超过撤班前统计。分别使用原最低增额、等额调剂、个人保护。"),
        ("保留改善","retained 等于保护方案减少的恶化人次除以不设个人保护时减少的人次。不是恢复率。"),
        ("配对差","新安排减对照。recovered 仅含原受损后恢复者，common 加上所有未变的共同获配者。P90、P95 为向上取整的次序统计量。"),
        ("指标方向","课堂负荷为时长代理。到校天数等数值降低是否有利要看个人偏好。没有课外作业或教师批改明细。"),
        ("师资","讲课表不变。无公开讨论班助教标签，不据此推断教师舒适度或可实际办理增额。"),
        ("成本","elapsed_s 是在已有输入和增额安排后求解并核对个人保护的增量耗时。"),
        ("归档 SHA-256",archive["hash"])],
        "目标和课程":table(grouped(runs)),"逐事件复盘":table(runs)}
    if full:
        sheets["同人员配对差"]=table(pairs)
    return sheets


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--xlsx",type=Path)
    args=cli.parse_args()
    sheets=books(read(ARCHIVE),args.xlsx is not None)
    if args.xlsx:
        from ..reports import export_book
        export_book(args.xlsx,sheets)
    for row in sheets["目标和课程"]:
        if row[2] in ("ALL","course"):
            print(*row)
