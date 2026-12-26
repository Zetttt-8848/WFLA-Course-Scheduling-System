"""Two levels of audit. Recount every saved ledger for progress, replay all constraints for reports."""
import argparse
import json
from collections import Counter
from pathlib import Path

from .registration import DESIGN, ROOT, SCHOOL, cases, arms, inputs
from .instance import build,tag,pairs
from .experiments import identity,replay
from .congestion import prove
from ..campus.protocol import digest,at_least
from ..campus.metrics import comparison,measure
from ..reports import export_book

DATA=ROOT/"results.jsonl"


def load(path=DATA):
    lines=iter(Path(path).read_text("utf8").splitlines())
    for c in cases():
        for mode,ws,wt in arms(c):
            item=json.loads(next(lines,"null"))
            if not item or item["name"]!=identity(c,mode,ws,wt) or item["design_hash"]!=digest(DESIGN):
                raise ValueError("Missing, changed or out-of-order trial")
            yield c,mode,ws,wt,item
    if next(lines,None) is not None:
        raise ValueError("Extra trial")


def recount(groups,c,item):
    """Recover individual allocations in ID order without using the solver or its routes."""
    plan=item["plan"]
    summary=item["summary"]
    if summary["N"]!=len(groups)*c["each"] or summary["pass_95"] is not None:
        raise ValueError("Changed denominator or evidence type")
    if not plan or summary["hard_violations"]!=0:
        return
    people=sorted((f"W{g['fig'].zfill(2)}-{i+1:02d}",g) for g in groups for i in range(c["each"]))
    achievements=Counter()
    used=0
    mandatory=0
    for n,allocation in plan["runs"]:
        if type(n) is not int or n<=0:
            raise ValueError("Invalid run")
        for uid,g in people[used:used+n]:
            requirements=[s for s in g["slots"] if s["required"] or c["optional"]=="all"]
            mandatory+=len(requirements)
            if allocation:
                if len(allocation)!=len(requirements):
                    raise ValueError("Partial FIG for "+uid)
                for j,r in enumerate(requirements,1):
                    record,=allocation[f"R{j}"]
                    if record["course"]!=r["course"] or not record["sections"]:
                        raise ValueError("Incorrect request in allocation for "+uid)
                achievements[g["fig"]]+=1
        used+=n
    if (used!=summary["N"] or mandatory!=summary["required"] or
            sum(achievements.values())!=summary["K"] or
            [achievements[g["fig"]] for g in groups]!=item["K_by_fig"] or summary["K"]>item["upper"]):
        raise ValueError("Aggregate inconsistent with person-level ledger")


def p95(item,role,subset="all"):
    return item[role][subset]["p95"] if item.get(role) else None


def progress_rows():
    groups=inputs()[0]
    for c,mode,ws,wt,item in load():
        recount(groups,c,item)
        s=item["summary"]
        raw=item["solver"]
        by=item["K_by_fig"]
        yield dict(school_id=SCHOOL,term=DESIGN["term"],scenario_id="fig-"+c["id"],
            run_id=f"{DESIGN['version']}-{mode}-{ws}{wt}",evidence_type=DESIGN["evidence_type"],
            coverage=dict(groups=len(groups),groups_below_95=sum(not at_least(k,c["each"]) for k in by)
                          if by else None,conditional_upper=item["upper"],requirements=s.get("required"),
                          assigned=s.get("required_met"),solver_status=raw["status"],solver_seconds=raw["seconds"],
                          solver_seed=raw["seed"],audit_s=item["audit_s"],manifest_hash=item["manifest_hash"],
                          proof_hash=item["proof_hash"],simulated_threshold=s.get("threshold_met")),
            **{k:s[k] for k in ("N","K","hard_violations","pass_95","status")},
            student_load_p95=p95(item,"student"),instructor_load_p95=p95(item,"instructor"),
            runtime_s=raw["runtime_s"],blocker="subset_with_simulated_reservations_staff_and_availability",
            artifact_path="university/madison/results.jsonl")


def report(path=DATA,xlsx=None):
    groups=inputs()[0]
    result=[["场景","算法","师生权重 学生在前","N","K","完整率","上界","距上界","低于95%的组",
             "硬违规","必需课程","必需获配","首选","获准替代","开班","教师岗位","学生全员P95","学生获配P95",
             "教师全员P95","教师授课P95","求解秒","复核秒","进程峰值MiB","算法状态","仿真状态","正式验收"]]
    fig_rows=[["场景","算法与权重","组","人数","完整","条件上界","未排原因","缺少的课程","不可用组件",
               "重叠或转场阻塞","配额证据","必用组件","放松检查次数"]]
    cuts=[["场景","组","算法","日期","当日分钟","同时必开组件","可用房间并集","班数","房数","独立收紧后总上界"]]
    changes=[["场景","对照","方案","K变化","失去完整","必需减少","开班改变","换教学时段","更换教室",
              "共同学生","学生峰值恶化","学生峰值改善","共同教师","教师峰值恶化","教师峰值改善","保护条件","双方主指标"]]
    paired=[["场景","对照","方案","角色","指标","共同计量人数","原均值","新均值","原中位","新中位","原P90","新P90",
             "原P95","新P95","原最大","新最大","变差","改善","升高","降低"]]
    source=[["组","课程","必需","学分","注册号","获准组件组合","建议或限制","社区服务小时","另有可选讨论","来源"]]
    mapping=[["组件","课程","语种","类型","班别","时间状态","星期","开始分钟","结束分钟","共享组","阻塞","候选数"]]
    co=[["请求条件","课程A","课程B","共现组数","每组人数","推算共同申请人数"]]
    history=[["方案","开始UTC","提交","系统","处理器","逻辑核数","Python","OR-Tools","代码哈希","清单哈希","明细复核哈希"]]
    current=None
    pair_seen=set()
    for c,mode,ws,wt,item in load(path):
        if c["id"]!=current:
            current=c["id"]
            doc=build(c)
            references={}
            options={s["id"]:{o["id"]:o for o in s["options"]} for s in doc["sections"]}
            if current=="reference":
                for r in doc["fig"]["registrations"]:
                    source.append([r["fig"],r["course"],r["required"],r["credits"],r["class_number"],
                        " | ".join("+".join(ids) for ids in r["alternatives"]),r["permission"],r["service_hours"],
                        r["optional_discussion"],"https://figs.wisc.edu/26fig01/"])
                for row in doc["fig"]["components"]:
                    t=row["original"]
                    sid=row["id"]
                    mapping.append([sid,row["cid"],row["language"],row["kind"],t["section"],t["status"],
                        t.get("days"),t.get("start"),t.get("end"),", ".join(row["figs"]),
                        ", ".join(doc["fig"]["blocked"].get(sid,[])),len(options[sid])])
            if (c["optional"],c["each"]) not in pair_seen:
                co.extend([[c["optional"],a,b,n,c["each"],total] for a,b,n,total in pairs(doc)])
                pair_seen.add((c["optional"],c["each"]))
        recount(groups,c,item)
        plan,audit,proof=replay(doc,item,mode,ws,wt)
        arm=f"{mode}-{ws}{wt}"
        s=item["summary"]
        solver=item["solver"]
        if mode=="physical" and audit and audit["valid"]:
            corrected=prove(doc,item["K_by_fig"])
            best=sum(r["conditional_upper"] for r in corrected)
            for row in corrected:
                cut=row.get("proof")
                if cut and cut["kind"]=="rooms":
                    cuts.append([current,row["fig"],mode,cut["date"],cut["minute"],
                        ", ".join(cut["sections"]),", ".join(cut["rooms"]),
                        len(cut["sections"]),len(cut["rooms"]),best])
        env=item["environment"]
        history.append([item["name"],item["started_utc"],env["commit"],env["system"],env["machine"],
                        env["logical_cpus"],env["python"],env["ortools"],env["code_sha256"],
                        item["manifest_hash"],item["proof_hash"]])
        n,k=s["N"],s["K"]
        below=sum(not at_least(v,c["each"]) for v in item["K_by_fig"]) if item["K_by_fig"] else None
        result.append([current,mode,f"{ws} / {wt}",n,k,None if k is None else round(k/n,6),item["upper"],
                       None if k is None else item["upper"]-k,below,s["hard_violations"],s.get("required"),
                       s.get("required_met"),s.get("first_choices"),s.get("approved_alternatives"),s.get("open_count"),
                       s.get("teachers_used"),p95(item,"student"),p95(item,"student","active"),
                       p95(item,"instructor"),p95(item,"instructor","active"),round(solver["runtime_s"],4),
                       round(item["audit_s"],4),solver["peak_mib"],solver["status"],s["status"],"尚无法验证"])
        for row in proof["groups"]:
            fig_rows.append([current,arm,row["fig"],row["N"],row.get("K"),row["upper"],
                         ", ".join(row.get("flags",[])),", ".join(row.get("missing_classes",[])),
                         ", ".join(row["missing"]),", ".join(row["conflicts"]),row["cap_witness"],
                         ", ".join(row["forced"]),row["tested"]])
        if not audit or not audit["valid"]:
            continue
        comfort=measure(doc,audit)
        for key,(prior,old,m0) in references.items():
            diff=comparison(old,audit,m0,comfort)
            common=prior["open"].keys() & plan["open"].keys()
            def changed(field):
                return sum(options[j][prior["open"][j]][field]!=options[j][plan["open"][j]][field] for j in common)
            row=[current,key,arm,k-old["K"],len(diff["lost"]),len(diff["mandatory_losses"]),
                 len(prior["open"].keys()^plan["open"].keys()),changed("pattern"),changed("room")]
            for role in ("student","instructor"):
                metrics=diff[role]["paired"]
                row.extend([diff[role]["common"],metrics["peak"]["worse"],metrics["peak"]["improved"]])
                for metric,v in metrics.items():
                    paired.append([current,key,arm,role,metric,v["before"]["n"],
                        *(v[d][f] for f in ("mean","median","p90","p95","max") for d in ("before","after")),
                        v["worse"],v["improved"],v["higher"],v["lower"]])
            changes.append(row+[diff["no_loss_guard"],diff["both_primary_improved"]])
        if mode in ("published","coverage"):
            references[arm]=(plan,audit,comfort)
        print(item["name"],k,n,proof["upper"],below,p95(item,"student"),p95(item,"instructor"),flush=True)
    if xlsx:
        export_book(xlsx,{"局部仿真":result,"逐组上界与缺口":fig_rows,"方案变动":changes,"共同人群":paired,
                          "同刻教室缺口":cuts,"原始联选关系":source,"实体组件":mapping,"共选校准":co,"环境与校验":history})
    return result,fig_rows,changes


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,default=DATA)
    parser.add_argument("--xlsx",type=Path)
    args=parser.parse_args()
    report(args.input,args.xlsx)

def registered_followup():
    config=json.loads((ROOT/"followup.json").read_text("utf8"))
    if digest(DESIGN)!=config["design_sha256"] or digest([r[-1] for r in load()])!=config["initial_collection_sha256"]:
        raise ValueError("Changed follow-up inputs")
    n=len(inputs()[0])
    for c in cases():
        for arm in config["arms"]:
            yield dict(school_id=SCHOOL,term=DESIGN["term"],scenario_id="fig-"+c["id"]+"-"+arm,
                run_id=config["version"]+"-registered",evidence_type=DESIGN["evidence_type"],
                coverage=dict(config_hash=digest(config),origin=c["id"],arm=arm),
                N=n*c["each"],status="registered",
                blocker="local_room_search_development",artifact_path="university/madison/followup.json")
