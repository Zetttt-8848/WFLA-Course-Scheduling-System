"""Unified v7 minima. Preserve both previous witnesses and pre-closure losses."""
from __future__ import annotations

import argparse
from pathlib import Path
from collections import defaultdict

from ..campus.runner import read
from .observation import STUDY
from .color_trial import ARCHIVE,DESIGN,validate,RANK,PREVIOUS,PRIOR
from .reserve_ledger import records as earlier,table


def rows(report):
    patch={x["arm"]["scenario_id"]:x for x in validate(report)["rows"]}
    for old in earlier(read(RANK),read(PREVIOUS),read(PRIOR)):
        name=old["scenario_id"]
        override=patch.get(name) if old["target_percent"]==95 else None
        if bool(override)!=bool(old["unclosed_gap"]):
            raise ValueError("Missing residual")
        witness=override and override["score"]
        upper=witness["additional_rooms"] if witness else old["upper"]
        restore=witness["recovered"] if witness else old["recovered"]
        sizes=witness["capacities"] if witness else (
              [int(s) for s in old["capacities"].split(" / ")] if old["capacities"] else [])
        if (len(sizes)!=upper or any(not 0<c<=460 for c in sizes) or
            not old["refined_lower"]<=upper<=old["upper"] or
            restore<old["required"] or restore>old["affected"]):
            raise ValueError("Invalid room cost or service")
        yield dict(scenario_id=name,capacity=old["capacity"],closed=old["closed"],demand=old["demand"],
            identity=old["identity"],target=old["target_percent"],periods=old["periods"],
            previous_missing=old["previous_missing"],affected=old["affected"],
            restored_zero_extra=old["restored_without_expansion"],required=old["required"],recovered=restore,
            missing=old["affected"]-restore+old["previous_missing"],v5_count=old["upper"],
            v5_restored=old["recovered"],lower=old["refined_lower"],upper=upper,exact=old["refined_lower"]==upper,
            seats_in_witness=sum(sizes),capacities=" / ".join(str(n) for n in sizes),searched=bool(override),
            assignment_hash=witness["assignment_hash"] if witness else old["assignment_hash"],
            elapsed_s=override["elapsed_s"] if override else None,check_s=override["check_s"] if override else None)


def fleet(rows):
    """A sufficient inventory for one incident at a time. No seat-minimality claim."""
    for target in (95,100):
        group=[x for x in rows if x["target"]==target]
        profiles=[[int(q) for q in x["capacities"].split(" / ") if q] for x in group]
        for p in profiles:
            p.sort(reverse=True)
        count=max(map(len,profiles))
        upper=[max(p[i] for p in profiles if len(p)>i) for i in range(count)]
        if any(any(a>b for a,b in zip(p,upper)) for p in profiles):
            raise ValueError("Inventory cannot host one witness")
        yield dict(target=target,scenarios=len(group),minimum_count_lower=max(x["lower"] for x in group),
               room_count_upper=count,total_witness_seats=sum(upper),sizes=" / ".join(map(str,upper)),
               count_exact=max(x["lower"] for x in group)==count)


def progress_rows():
    report=read(ARCHIVE)
    for x in rows(report):
        yield dict(school_id=STUDY["school_id"],term=STUDY["term"],scenario_id=x["scenario_id"],
              run_id=DESIGN["version"]+"-target"+str(x["target"]),evidence_type="public_simulation",
              coverage=dict(**x,archive_hash=report["hash"]),runtime_s=x["elapsed_s"],status="reference_only",
              blocker="fixed_base_periods_and_virtual_rooms_no_students",
              artifact_path="university/homewood/color_results.json")


def sheets(report):
    entries=list(rows(report))
    return {"口径":[("项目","范围"),("单位","重复授课时段，实际排课权限和学生影响未验证。额外教室是假设成本。"),
           ("策略","严格本地修复。原有未排项不动，未受损项原地不动。沿用第三轮常态和第五轮恢复目标。"),
           ("追试","只计算已有上下界相差一间的 9 项，其他为已复核见证。追试不改变前轮结果。"),
           ("教室数","lower 是独立下界，upper 是有同室跨日安排的构造数。相等时才称最少。"),
           ("统一备用","各次只发生一种情景。各见证的备用室按容量降序逐列取最大，构成一份通用可行上限。"),
           ("座位","未证总座位最少，更未考虑真实房屋的可达性、许可、设备和建造条件。"),
           ("v7 SHA-256",report["hash"])],
           "备用室方案":table(fleet(entries)),"九次改进":table(r for r in entries if r["searched"]),
           "全部目标":table(entries)}


if __name__=="__main__":
    from ..reports import export_book
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--xlsx",type=Path,required=True)
    opts=cli.parse_args()
    result=sheets(read(ARCHIVE))
    export_book(opts.xlsx,result)
    for r in result["备用室方案"]:
        print(*r)
