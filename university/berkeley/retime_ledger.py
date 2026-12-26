"""Separate preflight exclusions, checked witnesses, proof gaps and stakeholder metrics."""
from __future__ import annotations

import argparse
from pathlib import Path

from .econ_ledger import table
from .retime_grid import CFG, clock, design
from .retime_run import read, replay, ARCHIVE, PARENT, baselines

ARTIFACT = "university/berkeley/retime_results.json"


def flat(x):
    s = x["score"] or {}
    p = x["proof"]
    t = s.get("teachers") or x["teacher"] or {}
    h = s.get("student",{})
    a = p.get("continuity",{})
    pair = next((v for v in s.get("groups",[]) if set(v["courses"])=={"ECON 101A","ECON 140"}),{})
    teacher_peak = t.get("metrics",{}).get("peak",{}).get("after",{}).get("p95")
    return dict(case=x["case"],trial=x["trial"],policy=x["mode"],status=x["log"]["status"],
                retained_upper=a.get("upper"),proven_loss=a.get("impossible"),
                N=s.get("N"),before=s.get("original",a.get("required")),K=s.get("K"),added=s.get("added"),
                added_upper=p.get("added",{}).get("upper"),lex_gap=p.get("lex",{}).get("gap"),
                simulated_target=s.get("met"),groups_below=s.get("groups_below"),pair_N=pair.get("N"),
                pair_K=pair.get("K"), worst=" + ".join(s.get("worst",{}).get("courses",[])) or None,
                worst_K=s.get("worst",{}).get("K"),worst_N=s.get("worst",{}).get("N"),
                original_harmed=h.get("harmed"), changed_ids=s.get("changed_ids"),
                changed_discussions=s.get("changed_discussions"),changed_lecture=s.get("changed_lecture"),
                changed_days=s.get("changed_days"),student_p95=s.get("student_peak",{}).get("p95"),
                teacher_p95=teacher_peak,teacher_harmed=t.get("harmed"),teacher_changed=t.get("changed"),
                classroom_labels_missing=t.get("missing"),registrations_units=s.get("served_credits"),
                violations=s.get("hard_violations"),runtime_s=x["log"]["total_s"],audit_s=x["check_and_proof_s"],
                memory_mib=x["process_peak_mib"],assignment=s.get("assignment_hash"))


def progress_rows():
    common=dict(school_id=CFG["school_id"],term=CFG["term"],artifact_path=ARTIFACT,
                pass_95=None,evidence_type=CFG["evidence_type"])
    for key, info in design().items():
        yield dict(**common, scenario_id="preflight-"+key,run_id=CFG["version"]+"-screen",
              coverage=dict(admitted=info["admitted"],reasons=info["reasons"]),
              status="screened",blocker="timing_check_only" if info["admitted"] else "excluded_by_fixed_constraints")
    originals = {case["scenario_id"]:case["N"] for case,_ in baselines(read(PARENT),False)}
    for row in replay(read(ARCHIVE),full=False):
        v=flat(row)
        yield dict(**common,scenario_id=v["case"]+"-"+v["trial"],run_id=CFG["version"]+"-"+v["policy"],
                N=originals[v["case"]],K=v["K"],hard_violations=v["violations"],
                student_load_p95=v["student_p95"],instructor_load_p95=v["teacher_p95"],
                status="simulation_checked" if v["K"] is not None else "no_witness",
                runtime_s=v["runtime_s"],coverage={k:v[k] for k in ("before","status","retained_upper",
                     "proven_loss","added","added_upper","lex_gap","simulated_target","groups_below",
                     "pair_N","pair_K","original_harmed","teacher_harmed","changed_ids","changed_discussions")},
                blocker="synthetic_pairs_unconfirmed_lecture_and_final_retiming")


def clocks():
    for key, info in design().items():
        for x in info["pair"]:
            f = x["final"]
            yield dict(clock_pair=key,admitted=info["admitted"],course=x["course"],ccn=x["ccn"],
                   periods=" | ".join(x["terms"]),days=x["days"],room_start=clock(x["start"]),
                   end=clock(x["room_end"]),room=x["room"],meetings=len(x["dates"]),minutes=x["contact"],
                   final_date=f["date"],exam_start=clock(f["start"]),exam_end=clock(f["end"]),
                   rooms=" | ".join(f["rooms"]),reasons=" | ".join(info["reasons"].get(x["ccn"],[])),
                   untimed=" | ".join(map(str,x["untimed_other"])),
                   overlapped_discussions=" | ".join(map(str,x["own_discussions"])))


def book(archive):
    groups=[]
    pairs=[]
    proof=[]
    rows=[]
    sizes = {case["scenario_id"]:case["N"] for case,_ in baselines(read(PARENT),False)}
    for x in replay(archive):
        v=flat(x)
        v["N"]=sizes[v["case"]]
        rows.append(v)
        key=(v["case"],v["trial"],v["policy"])
        s=x["score"]
        for bound,entry in x["proof"].items():
            if isinstance(entry,dict):
                for ccn,weight in sorted(entry["prices"].items()):
                    proof.append((*key,bound,ccn,weight,x["proof"]["denominator"],entry["upper"]))
        if s is None:
            continue
        for g in s["groups"]:
            groups.append((*key," + ".join(g["courses"]),g["N"],g["before"],g["K"],g["missing"],
                          g["met"],g["legal_choices"]))
        for who in ("student","teachers"):
            for name,h in s[who]["metrics"].items():
                for phase in ("before","after","delta"):
                    d=h[phase]
                    pairs.append((*key,who,name,phase,d["n"],d["mean"],d["median"],d["p90"],d["p95"],
                                  d["maximum"],h["better"],h["worse"]))
    keys=("样本","时钟组合","保护")
    return {"口径":[("项目","说明"),
        ("研究对象","UC Berkeley 2026 秋 ECON 公开页面校准的仿真。18 个样本是同一边际数的不同重建，不能相加。"),
        ("筛选","两门课每组各一行，含印刷时段对照。不增加出勤课时、房间及名额。未确认其他院系占用、期末座位或改期授权。"),
        ("学生","保护原有全部获配身份。课堂峰值为最高单日授课分钟，长课至少 75 分钟、相邻间隔少于 20 分钟。其余指标保留原始方向。"),
        ("教师","仅按可识别任教标签的已知课内时间。同人出现多次课段按日汇总。无完整备课与批改数据。"),
        ("可行性","新增上界是整数价格证书上界。lex_gap 为零才用价格确认三级目标最优。无解行以 retained_upper 审核不可保留人数。"),
        ("其他空值","未发生联选、校方未给出、没有可复核方案或指标不适用。未计算的 K 不填零。"),
        ("复算","python -m university.berkeley.retime_run verify"),("SHA-256",archive["hash"])],
        "时段筛选":table(clocks()),"运行对照":table(rows),
        "逐个需求组":[(*keys,"课程","N","原获配","新获配","缺口","仿真达到95","可用路线"),*groups],
        "逐人配对统计":[(*keys,"角色","指标","比较","共同人数","均值","中位数","P90","P95","最大值","下降人数","上升人数"),*pairs],
        "整数价格":[(*keys,"界限","CCN","整数价格","分母","上界"),*proof]}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--xlsx",type=Path)
    args=cli.parse_args()
    data=read(ARCHIVE)
    if args.xlsx:
        from ..reports import export_book
        export_book(args.xlsx,book(data))
    for item in replay(data,full=False):
        r=flat(item)
        print(r["case"],r["trial"],r["policy"],r["K"],r["added"],r["original_harmed"],r["lex_gap"])
