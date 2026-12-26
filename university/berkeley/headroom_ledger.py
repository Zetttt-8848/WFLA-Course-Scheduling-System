"""Exact registration costs at two recovery levels under a fixed-companion rule."""
from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path
from statistics import median

from ..campus.runner import read
from .cancel_run import COLUMNS
from .econ_grid import evidence
from .econ_ledger import table
from .headroom_run import CFG, ARCHIVE, FIELDS, verify


def dataset(archive, *, full=False):
    labels = evidence()[0]
    for case, prior, grid, saved, audit in verify(archive,full=full):
        for (ccn, plan, stats, seal, check, elapsed), (_, methods) in zip(saved["runs"], grid["runs"], strict=True):
            a, lo, hi = stats[:3]
            local, global_ = [dict(zip(COLUMNS,r[1],strict=True)) for r in methods[1:]]
            for target, values in zip(CFG["targets"],stats[3:],strict=True):
                info = dict(zip(FIELDS,values,strict=True))
                need = (a*target+99)//100
                yield dict(scenario_id=case["scenario_id"],ccn=ccn,course=labels[ccn]["course"],
                    policy=case["policy"],walk=case["gap"],pair_share=case["pair_share"],
                    target=target,N=case["N"],prior_K=prior["score"]["K"],affected=a,
                    need=need,without_approval=lo,physical_max=hi,short_at_max=max(0,need-hi),
                    v2_local=local["recovered"],v2_global=global_["recovered"],
                    v2_global_unrelated=global_["unrelated_moved"],**info,
                    actual_extra=info["recovered"]-lo,remaining=a-info["recovered"],
                    unaffected_moved=0,newly_unserved=0,hard_violations=0,
                    timely=elapsed<=CFG["wall_seconds_per_event"],
                    simulated_overall=100*info["K"]>=95*case["N"],
                    elapsed_s=elapsed,check_s=check,setup_s=saved["setup_s"],seal=seal), audit, plan


def progress_rows():
    # One timed event produces two alternative plans. Do not sum their wall time.
    for r,_,_ in dataset(read(ARCHIVE)):
        yield dict(school_id=CFG["school_id"],term=CFG["term"],
            scenario_id=r["scenario_id"]+"-cancel-"+r["ccn"],
            run_id=CFG["version"]+"-target"+str(r["target"]),evidence_type=CFG["evidence_type"],
            coverage={k:r[k] for k in ("course","prior_K","need","without_approval","physical_max",
                      "attainable","minimum_added","actual_extra","below","timely","simulated_overall")},
            N=r["N"],K=r["K"],hard_violations=0,pass_95=None,affected=r["affected"],
            recovered=r["recovered"],newly_unserved=0,student_load_p95=r["student_p95"],
            instructor_load_p95=r["instructor_p95"],runtime_s=r["elapsed_s"],status="simulation_checked",
            blocker="no_permission_for_larger_sections_or_confirmed_staff_capacity",
            artifact_path="university/berkeley/headroom_results.json")


def summary(rows):
    grouped = defaultdict(list)
    for row in rows:
        for key in ("ALL", row["course"]):
            grouped[row["target"],key].append(row)
    for (p,course), items in sorted(grouped.items()):
        exposed = [r for r in items if r["affected"]]
        priced = [r for r in exposed if r["minimum_added"]]
        costs = [r["minimum_added"] for r in priced]
        yield dict(target=p,course=course,events=len(items),exposed=len(exposed),
                   no_exposure=len(items)-len(exposed),
                   no_extra=sum(r["minimum_added"]==0 for r in exposed),
                   approved_only=len(priced),median_when_paid=median(costs) if costs else None,
                   max_when_paid=max(costs,default=None),
                   unreachable=sum(not r["attainable"] for r in exposed),
                   timely_at_target=sum(r["timely"] and r["attainable"] for r in exposed),
                   plus_overall_95=sum(r["timely"] and r["attainable"] and r["simulated_overall"] for r in exposed),
                   family_max_s=max(r["elapsed_s"] for r in items),
                   peak_worsens=sum(bool(r["peak_worse"]) for r in exposed),
                   adjacent_worsens=sum(bool(r["adjacent_worse"]) for r in exposed))


def sheets(archive, *, full=True):
    items, costs = [], []
    for r,audit,plan in dataset(archive,full=full):
        items.append(r)
        if audit is not None and r["actual_extra"]:
            from .headroom_check import domain, charge
            from collections import Counter
            _,free,expanded=domain(audit,r["ccn"])
            used=Counter(k for _,k in plan[str(r["target"])])
            increase=charge(used,free)
            if sum(increase.values())!=r["actual_extra"]:
                raise ValueError("Incorrect price breakdown")
            for k,delta in increase.items():
                costs.append((r["scenario_id"],r["ccn"],r["target"],r["attainable"],k,
                       audit.labels[k]["meetings"][0]["room"],audit.caps[k],audit.use[k],used[k],
                       delta,audit.use[k]+used[k],audit.use[k]+expanded[k]))
    result={"读法":[("项目","说明"),
              ("范围","Berkeley 公开 ECON 课表和模拟共选。仅替换取消的讨论班。其余学生、主班、另一课程和先前失败全部冻结。"),
              ("费用","新增一席表示一次超过该班原登记限额的准入。教室、教师和时刻不变。不存在已经获准扩班或有多余助教的判断。"),
              ("比较","without_approval 限于单组件修复。v2_local 可调整受损者整套选择，v2_global 还可移动其他人但不得使他们失配。"),
              ("分母","受损为零时目标、费用留空。事件互斥。95 和 100 来自同一轮求解的两份独立安排，时间不得相加。"),
              ("下界","两组最大匹配均有可重算的 Hall 集合上界。目标可达时最低增加数等于目标人数超过无增量最大值的部分。"),
              ("不可达","minimum_added 空白，actual_extra 为最佳可恢复人数的花费。教师峰值仅覆盖已有主班标签，不计分班管理与评分工作。"),
              ("复核","python -m university.berkeley.headroom_run verify，包括原始三策略复核。"),
              ("归档 SHA-256",archive["hash"])],
            "逐课汇总":table(summary(items)),"全部目标":table(items)}
    if full:
        result["增额位置"]=[("情景","取消班","恢复目标","目标可达","接收班","地点","原限额","原人数",
                             "恢复人数","需批增额","新人数","条件上限"),*costs]
    return result


if __name__=="__main__":
    from ..reports import export_book
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--archive",type=Path,default=ARCHIVE)
    cli.add_argument("--xlsx",type=Path)
    args=cli.parse_args()
    book=sheets(read(args.archive),full=bool(args.xlsx))
    if args.xlsx:
        export_book(args.xlsx,book)
    for r in book["逐课汇总"]:
        if r[1] in ("course","ALL"):
            print(*r)
