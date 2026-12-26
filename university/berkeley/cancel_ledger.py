"""All registered cancellations with intervention budgets, attribution and room-independent seat evidence."""
from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path

from ..campus.runner import read
from .cancel_audit import Replay,criteria
from .cancel_bounds import FILE,source,coverage
from .cancel_run import FOLDER,COLUMNS,LOG,CFG,unpack
from .econ_grid import evidence
from .econ_ledger import table


def unpack_stats(values,case,prior):
    summary=dict(zip(COLUMNS,values,strict=True))
    summary.update(N=case["N"],unaffected=prior["K"]-summary["affected"])
    return summary


def cause(bound):
    if not bound["A"]:
        return "no_exposure"
    if 100*bound["seat_bound"]<95*bound["A"]:
        return "seat_shortfall"
    if 100*bound["route_bound"]<95*bound["A"]:
        return "timing_or_walk"
    if 100*bound["upper"]<95*bound["A"]:
        return "linked_demand"
    return "not_proven_below"


def dataset(folder=FOLDER,limits=FILE,*,detail=False):
    proof=coverage(folder,read(limits))
    facts,_=evidence()
    for (case,base,record),e in zip(source(folder),proof["cells"],strict=True):
        tag=case["scenario_id"]
        if tag!=e["scenario_id"]:
            raise ValueError("Wrong case")
        audit=Replay(case,base) if detail else None
        pre=base["score"]
        for (ccn,entries),cut in zip(record["runs"],e["records"],strict=True):
            if cut["ccn"]!=ccn:
                raise ValueError("Missing canceled class")
            for method,r in zip(CFG["methods"],entries,strict=True):
                delta,observed,seal,stages,check,elapsed=r
                data=unpack_stats(observed,case,pre)
                decision=criteria(data,elapsed)
                if (data["affected"]!=cut["A"] or data["recovered"]>cut["upper"]
                    or data["K"]!=pre["K"]-data["affected"]+data["recovered"]+data["new_complete"]
                    or len(delta)!=data["affected"]+data["unrelated_moved"]+data["new_complete"]):
                    raise ValueError("Wrong incident delta")
                meta=dict(zip(LOG,stages,strict=True))
                cause_code=cause(cut)
                summary=dict(scenario_id=tag,ccn=ccn,course=facts[ccn]["course"],policy=method,
                         room=case["policy"],walk=case["gap"],pair_share=case["pair_share"],
                         prior_K=pre["K"],**data,**decision,needed=(95*data["affected"]+99)//100,
                         restored_upper=cut["upper"],unfiltered_bound=cut["seat_bound"],
                         usable_bound=cut["route_bound"],reason=cause_code,elapsed_s=elapsed,
                         setup_s=record["setup_s"],check_s=check,solver_status=meta["status"],
                         solver_s=meta["solver_s"],verified_hash=seal)
                changes=None
                if detail:
                    from ..campus.protocol import digest
                    patch=unpack(delta,case["N"])
                    actual,audit_groups,used=audit.inspect(ccn,method,patch,details=True)
                    if digest([actual,decision])!=seal or not data.items()<=actual.items():
                        raise ValueError("Summary cannot be reproduced")
                    changes=(patch,actual,audit_groups,used)
                yield summary,audit,changes


def progress_rows():
    for r,_,_ in dataset():
        yield dict(school_id=CFG["school_id"],term=CFG["term"],scenario_id=r["scenario_id"]+"-cancel-"+r["ccn"],
            run_id=CFG["version"]+"-"+r["policy"],evidence_type=CFG["evidence_type"],
            N=r["N"],K=r["K"],hard_violations=0,pass_95=None,affected=r["affected"],recovered=r["recovered"],
            newly_unserved=r["new_losses"],student_load_p95=r["student_p95"],
            instructor_load_p95=r["instructor_p95"],runtime_s=r["elapsed_s"],status="simulation_checked",
            coverage={k:r[k] for k in ("course","prior_K","new_complete","unrelated_moved","restored_upper",
                      "reason","combined_target","incident_target","overall_95","stable","timely","below")},
            blocker="no_complete_institutional_rosters_or_staff_authority",
            artifact_path="university/berkeley/closures/"+r["scenario_id"]+".json")


def summary(rows):
    buckets=defaultdict(list)
    for v in rows:
        buckets[v["policy"]].append(v)
    for k,data in buckets.items():
        exposed=[v for v in data if v["affected"]]
        yield dict(method=k,cells=len(data),no_exposure=len(data)-len(exposed),exposed=len(exposed),
                   zero_restored=sum(v["recovered"]==0 for v in exposed),
                   recovery_95=sum(v["recovery_95"] for v in exposed),
                   stable=sum(v["stable"] for v in exposed),timely=sum(v["timely"] for v in exposed),
                   recovery_with_limits=sum(v["incident_target"] for v in exposed),
                   simulated_overall=sum(v["overall_95"] for v in exposed),
                   combined_simulation=sum(v["combined_target"] for v in exposed),
                   group_failure=sum(v["below"]>0 for v in exposed),
                   collateral_change=sum(v["unrelated_moved"]>0 for v in exposed),
                   new_losses=sum(v["new_losses"]>0 for v in exposed),
                   new_completions=sum(v["new_complete"]>0 for v in exposed),
                   max_policy_s=max(v["elapsed_s"] for v in exposed))


def sheets():
    entries=[]
    for r,_,_ in dataset():
        entries.append(r)
    main=[r for r in entries if r["policy"]=="global"]
    by_course=defaultdict(list)
    for r in main:
        by_course[r["course"]].append(r)
    causes=[]
    for course,rows in sorted(by_course.items()):
        causes.append((course,len(rows),*(sum(v["reason"]==key for v in rows) for key in (
                 "no_exposure","seat_shortfall","timing_or_walk","linked_demand","not_proven_below")),
                 sum(v["incident_target"] is True for v in rows),sum(v["unrelated_moved"]>0 for v in rows)))
    return {"口径":[("内容","解释"),
           ("范围","Berkeley 公开数据仿真。18 套受保护常态，逐班取消 173 个讨论之一。原有未获配者和全部请求保留。"),
           ("分母","affected 是取消前成功且持有该班的人。无人受损时不计算恢复率。N 仍为完整模拟人数。"),
           ("验收","direct recovery 至少 95%，无新增失配，未受损完整者最多 2% 改班且限时 30 秒。combined 另须 K/N 达到 95%。"),
           ("恢复","withdrawn 失效后不修复，local 仅重排受损者，global 保留未受损者完整性并允许调班。"),
           ("时限","同一情景复用索引。setup_s 按常态只计一次。elapsed_s 包括策略求解与独立复核，不含归档写盘。"),
           ("缺口","seat_shortfall 仅按剩余讨论席位。timing_or_walk 进一步排除所有已获配群体均不可用的课堂。"),
           ("教师","授课明细不重排。取消的讨论没有可核师资标签。教学 P95 只覆盖 24 个既有署名，未知数据没有计为零。"),
           ("审计","逐人重放用 python -m university.berkeley.cancel_run verify。变更索引和回滚见 university/berkeley/README.md。"),
           ("校验摘要",read(FOLDER/"checks.json")["seal"])],
           "策略比较":table(summary(entries)),
           "按课定位":[("课程","情景","无人受损","席位不足","时间或转场","联选瓶颈","未证低于目标","限额下恢复达标","有其他人改班"),*causes],
           "全部取消":table(entries)}


if __name__=="__main__":
    from ..reports import export_book
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--xlsx",type=Path)
    opts=cli.parse_args()
    book=sheets()
    if opts.xlsx:
        export_book(opts.xlsx,book)
    for r in book["策略比较"]:
        print(*r)
