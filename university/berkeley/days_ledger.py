"""Compare precise individual attendance-day allowances at an unchanged registration cost."""
from __future__ import annotations

import argparse
from collections import Counter,defaultdict
from pathlib import Path

from .days_run import CFG, ARCHIVE, read, replay
from .econ_grid import evidence
from .econ_ledger import table
from .guard_ledger import distribution, grouped


def progress_rows():
    for r,_,_ in replay(read(ARCHIVE)):
        yield dict(school_id=CFG["school_id"],term=CFG["term"],scenario_id=r["scenario_id"]+"-cancel-"+r["ccn"],
            run_id=CFG["version"]+"-"+r["policy"]+"-"+str(r["target"]),evidence_type=CFG["evidence_type"],
            coverage={k:r[k] for k in ("attainable","added","before_harmed","harmed","two_harmed","nine_harmed",
                      "more_days","maximum_change","below","timely")},
            N=r["N"],K=r["K"],affected=r["affected"],recovered=r["recovered"],newly_unserved=0,
            hard_violations=0,pass_95=None,runtime_s=r["elapsed_s"],student_load_p95=r["student_p95"],
            instructor_load_p95=r["instructor_p95"],status="simulation_checked",
            blocker="conditional_approvals_no_actual_enrollment_or_ta_rights",
            artifact_path="university/berkeley/days_results.json")


def attendance(rows):
    data=defaultdict(list)
    for r in rows:
        for group in ("ALL",r["course"]):
            data[r["target"],r["policy"],group].append(r)
    for g in grouped(rows):
        selected=data[g["target"],g["policy"],g["course"]]
        def total(k):
            return sum(a[k] for a in selected)
        yield dict(**g,two=total("two_harmed"),nine=total("nine_harmed"),
                   lost_gain=total("harmed")-total("two_harmed"),
                   fewer_days=total("fewer_days"),more_days=total("more_days"),
                   net_days=total("net_days"),max_day_increase=max(
                       (x["maximum_change"] for x in selected if x["recovered"]),default=None))


def books(archive,full):
    events=[]
    pairs=defaultdict(Counter)
    labels=evidence()[0]
    for r,_,report in replay(archive,full=full):
        course=labels[r["ccn"]]["course"]
        events.append(dict(course=course,**r))
        if not full:
            continue
        for ref,axes in report["paired"].items():
            for k,bins in axes.items():
                hist=Counter(dict(bins))
                if sum(hist.values())!=r["recovered"]:
                    raise ValueError("Unpaired population")
                if ref=="approval" and k in CFG["modes"][r["policy"]]:
                    cap=(r["day_limit"] if k=="days" else 0)
                    if any(d>cap for d in hist):
                        raise ValueError("Guarded change")
                key=(r["target"],r["policy"],ref,k)
                pairs[key+("recovered",)].update(hist)
                common=pairs[key+("common",)]
                common.update(hist)
                common[0]+=r["K"]-r["recovered"]
    sheet={"口径":[("字段","解释"),
        ("性质","Berkeley 本科 ECON 公开课表仿真，含 18 种原需求设置，各撤掉 173 个讨论班。重复人员与场景不能相加成学生数。"),
        ("前提","每个目标沿用 v2a 的实际恢复集合和相同额外名额总数，冻结未受损课程。所需授权、助教和真实需求未知。"),
        ("基准","pre 对应撤班前，approval 对应 v2a 在本次目标下的最低增额。主要恶化为相较 pre 峰值或紧邻长课上升。"),
        ("个人保护","新指标逐一与 approval 比。protect_days 限峰值、紧邻长课和上课日，eight 限除上课日外的八项。"),
        ("天数","eight_one_day 和 eight_14_days 在八项均保护后，全学期分别最多多 1 天和 14 天。按有这些课的教学日计，不代表实际通勤。"),
        ("指标","recovered 只计本次恢复人次，common 含未变获配者。net_days 的正负不推断个人意愿。"),
        ("上界","固定目标、名单和预算下以负环检验证明最优。核对四方案与 v2c 两端的八级目标次序。"),
        ("校验值",archive["hash"])],"分目标分课程":table(attendance(events)),"记录":table(events)}
    if full:
        sheet["逐人变化"]=table(dict(target=t,policy=m,reference=r,metric=k,comparison=cohort,
                            **distribution(values)) for (t,m,r,k,cohort),values in sorted(pairs.items()))
        sheet["天数分布"]=[("目标","策略","基准","口径","天数变化","人次"),
             *((t,m,r,cohort,d,n) for (t,m,r,k,cohort),bins in sorted(pairs.items())
               if k=="days" for d,n in sorted(bins.items()))]
    return sheet


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--xlsx",type=Path)
    args=p.parse_args()
    result=books(read(ARCHIVE),bool(args.xlsx))
    if args.xlsx:
        from ..reports import export_book
        export_book(args.xlsx,result)
    for line in result["分目标分课程"]:
        if line[2] in ("course","ALL"):
            print(*line)
