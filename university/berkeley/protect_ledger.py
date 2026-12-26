"""Compare each protection rule to exactly its paired v1 balance population."""
from __future__ import annotations

import argparse
from pathlib import Path
from collections import defaultdict

from ..campus.runner import read
from .econ_ledger import table
from .protect_run import ARCHIVE,PRIOR,CFG,validate
from .econ_follow import grid


def rows(report,prior,*,full=False):
    data=validate(report,prior,full=full)
    for (case,controls),entry in zip(grid(prior),data["records"],strict=True):
        baseline=controls["balance"]["score"]
        anchor=controls["protected"]
        old=anchor["delta"]["metrics"]
        for r in entry["runs"]:
            s=r["score"]
            metrics=s["measures"]
            g,z=r["guards"],r["priority"]
            yield dict(scenario_id=case["scenario_id"],pair_share=case["pair_share"],gap=case["gap"],
                policy=case["policy"],guards=g,priority=z,N=s["N"],K=s["K"],moved=s["moved"],
                baseline_peak=baseline["student"]["peak"]["mean"],peak=metrics["peak"]["after"]["mean"],
                p95=metrics["peak"]["after"]["p95"],teacher_p95=s["teacher_p95"],
                previous_peak_improvements=old["peak"]["better"],previous_longer_days=old["days"]["worse"],
                previous_more_building_changes=old["building_changes"]["worse"],
                any_deterioration=any(m["worse"] for m in metrics.values()),
                **{f"{k}_{d}":m[d] for k,m in metrics.items() for d in ("better","worse")},
                all_stages_optimal=all(x["status"]=="OPTIMAL" for x in r["log"]["stages"]),
                runtime_s=r["log"]["total_s"],check_s=r["check_s"],hash=s["assignment_hash"])


def progress_rows():
    report=read(ARCHIVE)
    for r in rows(report,read(PRIOR)):
        yield dict(school_id=CFG["school_id"],term=CFG["term"],scenario_id=r["scenario_id"],
            run_id="-".join([CFG["version"],r["guards"],r["priority"]]),evidence_type=CFG["evidence_type"],
            N=r["N"],K=r["K"],pass_95=None,hard_violations=0,student_load_p95=r["p95"],
            instructor_load_p95=r["teacher_p95"],runtime_s=r["runtime_s"],status="simulation_checked",
            coverage=dict(**r,source=report["hash"]),blocker="simulated_course_demand_fixed_teaching_labels",
            artifact_path="university/berkeley/protection_results.json")


def sheets(report,prior):
    entries=list(rows(report,prior,full=True))
    grouped=defaultdict(list)
    details=[]
    logs=[]
    for e in entries:
        grouped[e["guards"],e["priority"]].append(e)
    total=[]
    for key,vals in grouped.items():
        total.append((*key,len(vals),sum(x["all_stages_optimal"] for x in vals),
                   sum(x["peak_better"]>0 for x in vals),sum(x["days_better"]>0 for x in vals),
                   sum(x["building_changes_better"]>0 for x in vals),sum(x["any_deterioration"] for x in vals)))
    parts=("mean","median","p90","p95","maximum")
    for (case,base),record in zip(grid(prior),report["payload"]["records"],strict=True):
        original=base["balance"]["score"]["student"]
        for row in record["runs"]:
            name=(case["scenario_id"],row["guards"],row["priority"])
            for k,m in row["score"]["measures"].items():
                for state,values in (("原值",original[k]),("重排",m["after"]),("配对差",m["delta"])):
                    details.append((*name,k,k in CFG["guards"][row["guards"]],m["better"],m["worse"],state,
                                    values["n"],*(values[c] for c in parts)))
            for r in row["log"]["stages"]:
                logs.append((*name,r["criterion"],r["status"],r.get("objective"),r.get("bound"),
                        r["solver_s"],r["branches"],r["conflicts"]))
    h=("情景","保护范围","优先目标")
    return {"口径":[("范围","解释"),
        ("人群","18 个 Berkeley 公开数据仿真情景，各有 5 个对照。同一情景五次始终固定 v1 balance 获配人。"),
        ("保障","days 保护课堂峰值、紧邻长课次数、上课天数。transitions 另保护最长连续时长、跨楼、长空档。"),
        ("全部","all 再保护用餐窗口、9 至 17 时以外的分钟与单日最多不同课程数。并无全部个人体验数据。"),
        ("比较","主要目标优先，再最小化峰值、紧邻长课次数和改班数，按字典序而非加权平均。"),
        ("限制","授课者的可见安排不变，实际作业和备课、校外通勤与更多课程未知。上课天数包括同步线上日。"),
        ("口径","峰值、连续时长、早晚总量为分钟。其他为次数或天数。配对差等于同一个人重排后减重排前。"),
        ("摘要",report["hash"])],
        "对照":[("保护范围","优先目标","情景","各阶段最优","有人峰值下降","有人少上课天","有人少跨楼","有人任一指标上升"),*total],
        "全部情景":table(entries),
        "配对指标":[(*h,"指标","是否受保护","下降人数","上升人数","状态","人数",*parts),*details],
        "求解":[(*h,"阶段","状态","目标值","界","引擎秒","分支","冲突"),*logs]}


if __name__=="__main__":
    from ..reports import export_book
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--xlsx",type=Path,required=True)
    result=sheets(read(ARCHIVE),read(PRIOR))
    export_book(parser.parse_args().xlsx,result)
    for r in result["对照"]:
        print(*r)
