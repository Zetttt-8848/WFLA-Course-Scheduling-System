"""Read the USC clock study with separate denominators and failure certificates."""
import argparse
from pathlib import Path

from ..campus.runner import read
from ..reports import export_book
from .grid import DESIGN,cases
from .run import ARCHIVE,validate
from .clocks import proof,contact
from .checks import bound


def records():
    data=validate(read(ARCHIVE))
    for c,p in zip(cases(),data["panels"],strict=True):
        for row in p["runs"]:
            yield c,row


def classify(c,r):
    l=bound(c,r["mode"])
    raw=r.get("raw",{})
    s=r.get("summary",{})
    a=r.get("scores")
    if not a:
        return dict(**l,diagnosis=r.get("blocked","invalid" if s.get("hard_violations") else "unresolved"))
    if not s["within_memory"] or raw["candidate_s"]>DESIGN["limits"]["seconds"]:
        reason="budget"
    elif a["ise"]<l["ise_upper"]:
        reason="upper_gap"
    elif a["ise"]<l["need_ise"]:
        reason="clock" if l["obstruction"]=="clock" else "382_capacity"
    elif a["ise"]<c["cohort"]:
        reason="382_residual"
    else:
        reason="complete_synthetic"
    return dict(**l,diagnosis=reason,ise=a["ise"],ise_n=c["cohort"],auxiliary=a["other"],
                target_count_met=a["ise"]>=l["need_ise"],all_budget_and_count_met=s["threshold_met"],
                edits=a["edits"],reached_bound=a["ise"]==l["ise_upper"])


def progress_rows():
    for c,r in records():
        b=classify(c,r)
        a=r.get("scores")
        s=r.get("summary",{})
        yield dict(school_id=DESIGN["school_id"],term=DESIGN["term"],scenario_id=c["scenario_id"],
                  run_id=DESIGN["id"]+"-"+r["mode"],evidence_type=DESIGN["evidence_type"],coverage=b,
                  N=c["N"],K=s.get("K"),hard_violations=s.get("hard_violations"),
                  student_load_p95=a["student"]["peak"]["p95"] if a else None,
                  instructor_load_p95=a["instructor"]["peak"]["p95"] if a else None,
                  runtime_s=r.get("raw",{}).get("runtime_s"),status=s.get("status","not_run"),
                  blocker="conditional_only_"+b["diagnosis"],artifact_path="university/viterbi/runs.json")


def sheets():
    notes=[["字段","含义"],
        ["证据","2026 秋 USC 公开课表与假设需求，未做真实本科验收。教学岗位和房间许可均为假设。"],
        ["目标组","假设同时选修四个具名位置的 16 学分学生，未核培养图可选占位的 2 学分。"],
        ["其他人","每个数学讨论 10 人和 ISE 382 的 4 人，保持锁班，需求与目标组学生等权计入合计。"],
        ["比较","按原课表配班、联排、固定名册休息保护依次比较。获配均为独立核验的完整请求。"],
        ["阈值","用整数检查各分母。人数过线仅为局部描述。缺少有效解的格子不记为 0。"],
        ["上界","时刻阻塞已按全部 80 组数学配对放宽枚举，另受 382 两个组成部分的共同容量约束。"],
        ["日峰值","每分钟强度 3 的课堂时间代理。共同学生须两次均完整，教师须两次均承担教学。"],
        ["例外","不推定先修、考试和联选许可、实验设备、教师可用性、校方准入或补课批准。"],
        ["教室","保留公开目录的名义容量，全体课均用本试验预先分配的固定教室，非实测坐席或授课地点。"]]
    for name,url in (("培养图","https://viterbiadmission.usc.edu/wp-content/uploads/2026/06/ISE_Curriculum_2026.pdf"),
        ("时段","https://arr.usc.edu/wp-content/uploads/2025/10/USC-24_ARR_SchedulingModules1.0.pdf#page=2"),
        ("课时","https://arr.usc.edu/section-scheduling/"),("房间","https://sites.usc.edu/roomfinder/"),
        ("学期","https://arr.usc.edu/registration-calendar/"),
        ("ISE","https://classes.usc.edu/term/20263/catalogue/program/ISE/school/ENGV"),
        ("MATH","https://classes.usc.edu/term/20263/catalogue/program/MATH/school/DRNS")):
        notes.append([name,url])
    head=["条件","方法"]
    main=[head+["转场分钟","目标 N","目标 K","目标门槛","目标人数过线","其余 N","其余 K","合计 N","合计 K",
         "合计满足人数和预算","完整上界","达到上界","改动班号","必修总量","必修满足","首选","替代","开班","教学岗位",
         "违规","求解状态","诊断","候选秒","求解秒","独立检查秒","峰值 MiB","证据"]]
    groups=[head+["维度","名称","N","K","过线","原因及涉及人数"]]
    assigned=[head+["班号","安排","获配人数","上限","空余"]]
    levels=[head+["对象","指标","人数","均值","中位数","P90","P95","最大值","合计"]]
    pairs=[head+["对照","对象","共同人数","指标","原均值","新均值","差中位数","差 P90","差 P95","改善人数","恶化人数"]]
    for c,r in records():
        q=classify(c,r)
        mode=r["mode"]
        a=r.get("scores")
        s=r.get("summary",{})
        raw=r.get("raw",{})
        key=[c["scenario_id"],mode]
        main.append(key+[c["gap"],c["cohort"],q.get("ise"),q["need_ise"],q.get("target_count_met"),
                        q["other"],q.get("auxiliary"),c["N"],s.get("K"),s.get("threshold_met"),
                        q["all_upper"],q.get("reached_bound"),", ".join(a["edits"]) if a else None,
                        *[s.get(k) for k in ("required","required_met","first_choices","approved_alternatives",
                            "open_count","teachers_used","hard_violations")],
                        raw.get("status"),q["diagnosis"],raw.get("candidate_s"),raw.get("runtime_s"),
                        r.get("audit_s"),raw.get("peak_mib"),DESIGN["evidence_type"]])
        if not a:
            continue
        for g in a["groups"]:
            groups.append(key+[g["axis"]," / ".join(g["labels"]),g["N"],g["K"],g["threshold_met"],
                            ", ".join(f"{k} × {v}" for k,v in g["reasons"].items())])
        for k,x in a["occupancy"].items():
            assigned.append(key+[k,r["packed"]["open"][k],x["assigned"],x["capacity"],x["capacity"]-x["assigned"]])
        for who in ("student","served","instructor"):
            for metric,v in a[who].items():
                levels.append(key+[who,metric,*[v[m] for m in ("n","mean","median","p90","p95","max","total")]])
        if a["comparison"]:
            for role in ("student","instructor"):
                comp=a["comparison"][role]
                for metric,v in comp["paired"].items():
                    pairs.append(key+["published" if mode=="flow" else "flow",role,comp["common"],metric,
                                      v["before"]["mean"],v["after"]["mean"],v["difference"]["median"],
                                      v["difference"]["p90"],v["difference"]["p95"],v["improved"],v["worse"]])
    edits=[["转场分钟","配对数","枚举总量","编辑班数","时间可行","相邻配对时间可行","最少编辑"]]
    for c in proof():
        for i,(a,b) in enumerate(zip(c["feasible"],c["printed_feasible"],strict=True)):
            edits.append([c["gap"],c["pairs"],c["assignments"],i,a,b,c["minimum"]])
    hours=[["课程","组件","投影次数","单次分钟","合计","一般参考","差额","结论边界"]]
    for h in contact():
        hours.append([h["course"],h["sections"],str(h["dates"]),str(h["durations"]),h["total"],
                      h["reference"],h["difference"],h["determination"]])
    return {"说明及来源":notes,"覆盖":main,"分组":groups,"班号容量":assigned,
            "师生负荷":levels,"师生逐人配对":pairs,"时刻证书":edits,"课时":hours}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--xlsx",type=Path,required=True)
    export_book(cli.parse_args().xlsx,sheets())
