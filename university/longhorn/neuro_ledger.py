"""Audited Austin development runs. The real school field stays blank in every row."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import argparse

from ..berkeley.econ_ledger import table
from ..campus.runner import read
from .neuro_run import CFG,ARCHIVE,MODES,load,current
from .neuro_data import ORDER

REF="university/longhorn/neuro_results.json"


def requested_order(path):
    """Map the frozen v1 route from packing order to the declared academic slots."""
    if not path:
        return [None]*len(CFG["slots"])
    packed_slots=[ORDER[i] for i in (1,0,2,3,4,5)]
    if sorted(packed_slots)!=list(range(len(CFG["slots"]))) or len(path)!=len(packed_slots):
        raise ValueError("Invalid requirement count or order")
    return [path[packed_slots.index(i)] for i in range(len(packed_slots))]


def name(panel):
    edition,rotation,walk=panel["key"]
    return f"neuro-{edition}-{rotation}-walk{walk:02}"


def outcomes(panels):
    for panel in panels:
        for case in panel["cases"]:
            for mode in MODES:
                answer=case[mode]
                s=answer["audit"]
                q=case["q"]
                n=case["N"]
                paired=case["paired"]["metrics"]
                direction="before" if mode=="first" else "after"
                enrolled=paired.get("peak",{}).get(direction)
                ceilings=s["coverage_upper"]
                timely=current(answer["log"],panel["peak_mib"])
                yield dict(school_id=CFG["school_id"],term=CFG["term"],
                    scenario_id=f"{name(panel)}-n{n:03}-q{q:02}",
                    run_id=CFG["version"]+"-"+mode,evidence_type=CFG["evidence_type"],
                    coverage=dict(coverage_upper=ceilings,conditional_routes=panel["summary"]["complete"],
                             threshold_met=s["simulated_threshold"] and timely,method=mode,
                             groups_below=int(not s["simulated_threshold"]),net_quota=q,
                             timely=timely,person_peak_floor=panel["summary"]["personal_bound"]["peak_lower"],
                             conditional_label_p95=panel["summary"]["fixed"]["printed_label_peak"]["p95"],
                             unmet=n-s["K"],external_pairs=answer["held"]["external_component_pair_days"]),
                    N=n,K=s["K"],pass_95=None,student_load_p95=enrolled and enrolled["p95"],
                    instructor_load_p95=None,runtime_s=answer["log"]["elapsed"],hard_violations=0,
                    status="simulation_checked" if timely else "simulation_over_budget",
                    blocker="hypothetical_net_seats_partial_timetable_no_ticket_or_staff_authority",artifact_path=REF)


def progress_rows():
    yield from outcomes(load())


def summary(panels):
    cases=[r for p in panels for r in p["cases"]]
    limits=[(p,c,m) for p in panels for c in p["cases"] for m in MODES]
    seats=sum(c["first"]["audit"]["K"]==c["first"]["audit"]["coverage_upper"] for c in cases)
    below=sum(not c["first"]["audit"]["simulated_threshold"] for c in cases)
    values=Counter()
    for c in cases:
        for k,v in c["paired"]["metrics"].items():
            for direction in ("better","worse"):
                values[k+"_"+direction]+=v[direction]
    return dict(panels=len(panels),cells=len(cases),simulated_threshold=len(cases)-below,
                below=below,capacity_bound=seats,
                peak_bound=sum(c["protected"]["log"]["status"]=="BOUND_MATCHED" for c in cases),
                repeated_matches=sum(c["paired"]["common"] for c in cases),paired_counts=dict(values),
                within_limits=sum(current(c[m]["log"],p["peak_mib"]) for p,c,m in limits),
                longest_step=max(c[m]["log"]["elapsed"] for _,c,m in limits),
                longest_panel=max(p["elapsed"] for p in panels),
                high_water=max(p["peak_mib"] for p in panels),real_results=None)


def sheets(panels):
    intake=[]
    cases=[]
    paired=[]
    blocks=[]
    reservations=[]
    exclusions=[]
    labels=[]
    for p in panels:
        key=name(p)
        m=p["summary"]
        bound=m["personal_bound"]
        fixed=m["fixed"]
        intake.append(dict(panel=key,edition=p["key"][0],phase=p["key"][1],walk=p["key"][2],
               print_total=m["admitted"]+m["excluded"],eligible=m["admitted"],excluded=m["excluded"],
               **p["graph"],**{k:v for k,v in bound.items() if k!="slot_minimum_minutes"},
               **p["clock"],setup_s=p["setup_s"],panel_s=p["elapsed"],peak_mib=p["peak_mib"],
               began=p["started"],source_check=m["source"]))
        exclusions.extend(dict(panel=key,reason=k,numbers=n) for k,n in m["excluded_reasons"].items())
        labels.append(dict(panel=key,**{k:v for k,v in fixed.items() if k!="printed_label_peak"},
                           **fixed["printed_label_peak"]))
        for c in p["cases"]:
            n,q=c["N"],c["q"]
            ref=dict(panel=key,N=n,q=q)
            threshold=(95*n+99)//100
            for mode in MODES:
                a=c[mode]
                s=a["audit"]
                log=a["log"]
                direction="before" if mode=="first" else "after"
                cutoff=s["coverage_upper"]
                peak=c["paired"]["metrics"]["peak"][direction]
                cases.append(dict(**ref,policy=mode,K=s["K"],unserved=n-s["K"],required=threshold,
                    simulated_95=s["simulated_threshold"],real_95=None,upper=cutoff,bound_gap=cutoff-s["K"],
                    min_shortfall=max(0,threshold-cutoff),hard=s["hard_violations"],credits=s["credit_total"],
                    maximum_shared=s["max_pool_use"],status=log["status"],
                    timely=current(log,p["peak_mib"]),solver_s=log["elapsed"],p95=peak["p95"],
                    peak_worst=peak["maximum"],known_finals=s["known_finals"],unmapped_finals=s["missing_finals"],
                    staff_gaps=s["numbers_missing_some_staff"],checksum=s["assignment_hash"]))
                seen=0
                for count,path in a["plan"]:
                    columns=requested_order(path)
                    row=dict(**ref,policy=mode,first_ordinal=seen+1,last_ordinal=seen+count,people=count,
                             complete=bool(path),numbers=" | ".join(columns) if path else None)
                    row.update({"slot_"+str(i+1):value for i,value in enumerate(columns)})
                    blocks.append(row)
                    seen+=count
                if seen!=n:
                    raise ValueError("Bad export denominator")
                held=a["held"]
                reservations.append(dict(**ref,policy=mode,**a["later_events"],
                    overlapping_external_numbers=held["external_number_count"],
                    external_occurrences=held["external_component_pair_days"],
                    external_without_proven_link=held["no_explicit_link_pair_days"],
                    printed_labels=held["labels"],labels_with_overlap=held["labels_with_coincident_claims"]))
            for metric,data in c["paired"]["metrics"].items():
                line=dict(**ref,metric=metric,common=c["paired"]["common"],
                          decrease=data["better"],increase=data["worse"])
                for stage in ("before","after","delta"):
                    for k,v in data[stage].items():
                        if k!="n":
                            line[stage+"_"+k]=v
                paired.append(line)
    notes=[("字段","口径"),
           ("范围","UT Austin 2026 秋，Neuroscience and Computer Science 单一培养样例。假设同一入学资料，六项 17 学分，完整登记并含附班。禁止推断实际全校通过。"),
           ("N 与 K","N 为事前登记模拟人数。K 为同一解中完全获配的人数。外部容量、审批、全校需求和实际可授课人员未知。"),
           ("编号","从 1 起连续编号，空路径也是需求。申请项顺序为 CS、Math、CH 301、CH 104M、BIO、UGS。号只用于复核公开模拟方案。"),
           ("q","每个注册号及同时同室物理池的假设净余席，既有占用从未释放。upper 由三个共同讲课池确定。"),
           ("时间","硬约束使用印刷保留时间及候选日期。转场为印刷结束后另加分钟。P92 所知期末及 CS 考试查重，负荷只含常规保留分钟。"),
           ("计数","raw 是准入后各槽数的乘积，complete 是互相兼容的完整路线数。单人路线不能替代同时获配人数。"),
           ("排除","不合条件的注册号保留在审查分母。每个号可有多个拒绝理由。学生未获配不从 N 中删除。"),
           ("配对","保护版与初次分配逐人配对，正数表示增加。所有指标保留不利变化。P95 为顺序分位。重复的场景不应相加推断人数。"),
           ("外部","同室相交只作警示，合班、名额、权限与当日活动需要核对。P95 晚间讲座另查，未倒改冻结的模型。"),
           ("署名","对八课所涉标签汇总全表日占用并集。不得当作实际教授、已核实教师工时或许可。各方案均未更改任何教学安排。"),
           ("计时","每次分配和改善各限 60 秒，数据准备和交叉核对单列，panel_s 是共用准备及九组对照的总时间。"),
           ("证据",REF),("归档校验值",read(ARCHIVE)["sha256"])]
    return {"口径":notes,"联合分配":table(cases),"路线与上界":table(intake),"逐人配对汇总":table(paired),
            "模拟编号与班号":table(blocks),"额外占用核查":table(reservations),"固定署名负荷":table(labels),
            "不可用原因":table(exclusions)}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--xlsx",type=Path)
    args=parser.parse_args()
    series=load()
    print(summary(series))
    if args.xlsx:
        from ..reports import export_book
        export_book(args.xlsx,sheets(series))
