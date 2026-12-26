"""Public accounting of the v8a coupled bounds and all conditional placements."""
from __future__ import annotations
from collections import defaultdict
from pathlib import Path
import argparse

from .observation import STUDY
from .portfolio_trial import ARCHIVE,CFG,validate,read
from .fleet_bounds import prepare
from .fleet_ledger import sequence
from .reserve_ledger import table


def rows(archive):
    summary=validate(archive)
    results=archive["result"]
    prev=prepare()
    timings=defaultdict(list)
    for entry in results["rounds"]:
        for attempt in entry["evaluated"]:
            timings[attempt["scenario_id"]].append(attempt)
    for tag,v in summary["source"].items():
        case=prev[tag]["95"]
        s=v["score"]
        runs=timings[tag]
        if (s["missing"]!=case["previous_missing"]+case["affected"]-s["recovered"]
                or s["recovered"]<case["required"]):
            raise ValueError("Different numerator or omitted prior placements")
        yield dict(scenario_id=tag,building=case["closed"],demand=case["demand"],capacity=case["capacity"],
              identity=case["identity"],affected=case["affected"],recovered=s["recovered"],
              required=case["required"],previous_missing=case["previous_missing"],missing=s["missing"],
              ordinary_room_only=case["restored_zero_extra"],new_loss_outside_affected=0,
              rooms_used=len(s["sizes"]),reserve_periods=s["reserved_periods"],sizes=sequence(s["sizes"]),
              source_round=v["source"],attempts=len(runs),failed=sum(a["score"] is None for a in runs),
              common_seats=summary["seats"],seats_lb=summary["lower"],rooms=len(summary["upper"]),
              trial_s=sum(a["check_s"]+a["elapsed_s"] for a in runs),
              verify_s=results["replays"][tag]["check_s"],assignment_sha256=s["assignment_hash"])


def progress_rows():
    for r in rows(read(ARCHIVE)):
        yield dict(school_id=STUDY["school_id"],term=STUDY["term"],scenario_id=r["scenario_id"],
            run_id=CFG["version"],evidence_type="public_simulation",coverage=r,
            runtime_s=r["trial_s"]+r["verify_s"],status="reference_only",pass_95=None,
            blocker="one_building_at_a_time_hypothetical_rooms_no_person_denominator",
            artifact_path="university/homewood/portfolio_results.json")


def sheets(archive):
    result=validate(archive)
    items=[]
    proofs=[]
    for number,row in enumerate(archive["result"]["rounds"],1):
        proposal=row["proposal"]
        attempts=row["evaluated"]
        items.append((number,sequence(proposal["vector"]),proposal["seats"],proposal["examined"],
                     len(attempts),sum(a["score"] is not None for a in attempts)))
        for a in attempts:
            c=a["certificate"]
            if c is None:
                continue
            cut=c["inequality"]
            text=" + ".join(f"{w} Y({q})" for q,w in cut["terms"])
            proofs.append((number,a["scenario_id"],text,cut["rhs"],c["excess"],c["unit"],
                           c["gross"],c["deducted"],c["local"],c["clocks"],a["proof"]))
    return {"读法":[("项目","说明"),("范围","固定 17 间，每次只发生一项关闭，目标为受损重复授课时段的 95%。"),
           ("真实状态","房间是假设的通用资源，课程人数不构成学生需求。未核对真实授课权、人员和设备。"),
           ("证书","Y(q) 是有至少 q 座的教室数。联立不等式的左边应不小于右边。负余量可排除当前候选。"),
           ("每轮","复用可容纳的已核验排法，其余另排。source_round=0 表示前轮排法。首试失败不会删除。"),
           ("下界",result["lower"]),("构造",result["seats"]),("统一位置",sequence(result["upper"])),
           ("归档",archive["hash"])],
           "七轮候选":[("轮次","降序座数","座位合计","枚举配置数","需要重新求解","本轮排成数"),*items],
           "不等式":[("轮次","情景","左侧","右侧","余量","约数","原始价","缺排扣除","本地成本","时刻数","证书摘要"),*proofs],
           "全部停楼":table(rows(archive))}


if __name__=="__main__":
    from ..reports import export_book
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--xlsx",type=Path,required=True)
    options=parser.parse_args()
    book=sheets(read(ARCHIVE))
    export_book(options.xlsx,book)
    print(book["七轮候选"][-1])
