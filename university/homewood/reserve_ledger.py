"""Keep v5 and v6 bounds separate and attach each to its independent full date witness."""
from __future__ import annotations

import argparse
from pathlib import Path
from collections import defaultdict

from ..campus.runner import read
from .reserve_refine import ARCHIVE,PREVIOUS,PRIOR,VERSION,validate
from .reserve_grid import DESIGN
from .recovery_ledger import table
from .observation import STUDY


def records(current,previous,prior):
    v6=validate(current,previous,prior)
    for refinement,old in zip(v6["rows"],previous["payload"]["rows"],strict=True):
        a,s=old["arm"],old["score"]
        for label,detail in s["targets"].items():
            adjusted=refinement["targets"][label]
            proof=detail["proof"]
            more=detail["additional_rooms"]
            sizes=detail["attained_capacities"]
            yield dict(scenario_id=a["scenario_id"],demand=a["demand"],identity=a["identity"],
                capacity=a["capacity"],closed=a["closed"],retained_rooms=a["rooms"],
                seats=a["seats"],periods=s["periods"],previous_missing=s["preexisting_missing"],
                unchanged_placed=s["unchanged_placed"],lost_rooms=s["lost_rooms"],affected=s["affected"],
                restored_without_expansion=s["directly_restored"],no_local_room=s["no_local_room"],
                target_percent=int(label),required=detail["minimum_required"],allowed=proof["allowance"],
                recovered=detail["recovered"],remaining=detail["unsupported_affected"],
                original_lower=proof["lower"],refined_lower=adjusted["lower"],upper=more,
                original_exact=proof["lower"]==more,refined_exact=adjusted["lower"]==more,
                unclosed_gap=more-adjusted["lower"],seats_attained=sum(sizes),
                capacities=" / ".join(str(k) for k in sizes),reserve_uses=detail["overflow_periods"],
                missing_after=detail["assigned"]["missing"],weighted_deficit=proof["weighted_deficit"],
                total_weights=proof["total_weights"],old_penalty=adjusted["previous_penalty"],
                penalty=adjusted["penalty"],pivot=adjusted["threshold"],v5_s=old["runtime_s"],
                verified_s=old["check_s"],peak_mib=old["peak_mib"],v6_s=refinement["runtime_s"],
                proof_hash=proof["hash"],assignment_hash=detail["assigned"]["assignment_hash"])


def progress_rows():
    prior,previous,current=read(PRIOR),read(PREVIOUS),read(ARCHIVE)
    for r in records(current,previous,prior):
        for mode,source,version in (("original",previous,DESIGN["version"]),("refined",current,VERSION)):
            lower=r[mode+"_lower"]
            payload={k:v for k,v in r.items() if k not in ("refined_lower","refined_exact","unclosed_gap",
                                                           "v6_s","pivot","penalty","old_penalty")}
            if mode=="refined":
                payload.update(v6_s=r["v6_s"],pivot=r["pivot"],penalty=r["penalty"],old_penalty=r["old_penalty"])
            payload.update(lower=lower,gap=r["upper"]-lower,exact=lower==r["upper"],archive_hash=source["hash"])
            yield dict(school_id=STUDY["school_id"],term=STUDY["term"],scenario_id=r["scenario_id"],
                       run_id=f"{version}-target{r['target_percent']}",evidence_type="public_simulation",
                       coverage=payload,runtime_s=r["v5_s" if mode=="original" else "v6_s"],status="reference_only",
                       blocker="hypothetical_additional_rooms_period_recovery_only",
                       artifact_path="university/homewood/"+(PREVIOUS if mode=="original" else ARCHIVE).name)


def compare(rows):
    grouped=defaultdict(list)
    for x in rows:
        grouped[x["target_percent"]].append(x)
    for goal,r in grouped.items():
        yield (goal,len(r),sum(100*x["restored_without_expansion"]>=goal*x["affected"] for x in r),
           sum(x["original_exact"] for x in r),sum(x["refined_exact"] for x in r),
           sum(x["refined_lower"]>x["original_lower"] for x in r),min(x["refined_lower"] for x in r),
           max(x["refined_lower"] for x in r),max(x["upper"] for x in r),max(x["unclosed_gap"] for x in r))


def sheets(current,previous,prior):
    data=list(records(current,previous,prior))
    stages=[]
    for row in previous["payload"]["rows"]:
        for target,s in row["log"].items():
            for t in s["tests"]:
                sub=t.get("solve",{})
                stages.append((row["arm"]["scenario_id"],int(target),t["extra"],t.get("name"),
                               sub.get("status"),sub.get("elapsed_s"),sub.get("engine_s"),sub.get("variables"),
                               sub.get("branches"),sub.get("conflicts")))
    return {"说明":[("项目","界定"),
             ("对象","180 个 Homewood 单栋停用。每项分别测试受损重复时段恢复至少 95% 和 100%，不涉及学生计分。"),
             ("基线","使用第三轮原始常态。全部无关时段原位保留。原本就未安排的时段仍在分母和结果中。"),
             ("资源","原资源局部恢复保留。额外教室为假设整学期可用，不代表学校拥有或已获批，每间至多 460 席。"),
             ("界限","upper 为实际构造数，original_lower 与 refined_lower 是同一证据的两种整数下界。上下界相等才称最少。"),
             ("容量","capacities 逐间列出在该见证上分配的最大班额，不证明总座位最优。不同情景不同时发生。"),
             ("用时","每情景的两个目标共享原始运行与复核时间。v6_s 只更新证据投影和下界，不是排课耗时。"),
             ("v5 SHA-256",previous["hash"]),("v6 SHA-256",current["hash"])],
            "比较":[("恢复百分比","情景","零增量满足","原下界取等","新下界取等","下界提高","最小下界","最大下界",
                    "最大构造数","最大差距"),*compare(data)],
            "逐情景":table(data),
            "有差距":table(x for x in data if x["unclosed_gap"]),
            "逐次尝试":[("情景","目标","追加房间","采用","整数求解状态","经过秒","引擎秒","变量","分支","冲突"),*stages]}


if __name__=="__main__":
    from ..reports import export_book
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--xlsx",type=Path,required=True)
    opts=cli.parse_args()
    book=sheets(read(ARCHIVE),read(PREVIOUS),read(PRIOR))
    export_book(opts.xlsx,book)
    for r in book["比较"]:
        print(*r)
