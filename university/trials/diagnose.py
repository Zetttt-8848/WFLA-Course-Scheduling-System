"""Complete method-level, group-level and paired records derived from public certificates."""
from __future__ import annotations
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import argparse
import csv
import json
import zipfile

from ..campus.protocol import cohort,digest,group_counts
from ..campus.runner import read
from ..reports import export_book
from .archive import stored,observations,require,VERSION,validate_index
from .registry import schools,variant
from .cuts import Relaxation

RUNNER=Path("output/research")/VERSION
FIELDS=("school","split","scenario","method")
OUTCOMES=("N","K","hard_violations","status","runtime_s","student_load_p95","instructor_load_p95")
SUPPLY=("solver","required_rate","primary_rate","alternative_rate","open_count","candidate_sections",
        "teachers_used","groups_below","threshold_met","peak_mib")
EMERGENCY=("incumbent_N","incumbent_K","new_N","new_K","affected","recovered","recovery_rate",
           "restored_late","newly_unserved","changed_sections","previously_unaffected_students_changed",
           "previously_unaffected_instructors_changed","recovery_s","within_deadline","within_change_limit",
           "recovery_ok","combined_threshold")
ENDPOINTS=("mean","median","p90","p95","max")


def dump(o):
    return json.dumps(o,ensure_ascii=False,separators=(",",":"),allow_nan=False)


def _group_rows(d,a,context):
    if a and a.get("valid"):
        return a["groups"]
    people=cohort(d)[0]
    unknown={u:dict(complete=None) for u in people}
    return [dict(axis=g["axis"],labels=g["labels"],N=g["N"],K=None,rate=None,
                 threshold_met=None,reasons=None)
            for g in group_counts(people,unknown,context.get("affected",()))]


def diagnose(row,proof):
    c=row["coverage"]
    if proof["blocked"]:
        return "mandatory_supply_contradiction"
    if row["K"] is None:
        return "no_safe_withdrawal" if c.get("solver")=="NO_SAFE_PLAN" else "no_solution_"+str(c.get("solver"))
    if row["hard_violations"]!=0:
        return "invalid"
    if proof["proof"]=="conflict_or_capacity":
        return "upper_below_threshold"
    if not c.get("threshold_met"):
        return "below_unproved" if 100*row["K"]<95*row["N"] else "time_or_memory"
    if c.get("combined_threshold") is False:
        if not c.get("within_deadline"):
            return "recovery_time_or_memory"
        if c.get("victim_threshold") is False:
            return "victim_gap"
        if not c.get("within_change_limit"):
            return "too_many_section_changes"
        return "collateral_loss"
    if c["groups_below"]:
        return "subgroup_gap"
    return "sample_only"


def casebook(key,out=RUNNER):
    payload,expected=stored(key)
    folder=Path(out)/key
    folder.mkdir(exist_ok=True,parents=True)
    groups=[]
    pairs=[]
    impact=[]
    observations_table=[]
    checked=[]
    proofs={}
    for row,detail in observations(payload):
        checked.append(row)
        c=row["coverage"]
        scenario=row["scenario_id"]
        prefix=[key,variant(key),scenario,c["method"]]
        if not detail:
            continue
        d,a=detail["document"],detail["audit"]
        delta=detail.get("change",{})
        if scenario not in proofs:
            proofs[scenario]=Relaxation(d).certificate()
        proof=proofs[scenario]
        require(proof["input_hash"]==c["input_hash"],"Proof input drift")
        if row["K"] is not None:
            require(proof["K_upper"] is not None and row["K"]<=proof["K_upper"],"Invalid upper bound")
        for g in _group_rows(d,a,detail.get("context",{})):
            groups.append(prefix+[g["axis"]," | ".join(g["labels"]),g["N"],g["K"],g["rate"],
                                  g["threshold_met"],dump(g["reasons"]) if g["reasons"] else ""])
        if delta:
            impact.append(dict(strategy=c["method"],scenario=scenario,change=delta))
        worst=c.get("worst") or {}
        observations_table.append(prefix+[row.get(k) for k in OUTCOMES]+[c.get(k) for k in SUPPLY]+
            [worst.get("axis")," | ".join(worst.get("labels",[])),worst.get("N"),worst.get("K"),
             proof["K_upper"],diagnose(row,proof)]+[delta.get(k) for k in EMERGENCY])
        for other,x in detail.get("compared",{}).items():
            for role in ("student","instructor"):
                entry=x[role]
                for metric,y in entry["paired"].items():
                    stats=[entry["all_before"][metric],entry["all_after"][metric],
                           y["before"],y["after"],y["difference"]]
                    pairs.append(prefix+[other,x["K_before"],x["K_after"],len(x["lost"]),
                        len(x["mandatory_losses"]),x["no_loss_guard"],x["both_primary_improved"],role,
                        metric,entry["common"],y["difference"]["n"],y["worse"],y["improved"]]+
                        [s[v] for s in stats for v in ENDPOINTS])
    require(validate_index(key,checked)==expected,"Summaries differ after per-person replay")
    for name,content in (("groups",groups),("pairs",pairs),("impact",impact),("scores",observations_table),
                         ("proofs",proofs)):
        (folder/(name+".json")).write_text(dump(content)+"\n",encoding="utf8",newline="\n")
    return key,len(checked),len(groups),len(pairs),Counter(r["proof"] for r in proofs.values())


def tabular(rows):
    for row in rows:
        yield [("'"+s if isinstance(s,str) and s.lstrip().startswith(("=","+","-","@")) else s) for s in row]


def export(keys,folder=RUNNER):
    scores=[list(FIELDS+OUTCOMES+SUPPLY+("worst_axis","worst","worst_N","worst_K","K_upper","diagnosis")+EMERGENCY)]
    pair_header=list(FIELDS)+["reference","before_K","after_K","lost","mandatory_losses","guard",
                  "both_improved","side","metric","active_both","measurable","worse","improved"]+[
                  subset+"_"+point for subset in ("all_before","all_after","common_before","common_after","delta")
                  for point in ENDPOINTS]
    pairs=[pair_header]
    summary=[["学校","分组","方案","常态 N","完整 K","违规","低于线的组","学生峰值 P95","教师峰值 P95",
              "求解秒","限制","诊断"]]
    repairs=[["学校","分组","策略","规定事件","有解","覆盖和恢复均达标","存在直接受损者","受损组达到恢复线",
              "硬性资源矛盾","人数上界低于门槛","仍未排除改进可能","退化人数合计"]]
    cuts=[["学校","分组","场景","N","算术目标","人数上界","上界结论","硬性矛盾","最紧的单项","证据哈希"]]
    gh=list(FIELDS)+["axis","labels","N","K","rate","threshold_met","reasons"]
    with (folder/"groups.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(gh)
        for key in keys:
            base=folder/key
            writer.writerows(tabular(read(base/"groups.json")))
            rows=read(base/"scores.json")
            scores.extend(rows)
            pairs.extend(read(base/"pairs.json"))
            allrows=[dict(zip(scores[0],r,strict=True)) for r in rows]
            for r in allrows:
                if r["scenario"]=="normal":
                    summary.append([key,variant(key),r["method"],r["N"],r["K"],r["hard_violations"],
                        r["groups_below"],r["student_load_p95"],r["instructor_load_p95"],
                        r["runtime_s"],r["solver"],r["diagnosis"]])
            for how in ("none","local","global"):
                cells=[r for r in allrows if r["method"]==how and r["scenario"]!="all_teaching_sites_closed"]
                repairs.append([key,variant(key),how,len(cells),sum(r["K"] is not None for r in cells),
                    sum(bool(r["combined_threshold"]) for r in cells),sum(bool(r["affected"]) for r in cells),
                    sum(bool(r["affected"]) and 100*(r["recovered"] or 0)>=95*r["affected"] for r in cells),
                    sum(r["diagnosis"]=="mandatory_supply_contradiction" for r in cells),
                    sum(r["K_upper"] is not None and 100*r["K_upper"]<95*r["N"] for r in cells),
                    sum(not r["combined_threshold"] and r["K_upper"] is not None and
                        100*r["K_upper"]>=95*r["N"] for r in cells),sum(r["newly_unserved"] or 0 for r in cells)])
            for scenario,r in read(base/"proofs.json").items():
                unit=r["units"][0] if r.get("units") else {}
                cuts.append([key,variant(key),scenario,r["N"],r["target"],r["K_upper"],r["proof"],
                             dump(r["blocked"]) if r["blocked"] else None,
                             "/".join([unit["course"],unit["component"]]) if unit else None,digest(r)])
    for path,table in (("scores.csv",scores),("paired.csv",pairs)):
        with (folder/path).open("w",encoding="utf-8-sig",newline="") as f:
            csv.writer(f).writerows(tabular(table))
    book=folder/"review.xlsx"
    legend=[["范围","读表提示"],["证据","全部为合成压力测试。没有真实全校分母，任何一行都不能认证该校。"],
        ["人群","每个学校的同一虚拟名册按人去重。双专业学生可能同时属于多个组。"],
        ["空白","无有效方案时不能把获配人数填零。没人受损时恢复率无定义。"],
        ["应急","21 个规定事件逐一评判。全停用为额外极端情景，一并列入运行明细。"],
        ["上界","放宽后的必要条件。上界低于目标可证原条件下无法达标，否则不代表可行。"],
        ["舒适度","双方峰值均为单人单日最大课堂强度分钟，数值低为好。差值等于后减前。"],
        ["配对","共同获配的学生与两次均上课的教师另算。均值、中位数及 P90、P95 与最差值均保留。"],
        ["明细","groups.csv 含全部组与缺课原因。paired.csv 含其他体验指标。各校 impact.json 含匿名变动。"]]
    export_book(book,{"说明":legend,"常态":summary,"规定应急":repairs,"逐场景上界":cuts,
                      "全部运行":scores,"峰值配对":[pairs[0],*[r for r in pairs[1:] if r[12]=="peak"]]})
    with zipfile.ZipFile(folder/"details.zip","w",compression=zipfile.ZIP_DEFLATED) as z:
        for path in [folder/"groups.csv",folder/"scores.csv",folder/"paired.csv",book,
                     *[folder/key/(s+".json") for key in keys for s in ("impact","proofs")]]:
            z.write(path,path.relative_to(folder))
    return len(scores)-1,len(pairs)-1


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--split",choices=("development","transfer"))
    cli.add_argument("--out",type=Path,default=RUNNER)
    cli.add_argument("--workers",type=int,default=1)
    args=cli.parse_args()
    keys=schools(args.split)
    if not 1<=args.workers<=6:
        cli.error("Use 1..6 workers")
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        jobs=[pool.submit(casebook,k,args.out) for k in keys]
        for job in jobs:
            print(*job.result(),flush=True)
    print("Certified source rows, comparisons",*export(keys,args.out))


if __name__=="__main__":
    main()
