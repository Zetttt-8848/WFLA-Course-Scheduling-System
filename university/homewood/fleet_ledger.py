"""Lower and feasible common seat profiles. No student denominator in a room trial."""
from __future__ import annotations

import argparse
from pathlib import Path

from ..campus.runner import read
from .observation import STUDY
from .reserve_ledger import table
from .fleet_bounds import ARCHIVE as BOUNDS, DESIGN, prepare
from .fleet_trial import ARCHIVE, validate


def sequence(items):
    return " / ".join(map(str,items))


def rows(archive):
    result = validate(archive)
    data = prepare()
    cuts = {r["scenario_id"]:r for r in read(BOUNDS)["payload"]["rows"]}
    for row in archive["payload"]["rows"]:
        tag,p=row["scenario_id"],row["goal"]
        record=data[tag][p]
        score=row["score"]
        trial=result[p]
        last=row["log"][-1]
        status="reused" if row["reuse"] else list(last.values())[-1]["status"]
        yield dict(scenario_id=tag,target=int(p),building=record["closed"],demand=record["demand"],
              identity=record["identity"],capacity=record["capacity"],affected=record["affected"],
              previous_missing=record["previous_missing"],required=record["required"],
              restored_with_no_additions=record["restored_zero_extra"],v7_count=record["upper"],
              recovered=score["recovered"],missing=score["missing"],newly_missing_undamaged=0,
              reserved_periods=score["reserved_periods"],rooms_used=len(score["sizes"]),
              profiles_tested=cuts[tag]["levels"],own_floor=sequence(cuts[tag]["profile"][p]),
              v7_sizes=record["capacities"],v8_sizes=sequence(score["sizes"]),
              used_previous=row["reuse"],retained_after_failure=row["fallback"],trial_status=status,
              common_rooms=len(trial["upper"]),minimum_floor=trial["necessary"],sufficient=trial["seats"],
              threshold_profile_attained=trial["exact"],solve_s=row["solve_s"],check_s=row["check_s"],
              limits_s=cuts[tag]["runtime_s"],assignment_sha256=score["assignment_hash"])


def progress_rows():
    for r in rows(read(ARCHIVE)):
        yield dict(school_id=STUDY["school_id"],term=STUDY["term"],scenario_id=r["scenario_id"],
              run_id=DESIGN["version"]+"-target"+str(r["target"]),evidence_type="public_simulation",
              coverage=r,runtime_s=r["solve_s"]+r["check_s"],status="reference_only",pass_95=None,
              blocker="recurring_period_repair_not_person_recovery_conditional_space",
              artifact_path="university/homewood/fleet_results.json")


def sheets(archive):
    summary=validate(archive)
    items=list(rows(archive))
    overview=[]
    profiles=[]
    for p,t in summary.items():
        overview.append((int(p),len(t["upper"]),DESIGN["prior_total_seats"][p],t["necessary"],
                         t["seats"],t["exact"],t["reused"],t["unresolved"]))
        for j,(a,b) in enumerate(zip(t["lower"],t["upper"],strict=True),1):
            profiles.append((int(p),j,a,b))
    return {"说明":[("项目","解释"),("范围","Homewood 公开班次模拟。180 次独立停楼，受损对象为跨日重复的授课时段。"),
        ("分母","保留关闭前缺排。只计算原已排入关闭楼宇的时段。未受损项均留原位。同一项全学期使用一间房。"),
        ("数量","统一房间数取 v7 的必要且足够数。每次允许使用其中任意子集，不要求各情景仍使用最少间数。"),
        ("座数","一套按容量从大到小排列的假想教室。各情景不会同时发生。逐列下界可能无法同时取得。"),
        ("回退","试排下界失败时沿用 v7 已有安排。sufficient 由全部具体排法逐列取最大确认。"),
        ("时间","solve_s 与 check_s 按目标记录。limits_s 为每次停楼两个目标共同计算的界限时间，不能重复累加。"),
        ("未核数据","无实际学生、授课权、空闲教室、通勤与设备核准。高恢复率不代表学生获课率。"),
        ("界限摘要",read(BOUNDS)["hash"]),("排房摘要",archive["hash"])],
        "统一教室":[("时段目标","最少间数","前版足够座数","座数下界","当前足够座数","已经证明最少","原排法可用","回退数"),*overview],
        "逐间对照":[("时段目标","容量次序","最低座数","构造座数"),*profiles],
        "逐情景结果":table(items)}


if __name__=="__main__":
    from ..reports import export_book
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--xlsx",type=Path,required=True)
    args=cli.parse_args()
    book=sheets(read(ARCHIVE))
    export_book(args.xlsx,book)
    for r in book["统一教室"]:
        print(*r)
