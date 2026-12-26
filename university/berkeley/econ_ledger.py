"""Registration-level public simulations. Whole-university pass flags stay empty."""
from __future__ import annotations

import argparse
from pathlib import Path
from ..campus.runner import read
from .econ_grid import DESIGN, cohort, evidence
from .econ_check import resources
from .econ_run import ARCHIVE, validate, decode
from .econ_bound import FILE, check


def records(archive,cuts,*,full=False):
    payload=validate(archive,full=full)
    if full:
        check(archive,cuts)
    if archive["hash"]!=cuts["archive"]:
        raise ValueError("Wrong capacity proof")
    for case,entry,proof in zip(payload["registration"]["inputs"]["grid"],payload["cases"],cuts["cases"],strict=True):
        for row in entry["runs"]:
            s,log,d=row["score"],row["log"],row["delta"]
            if (case["scenario_id"]!=proof["scenario_id"] or proof["K"]!=s["K"] or proof["N"]!=s["N"]
                or proof["upper"]-s["K"]!=proof["gap"] or proof["gap"]<0
                or sum(g["K"] for g in s["groups"])!=s["K"] or sum(g["N"] for g in s["groups"])!=s["N"]
                or s["threshold_met"] is not (100*s["K"]>=95*s["N"])):
                raise ValueError("Changed registration accounting")
            metrics=(d or {}).get("metrics",{})
            yield dict(scenario_id=case["scenario_id"],method=row["method"],pair_share=case["pair_share"],
                    gap_minutes=case["gap"],room_policy=case["policy"],N=s["N"],K=s["K"],
                    simulated_threshold=s["threshold_met"],upper=proof["upper"],proof_gap=proof["gap"],
                    requested=s["requested"],served_registrations=s["served_registrations"],served_units=s["served_units"],
                    pairs=s["pairs"],pairs_complete=s["pairs_complete"],group_count=len(s["groups"]),
                    below_95=s["groups_below"],worst=" + ".join(s["worst"]["courses"]),
                    worst_K=s["worst"]["K"],worst_N=s["worst"]["N"],unserved=s["N"]-s["K"],
                    previous_common=(d or {}).get("common"),previous_lost=(d or {}).get("lost"),
                    previous_gains=(d or {}).get("newly_complete"),peak_improved=metrics.get("peak",{}).get("better"),
                    peak_worse=metrics.get("peak",{}).get("worse"),adj_improved=metrics.get("adjacent",{}).get("better"),
                    adj_worse=metrics.get("adjacent",{}).get("worse"),days_worse=metrics.get("days",{}).get("worse"),
                    student_p95=s["student"].get("peak",{}).get("p95"),
                    printed_teaching_p95=s["teaching"]["workload"]["peak"]["p95"],
                    teaching_tags=s["teaching"]["tags"],**s["teaching"]["gaps"],hard_violations=s["hard_violations"],
                    solver_status=log["status"],solver_s=log["engine_s"],runtime_s=log["total_s"],
                    check_s=row["check_s"],assignment=s["assignment_hash"])


def progress_rows():
    archive=read(ARCHIVE)
    for v in records(archive,read(FILE)):
        yield dict(school_id=DESIGN["school_id"],term=DESIGN["term"],scenario_id=v["scenario_id"],
                   run_id=DESIGN["version"]+"-"+v["method"],evidence_type=DESIGN["evidence_type"],
                   status="simulation_checked",blocker="public_registration_counts_only_no_joint_population",
                   N=v["N"],K=v["K"],hard_violations=v["hard_violations"],pass_95=None,
                   student_load_p95=v["student_p95"],instructor_load_p95=v["printed_teaching_p95"],
                   runtime_s=v["runtime_s"],coverage={**v,"archive_hash":archive["hash"]},
                   artifact_path="university/berkeley/econ_results.json")


def table(rows):
    rows=list(rows)
    keys=tuple(rows[0])
    return [keys,*(tuple(r[x] for x in keys) for r in rows)]


def sheets(archive,cuts):
    main=list(records(archive,cuts,full=True))
    stats=("n","mean","median","p90","p95","maximum")
    totals=[]
    subgroups=[]
    load=[]
    deltas=[]
    occupied=[]
    missing=[]
    facts,courses=evidence()
    for case,entry in zip(archive["payload"]["registration"]["inputs"]["grid"], archive["payload"]["cases"],strict=True):
        caps=resources(case["policy"])[1]
        people=cohort(case["pair_share"])
        for run in entry["runs"]:
            key=entry["scenario_id"],run["method"]
            s=run["score"]
            for g in s["groups"]:
                subgroups.append((*key," + ".join(g["courses"]),g["N"],g["K"],g["threshold_met"],g["cause"]))
            for role,metrics in (("student",s["student"]),("teaching_tag",s["teaching"]["workload"])):
                for measure,dist in metrics.items():
                    load.append((*key,role,measure,*(dist[k] for k in stats)))
            if run["delta"]:
                for m,x in run["delta"]["metrics"].items():
                    for part in ("before","after","delta"):
                        deltas.append((*key,m,x["better"],x["worse"],part,*(x[part][k] for k in stats)))
            plan=decode(run["plan"],case["N"])
            from collections import Counter
            use=Counter()
            reasons={tuple(g["courses"]):g["cause"] for g in s["groups"]}
            for (sid,group,labels),keys in zip(people,plan,strict=True):
                if not keys:
                    missing.append((*key,sid," + ".join(group),reasons[group]))
                    continue
                use.update(set(keys.split("+"))|{courses[c]["lecture_ccn"] for c in group})
            for k,x in sorted(facts.items()):
                occupied.append((*key,k,x["course"],x["component"],x["displayed"]["enrolled"],
                                x["displayed"]["limit"],caps[k],use[k]))
    for m in DESIGN["normal_policies"]:
        v=[x for x in main if x["method"]==m]
        totals.append((m,len(v),sum(x["simulated_threshold"] for x in v),sum(not x["below_95"] for x in v),
                      sum(x["proof_gap"]==0 for x in v),sum(x["hard_violations"] for x in v)))
    h=("scenario_id","method")
    return {"阅读说明":[("字段","解释"),
            ("范围","2026 秋 Berkeley 经济学 27 门有时刻讲授与 173 个关联讨论。公开登记边际和模拟配对，不能算作全校或个人真实结果。"),
            ("分母","每个情景固定一套模拟名册，合计 5,431 次课程请求。未满足任一必要班次则按整人缺失。"),
            ("保护","balance 与 coverage 比较。protected 固定 balance 的获配者并禁止增加个人峰值和紧邻长课堂次数。"),
            ("单日峰值","教学分钟。其他指标有学期计数和分钟。教学端只含课表署名标签，未署名讨论不计为零负荷。"),
            ("缺口","未获配表给出同组在该方案中的堵点。证书只证明给定条件下最多可排人数，不证明每个失去席位的具体人均不可替换。"),
            ("情景","0、50、100 是两门计量课参与双课请求的百分比。跨楼 0、10、15 分钟。两间教室单独隔离或择低值敏感性。"),
            ("证据","各情景分别查看，不能跨行累计人数。无考试、个人资格、实际课外或全校师资覆盖。"),
            ("源目录","university/berkeley/README.md"),("分配摘要",archive["hash"])],
            "对照":[("策略","情景数","总体模拟过线","全部模拟组过线","获配数达到上界","硬违规"),*totals],
            "全情景":table(main),
            "请求组":[(*h,"课程","N","K","模拟过线","堵点"),*subgroups],
            "未获配":[(*h,"模拟编号","组合","堵点"),*missing],
            "课堂负荷":[(*h,"对象","指标",*stats),*load],
            "共同获配配对":[(*h,"指标","下降人数","上升人数","状态",*stats),*deltas],
            "席位复核":[(*h,"CCN","课程","组件","登记","展示上限","情景上限","获配"),*occupied]}


if __name__=="__main__":
    from ..reports import export_book
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--xlsx",required=True,type=Path)
    opts=cli.parse_args()
    result=sheets(read(ARCHIVE),read(FILE))
    export_book(opts.xlsx,result)
    for r in result["对照"]:
        print(*r)
