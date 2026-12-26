"""Room-period ledger. Preserve the unrestricted and no-new-loss statements separately."""
from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path

from ..campus.runner import read
from .band_trial import ARCHIVE, PRIOR, DESIGN, validate
from .observation import STUDY
from .recovery_ledger import MEASURES,TRACK,table,confirm

LIMITS=DESIGN["thresholds"]


def cut_value(p):
    w,over,d=p["weighted_sum"],p["overcount"],p["unit"]
    if any(type(v) is not int or v<0 for v in (w,over,d)) or d==0 or p["lower"]!=max(0,(w-over+d-1)//d):
        raise ValueError("Invalid rounded proof")
    return p["lower"]


def verify_counts(item,score,earlier):
    safe=score["protected"]
    lower=cut_value(score["unrestricted"])
    closed=safe is not None
    if closed:
        all_loss,affected_loss=cut_value(safe["safe"]),cut_value(safe["affected"])
        missed=earlier["withdrawn"]["missing"]-item["affected"]
        if (safe["minimum_total"]!=max(all_loss,affected_loss)
            or safe["lost_affected"]!=max(affected_loss,all_loss-missed)
            or safe["recovery_ceiling"]!=item["affected"]-safe["lost_affected"]):
            raise ValueError("Invalid protected cap")
        confirm(item,dict(affected_pct=LIMITS["affected_pct"],new_losses=LIMITS["unaffected_lost"],
                          unaffected_moves=LIMITS["unaffected_moved"]))
    safe_eligible=closed and not item["unrelated_lost"]
    conditional=max(lower,safe["minimum_total"]) if safe_eligible else lower
    if (item["lower"]!=conditional or item["gap"]!=item["missing"]-conditional or item["gap"]<0 or
        item["exact_global"] is not (item["missing"]==lower) or
        item["exact_protected"] is not (safe_eligible and item["missing"]==conditional)):
        raise ValueError("Misreported bound or scope")


def records(archive,prior):
    rows=validate(archive,prior)["rows"]
    for row,old in zip(rows,prior["payload"]["rows"],strict=True):
        a,score,log=row["arm"],row["score"],row["log"]
        initial=old["score"]["policies"]
        safe=score["protected"] or {}
        for policy,item in score["policies"].items():
            verify_counts(item,score,initial)
            previous="protected" if policy=="recovery" else policy
            v=initial[previous]
            if log["hashes"][log["selection"][policy]]!=item["assignment_hash"]:
                raise ValueError("Plan key changed")
            yield dict(scenario_id=a["scenario_id"],demand=a["demand"],identity=a["identity"],capacity=a["capacity"],
                   closed=a["closed"],rooms=a["rooms"],seats=a["seats"],policy=policy,
                   **{k:item.get(k) for k in MEASURES+TRACK},prior_policy=previous,
                   prior_missing=v["missing"],prior_recovered=v.get("recovered"),
                   prior_unrelated_lost=v.get("unrelated_lost"),prior_unrelated_moved=v.get("unrelated_moved"),
                   lower_global=score["unrestricted"]["lower"],lower_protected=safe.get("minimum_total"),
                   recovery_ceiling=safe.get("recovery_ceiling"),conditional_lower=item["lower"],gap=item["gap"],
                   exact_global=item["exact_global"],exact_protected=item["exact_protected"],
                   selected=log["selection"][policy],panel_s=row["runtime_s"],check_s=row["check_s"],
                   peak_mib=row["peak_mib"],assignment_hash=item["assignment_hash"])


def progress_rows():
    archive=read(ARCHIVE)
    for entry in records(archive,read(PRIOR)):
        yield dict(school_id=STUDY["school_id"],term=STUDY["term"],scenario_id=entry["scenario_id"],
             run_id=DESIGN["version"]+"-"+entry["policy"],evidence_type=STUDY["evidence_type"],
             status="reference_only",blocker="room_periods_only_no_students",
             artifact_path="university/homewood/block_results.json",runtime_s=entry["panel_s"],
             coverage={**entry,"archive_hash":archive["hash"]})


def summaries(rows):
    groups=defaultdict(list)
    for e in rows:
        groups[bool(e["closed"]),e["policy"]].append(e)
    for (closed,policy),data in groups.items():
        def count(f):
            return sum(f(x) for x in data)
        yield ("停楼" if closed else "常态",policy,len(data),count(lambda x:x["exact_global"]),
               count(lambda x:x["exact_protected"]) if closed else None,
               count(lambda x:x["missing"]<x["prior_missing"]),count(lambda x:x["missing"]>x["prior_missing"]),
               count(lambda x:x["recovered"]>x["prior_recovered"]) if closed else None,
               count(lambda x:x["recovered"]<x["prior_recovered"]) if closed else None,
               count(lambda x:x["unrelated_lost"]>0) if closed else None,
               count(lambda x:x["target_met"] is True) if closed else None,
               count(lambda x:x["recovery_ceiling"]*100<95*x["affected"]) if closed else None)


def sheets(archive,prior):
    data=list(records(archive,prior))
    stages=[]
    for row in archive["payload"]["rows"]:
        for name,info in row["log"]["solves"].items():
            for index,step in enumerate([info.get("guide")]+info["repairs"]):
                if step:
                    stages.append((row["arm"]["scenario_id"],name,step.get("variant","guide"),step["status"],
                                   step.get("elapsed_s"),step.get("solver_s"),step.get("missing"),
                                   step.get("variables"),step.get("constraints"),step.get("conflicts")))
    return {
        "口径":[("范围","解释"),
          ("单位","Homewood 重复授课时段。每项必须用同一间房覆盖有效日期。不代表人数或学生恢复。"),
          ("对照","全局对第三轮全局。保护与恢复优先均对第三轮保护，停楼受损集合始终沿用第三轮常态。"),
          ("界限","exact_global 只判定总遗漏数达到无保护下界。exact_protected 只在未新增损失时判定保护下界。"),
          ("选择","protected 先减少总遗漏，recovery 先恢复受损，global 允许新增损失。故后者也可能无损失。"),
          ("目标","受损时段恢复至少 95%，未受损零损失且零移动。recovery_ceiling 仅约束不新增损失的策略。"),
          ("资源","使用同一场地清单和日期，不计大学未授权使用权。一个情景不同策略共用一次计算，不相加。"),
          ("上轮 SHA-256",prior["hash"]),("本轮 SHA-256",archive["hash"])],
        "汇总":[("分组","策略","情景数","达全局下界","达保护下界","遗漏减少","遗漏增加","恢复增加","恢复减少",
                "有新增损失","应急目标满足","无损失时恢复上限低于目标"),*summaries(data)],
        "常态":table(x for x in data if not x["closed"]),
        "停楼":table(x for x in data if x["closed"]),
        "计算":[("情景","策略","阶段","状态","经过秒","引擎秒","遗漏","变量","约束","冲突"),*stages]}


if __name__=="__main__":
    from ..reports import export_book
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--xlsx",type=Path,required=True)
    args=parser.parse_args()
    result=sheets(read(ARCHIVE),read(PRIOR))
    export_book(args.xlsx,result)
    for r in result["汇总"]:
        print(*r)
