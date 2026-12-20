"""Precompute inputs, run the public panels, and recheck their assignments and tradeoffs."""
from __future__ import annotations
from pathlib import Path
import argparse
import json

from .profile import cases,generate,SCHOOLS,ROOT,DESIGN,TAG
from ..campus.runner import environment,execute,read,save,verify_run
from ..campus.protocol import digest,freeze
from ..campus.witness import line,compact,replay
from ..campus.metrics import measure,comparison
from ..reports import export_book
from ..trials.archive import require
from ..trials.run import save_once

INPUTS=ROOT/"inputs.json"
EVIDENCE=ROOT/"evidence"


def register():
    rows=[]
    for key,name in cases():
        d=generate(key,name)
        m=freeze(d)
        rows.append(dict(key=key,scenario=name,N=m["N"],seed=m["seed"],limits=m["limits"],
                         sections=len(d["sections"]),manifest_hash=digest(m),
                         input_hash=m["input_hash"],demand_hash=m["demand_hash"]))
    return dict(version=TAG,design_hash=digest(DESIGN),cases=rows)


def run_case(key,name,folder):
    d=generate(key,name)
    m=freeze(d)
    source=read(INPUTS)
    require(source["design_hash"]==digest(DESIGN) and any(x["key"]==key and x["scenario"]==name and
        x["manifest_hash"]==digest(m) for x in source["cases"]),"Incompatible registration")
    env=environment()
    require(env["commit"] and env["dirty"] is False,"Use a clean revision")
    out=Path(folder)/key/name
    save_once(out/"manifest.json",dict(environment=env,frozen=m))
    for method in DESIGN["methods"]:
        path=out/(method+".json")
        if not path.exists():
            mode="balanced" if method=="balanced-1-1" else method
            b=execute(d,manifest=m,mode=mode,retain=True)
            save(path,compact(b))
        w=read(path)
        replay(d,m,w)
        print(key,name,method,w["summary"]["K"],m["N"],w["log"]["status"],flush=True)


def _illinois_names():
    from ..illinois import STUDY
    return [name for name in STUDY["scenarios"] if name not in STUDY["development_only"]]


def read_case(key,name):
    if key=="illinois.edu":
        from ..illinois.registration import checked,variant
        from ..illinois import STUDY
        require(name in _illinois_names(),"No demo in formal development comparisons")
        return checked(name),variant(name),STUDY["id"],STUDY["modes"]
    require((key,name) in cases(),"Unexpected study")
    return generate(key,name),DESIGN["variant"],TAG,DESIGN["methods"]


def collect(key,name,folder):
    """No free-form imports. Recover from the separately registered scripted runs."""
    d,split,study,methods=read_case(key,name)
    frozen=freeze(d,variant=split)
    doc=dict(id=study,key=key,name=name,manifest_hash=digest(frozen),certificates={})
    if key=="illinois.edu":
        from ..illinois.registration import replay as check_illinois
        for label in methods:
            path=Path(folder)/(name+"-"+label)
            check_illinois(path)
            r=read(path/"run.json")
            raw=r["solver"]
            raw["plan"]=read(path/"timetable.json") if (path/"timetable.json").exists() else None
            audit=read(path/"review.json") if (path/"review.json").exists() else None
            require(doc.setdefault("environment",r["environment"])==r["environment"],"Environment mismatch")
            doc["certificates"][label]=compact(dict(r,solver=raw,audit=audit,manifest=frozen))
    else:
        path=Path(folder)/key/name
        original=read(path/"manifest.json")
        require(original["frozen"]==frozen,"Manifest drift")
        doc["environment"]=original["environment"]
        for label in methods:
            doc["certificates"][label]=read(path/(label+".json"))
    return doc


def review(obj):
    key,name=obj["key"],obj["name"]
    d,split,study,methods=read_case(key,name)
    m=freeze(d,variant=split)
    require(m["evidence_type"]=="public_simulation" and obj["id"]==study and
            obj["manifest_hash"]==digest(m) and set(obj["certificates"])==set(methods),
            "Incomplete public simulation")
    require(obj["environment"]["commit"] and obj["environment"]["dirty"] is False,"Unversioned run")
    source="university/hybrid/evidence/"+key+"-"+name+".json"
    history={}
    rows=[]
    for label in methods:
        w=obj["certificates"][label]
        raw=w["log"]
        mode="balanced" if label=="balanced-1-1" else label
        require(raw["mode"]==mode and raw["weights"]==[1,1] and
                all(raw[k]==v for k,v in m["limits"].items()),"Method or budget drift")
        p,a=replay(d,m,w)
        if p and label=="published":
            require(p["open"]==d["published"],"Reference altered")
        loads=measure(d,a) if a and a["valid"] else None
        contrasts={}
        if loads:
            for ref,(prev,before) in history.items():
                contrasts[ref]=comparison(prev,a,before,loads)
            history[label]=(a,loads)
        changes=(sum(p["open"].get(s["id"])!=d["published"].get(s["id"]) for s in d["sections"])
                 if p else None)
        meta=dict(method=label,setting=name,altered_sections=changes,
                  groups_digest=digest(a["groups"]) if loads else None,scope="published_courses_only")
        if key=="illinois.edu":
            meta.update(modeled_credits=d["evidence"]["included_credit_hours"],
                        sample_credits=d["evidence"]["sample_credit_hours"],
                        independent_upper=d["evidence"]["model_bounds"]["upper_bound_complete"])
            require(w["summary"]["K"] is None or w["summary"]["K"]<=meta["independent_upper"],
                    "Illinois bound exceeded")
        r=line(d,w,study+"-"+label,source,loads=loads,extra=meta)
        r["blocker"]="partial_artificial_requests_and_unverified_supply"
        rows.append(r)
        yield r,dict(doc=d,manifest=m,certificate=w,plan=p,audit=a,loads=loads,comparisons=contrasts)


def release(key,name,folder):
    obj=collect(key,name,folder)
    rows=[r for r,x in review(obj)]
    save_once(EVIDENCE/(key+"-"+name+".json"),dict(experiment=obj,rows=rows,checksum=digest([obj,rows])))
    print(key,name,[(r["run_id"],r["K"],r["N"]) for r in rows],flush=True)


def indexed():
    for path in sorted(EVIDENCE.glob("*.json")):
        record=read(path)
        obj=record["experiment"]
        rows=record["rows"]
        require(path.name==obj["key"]+"-"+obj["name"]+".json" and
                record["checksum"]==digest([obj,rows]),"Damaged study")
        require(all(x["evidence_type"]=="public_simulation" and x["pass_95"] is None for x in rows),
                "Evidence gate")
        yield obj,rows


def progress_rows():
    for s in read(INPUTS)["cases"]:
        yield dict(school_id=s["key"],term=DESIGN["term"],scenario_id=TAG+"-"+s["scenario"],
                   run_id=TAG+"-registered",evidence_type="public_simulation",coverage=s,
                   status="registered",N=s["N"],blocker="partial_scope",artifact_path="university/hybrid/inputs.json")
    for obj,rows in indexed():
        yield from rows


def audit_all():
    for obj,rows in indexed():
        verified=list(review(obj))
        require([r for r,x in verified]==rows,"Mismatch after independent verification")
        yield from verified


def report(path):
    head=["学校","仿真情景","方法"]
    totals=[head+["N","K","硬违规","样本达到算术和预算线","状态","人数上界","变动班次","低于线组数",
                  "必修满足率","原始首选率","获准替代率","学生峰值 P95","教师峰值 P95","求解秒","内存 MiB","源版本"]]
    groups=[head+["分组维度","分组标签","N","K","K/N","组内算术线","缺失项目计次"]]
    pair=[head+["与谁比较","共同活跃","人群","指标","原均值","新均值","差值中位数","差值 P90",
                "差值 P95","最差差值","恶化人数","改善人数","原完整者失配","不退化检查","双方主要指标改善"]]
    committed={(x["key"],x["name"]):x["environment"]["commit"] for x,r in indexed()}
    for r,detail in audit_all():
        v=r["coverage"]
        prefix=[r["school_id"],v["setting"],v["method"]]
        totals.append(prefix+[r["N"],r["K"],r["hard_violations"],v["threshold_met"],v["solver"],
            v.get("independent_upper"),v["altered_sections"],v["groups_below"],v["required_rate"],
            v["primary_rate"],v["alternative_rate"],r.get("student_load_p95"),r.get("instructor_load_p95"),
            r["runtime_s"],v["peak_mib"],committed[tuple(prefix[:2])]])
        if not detail["loads"]:
            continue
        for g in detail["audit"]["groups"]:
            groups.append(prefix+[g["axis"]," · ".join(g["labels"]),g["N"],g["K"],g["rate"],
                g["threshold_met"],json.dumps(g["reasons"],ensure_ascii=False) if g["reasons"] else None])
        for ref,comparison_record in detail["comparisons"].items():
            for side in ("student","instructor"):
                cohort=comparison_record[side]
                for name in ("peak","adjacent_high","longest_run","travel_minutes","unpopular"):
                    x=cohort["paired"][name]
                    pair.append(prefix+[ref,cohort["common"],side,name,x["before"]["mean"],x["after"]["mean"],
                        *[x["difference"][k] for k in ("median","p90","p95","max")],x["worse"],x["improved"],
                        len(comparison_record["lost"]),comparison_record["no_loss_guard"],
                        comparison_record["both_primary_improved"]])
    notes=[["内容","适用边界"],["范围","所选本科课程的公开课表与假设需求，无法核验整校真实分配。"],
           ["对照","published 采用锁定的参考安排。师资、可用席位和个人资格均未由学校确认。"],
           ["完整","K 仅按合成学生的全部已建模请求计算。没有覆盖其他课程、毕业条件或全校。"],
           ["负荷","差值取新减旧，峰值为课堂强度分钟。判断双方改善需通过共同人群与全部人群保护。"],
           ["组","双专业会在多个组出现。同一未完整获配者可能缺多个项目。"],
           ["空值","没有有效解时 K 和冲突数留空，不填零。独立上界只在对应实验中列出。"]]
    export_book(path,{"边界":notes,"运行":totals,"分组":groups,"配对差值":pair})
    return len(totals)-1,len(groups)-1,len(pair)-1


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("op",choices=("freeze","run","release","illinois","verify","report"))
    cli.add_argument("--out",type=Path)
    args=cli.parse_args()
    if args.op=="freeze":
        save_once(INPUTS,register())
    elif args.op=="verify":
        require(read(INPUTS)==register(),"Inputs changed")
        print(sum(1 for _ in audit_all()),"cases replayed")
    elif args.op=="report":
        print(report(args.out or Path("output/research/public-simulations.xlsx")))
    else:
        if not args.out:
            cli.error("Specify --out")
        if args.op=="illinois":
            for name in _illinois_names():
                release("illinois.edu",name,args.out)
        else:
            for key,name in cases():
                (run_case if args.op=="run" else release)(key,name,args.out)


if __name__=="__main__":
    main()
