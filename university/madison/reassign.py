"""Registered development comparison with protected admissions and no new room."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json

from .experiments import pack,unpack,replay
from .neighbors import CONFIG,expand,relaxed,immutable,build
from .registration import ROOT,DESIGN,cases
from .results import load
from ..campus.protocol import digest,freeze,seal,at_least
from ..campus.audit import audit
from ..campus.metrics import measure,comparison
from ..campus.runner import execute,read,save,signpost
from ..reports import export_book

ARCHIVE=ROOT/"redistribution.jsonl"


def original():
    rows=list(load())
    if digest([r[-1] for r in rows])!=CONFIG["initial_collection_sha256"]:
        raise ValueError("Review original published plan collection")
    for case,mode,ws,wt,item in rows:
        if f"{mode}-{ws}{wt}"!=CONFIG["initial"]:
            continue
        base=build(case)
        first,old,_=replay(base,item,mode,ws,wt)
        if not old or not old["valid"]:
            raise ValueError("No valid starting point")
        protected=sorted(uid for uid,result in old["outcomes"].items() if result["complete"])
        yield case,base,first,old,protected


def prepare(base,first,old,arm):
    if first["input_hash"]!=digest(base):
        raise ValueError("Unverified parent")
    doc,expansion=expand(base,arm)
    baseline=dict(first,input_hash=digest(doc))
    check=audit(doc,baseline)
    if not check["valid"] or any(check[k]!=old[k] for k in ("outcomes","events","taught","occupancy")):
        raise ValueError("Old result not unchanged in the larger room search")
    return doc,expansion,baseline


def placements(doc,old,new):
    by_id={s["id"]:{o["id"]:o for o in s["options"]} for s in doc["sections"]}
    if old["open"].keys()!=new["open"].keys():
        raise ValueError("Mandatory open instances changed")
    rows=[]
    for k in sorted(old["open"]):
        a,b=(by_id[k][x["open"][k]] for x in (old,new))
        if a==b:
            continue
        if a["teachers"]!=b["teachers"] or a["capacity"]!=b["capacity"]:
            raise ValueError("Inconsistent post or seat control")
        rows.append(dict(section=k,before_room=a["room"],after_room=b["room"],
                         before_time=a["pattern"],after_time=b["pattern"],post=a["teachers"][0]))
    return rows


def summarize(doc,base,baseline,plan,old,new):
    rows=relaxed(base,doc)
    upper=sum(r["upper"] for r in rows)
    if not new or not new.get("valid"):
        return dict(upper=upper,reason="candidate_unavailable_or_invalid")
    if new["N"]!=old["N"] or new["K"]<old["K"] or new["K"]>upper:
        raise ValueError("Envelope or applicant count mismatch")
    delta=placements(doc,baseline,plan)
    gains=[]
    prev=Counter()
    now=Counter()
    changed={r["section"] for r in delta}
    touched=[]
    for p in doc["students"]:
        u=p["id"]
        key=p["tags"][0]
        left,right=old["outcomes"][u],new["outcomes"][u]
        if left["complete"] and not right["complete"]:
            raise ValueError("Lost protected applicant")
        if right["assigned"] and not right["complete"]:
            raise ValueError("Partial registration")
        prev[key]+=int(left["complete"])
        now[key]+=int(right["complete"])
        if not left["complete"] and right["complete"]:
            gains.append(u)
        if changed.intersection(left["sections"]):
            touched.append(u)
    if sum(now.values())!=new["K"] or sum(prev.values())!=old["K"]:
        raise ValueError("Individual audit changed")
    for r in rows:
        key=r["fig"]
        r.update(before=prev[key],K=now[key])
        if r["K"]>r["upper"]:
            raise ValueError("Group exceeds independent upper bound")
        if r["K"]<r["upper"]:
            r["reasons"].append("joint_shortfall")
    before=measure(base,old)
    after=measure(doc,new)
    diff=comparison(old,new,before,after)
    if diff["lost"] or diff["mandatory_losses"]:
        raise ValueError("Comparison lost mandatory registrations")
    return dict(upper=upper,groups=rows,K=new["K"],N=new["N"],previous=old["K"],gains=sorted(gains),
                affected_existing=sorted(touched),moved=delta,unserved_after=len(doc["students"])-new["K"],
                student_load_p95=after["student"]["all"]["peak"]["p95"],
                instructor_load_p95=after["instructor"]["all"]["peak"]["p95"],
                people_hash=digest(new["outcomes"]),supply_hash=digest([new["occupancy"],new["taught"]]),
                both_improved=diff["both_primary_improved"],guard=diff["no_loss_guard"],
                paired={role:dict(common=diff[role]["common"],**{k:diff[role]["paired"][k] for k in
                        ("peak","class_minutes","adjacent_high","travel_minutes","longest_run","unpopular")})
                        for role in ("student","instructor")},comparison_hash=digest(diff))


def panel(base,first,old,protected,arm,folder=None,item=None):
    doc,info,baseline=prepare(base,first,old,arm)
    name=doc["scenario_id"]
    head=dict(name=name,version=CONFIG["version"],config_hash=digest(CONFIG),
              manifest_hash=digest(freeze(doc,variant=CONFIG["budget"])),expansion=info,arm=arm,
              protected_hash=digest(protected),parent_plan_hash=digest(first))
    if item is None:
        if folder is None:
            raise ValueError("Save to a fresh directory")
        manifest=seal(doc,folder/(name+".manifest.json"),CONFIG["budget"])
        if manifest["seed"]!=CONFIG["seed"]:
            raise ValueError("Seed changed")
        result=execute(doc,mode=CONFIG["mode"],manifest=manifest,variant=CONFIG["budget"],
                       before=baseline,preserve=protected,retain=True)
        solver=result["solver"].copy()
        plan=solver.pop("plan")
        evidence=summarize(doc,base,baseline,plan,old,result["audit"])
        item=dict(**head,plan=pack(doc,plan),solver=solver,evidence=evidence,
                  **{k:result[k] for k in ("summary","environment","started_utc","audit_s")})
        save(folder/(name+".json"),item)
    else:
        manifest=freeze(doc,variant=CONFIG["budget"])
        solver=item["solver"]
        if (any(item[k]!=v for k,v in head.items()) or solver["mode"]!=CONFIG["mode"]
                or solver["seed"]!=CONFIG["seed"] or not solver.get("retain_incumbents")
                or any(solver[k]!=v for k,v in manifest["limits"].items())):
            raise ValueError("Incorrect conditions")
        plan=unpack(doc,item["plan"])
        new,summary=signpost(doc,manifest,dict(solver,plan=plan))
        proof=summarize(doc,base,baseline,plan,old,new)
        if summary!=item["summary"] or digest(proof)!=digest(item["evidence"]):
            raise ValueError("Verification disagrees with publication")
    return item


def batch(folder,resume=False):
    if resume:
        if read(folder/"followup.json")!=CONFIG:
            raise ValueError("Unrelated experiment folder")
    else:
        folder.mkdir(parents=True,exist_ok=False)
        save(folder/"followup.json",CONFIG,pretty=True)
    for case,base,first,old,protected in original():
        for arm in CONFIG["arms"]:
            path=folder/(base["scenario_id"]+"-"+arm+".json")
            item=read(path) if resume and path.exists() else None
            out=panel(base,first,old,protected,arm,folder=folder,item=item)
            print(out["name"],old["K"],out["summary"]["K"],out["evidence"]["upper"],
                  out["solver"]["status"],round(out["solver"]["runtime_s"],3),flush=True)


def validate_collection(*,folder=None,archive=ARCHIVE):
    source=None if folder else iter(archive.read_text("utf8").splitlines())
    items=[]
    for case,base,first,old,protected in original():
        for arm in CONFIG["arms"]:
            name=base["scenario_id"]+"-"+arm
            row=read(folder/(name+".json")) if folder else json.loads(next(source,"null"))
            if not row or row["name"]!=name:
                raise ValueError("Missing trial")
            items.append(panel(base,first,old,protected,arm,item=row))
            print(name,"verified",flush=True)
    if source is not None and next(source,None) is not None:
        raise ValueError("Extra trial")
    if folder:
        with archive.open("x",encoding="utf8",newline="\n") as f:
            for r in items:
                f.write(json.dumps(r,ensure_ascii=False,separators=(",",":"),allow_nan=False)+"\n")
    return items


def export(items,xlsx):
    main=[["条件","策略","N","原完整","新完整","净增","独立上界","硬违规","全组低于95%数","变更班数","原完整者受波及",
           "学生P95","教师P95","保护条件","双方改善","求解秒","复核秒","进程峰值MiB","状态","全校验收"]]
    ledger=[["条件","策略","组","N","原完整","新完整","上界","缺口原因"]]
    moves=[["条件","策略","班级","岗位","原教室","新教室","原时间块","新时间块"]]
    loads=[["条件","策略","对象","指标","共同人数","原平均","新平均","原中位","新中位","原P90","新P90","原P95","新P95",
            "原最差","新最差","改善","恶化"]]
    for row in items:
        v,s,raw=row["evidence"],row["summary"],row["solver"]
        key=[row["name"].removesuffix("-"+row["arm"]),row["arm"]]
        ok="K" in v
        main.append(key+[s["N"],v.get("previous"),s["K"],len(v["gains"]) if ok else None,v["upper"],
            s["hard_violations"],sum(not at_least(g["K"],g["N"]) for g in v["groups"]) if ok else None,
            len(v["moved"]) if ok else None,len(v["affected_existing"]) if ok else None,
            v.get("student_load_p95"),v.get("instructor_load_p95"),v.get("guard"),v.get("both_improved"),
            raw["runtime_s"],row["audit_s"],raw["peak_mib"],raw["status"],"尚无法验证"])
        if not ok:
            continue
        for g in v["groups"]:
            ledger.append(key+[g["fig"],g["N"],g["before"],g["K"],g["upper"],", ".join(g["reasons"])])
        for r in v["moved"]:
            moves.append(key+[r[k] for k in ("section","post","before_room","after_room","before_time","after_time")])
        for role,item in v["paired"].items():
            for k,m in item.items():
                if k=="common":
                    continue
                loads.append(key+[role,k,item["common"],*(m[d][f] for f in ("mean","median","p90","p95","max")
                    for d in ("before","after")),m["improved"],m["worse"]])
    export_book(xlsx,{"公开课表结合仿真":main,"各组诊断":ledger,"变动清单":moves,"师生配对":loads})


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    action=parser.add_mutually_exclusive_group()
    action.add_argument("--run",type=Path)
    action.add_argument("--resume",type=Path)
    action.add_argument("--collate",type=Path)
    parser.add_argument("--archive",type=Path,default=ARCHIVE)
    parser.add_argument("--xlsx",type=Path)
    args=parser.parse_args()
    if args.run or args.resume:
        batch(args.run or args.resume,bool(args.resume))
    else:
        collection=validate_collection(folder=args.collate,archive=args.archive)
        if args.xlsx:
            export(collection,args.xlsx)
