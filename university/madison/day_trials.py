"""Coverage-preserving retiming with an independent check of the approved changes."""
import argparse
from pathlib import Path
import json

from ..campus.audit import audit
from ..campus.metrics import comparison,measure
from ..campus.runner import execute,signpost,save,read
from ..campus.protocol import seal,freeze,digest
from ..reports import export_book
from .day_options import extend
from .ledger import DAYS,weights,records
from .experiments import unpack
from .registration import ROOT
from .instance import build
from .neighbors import expand
from .results import load

DATA=ROOT/"days.jsonl"
ROLES=("student","instructor")
WATCH=("peak","adjacent_high","longest_run","missed_meals","long_gaps","travel_minutes",
       "days","unpopular","prep_window_min","fragmented_gaps","early","late","prep_variety")


def code(case,arm,ws,wt):
    return f"fig-{case['id']}-{arm}-days-{ws}{wt}"


def parents():
    panels=list(records())
    if digest([r for _,_,r in panels])!=DAYS["parent_sha256"]:
        raise ValueError("Room trials have changed")
    reference={c["id"]:i for c,m,w,t,i in load() if m=="published"}
    for c,arm,row in panels:
        b=build(c)
        first=audit(b,unpack(b,reference[c["id"]]["plan"]))
        original,_=expand(b,arm)
        if any(s.get("locked") for s in original["sections"]):
            raise ValueError("Externally locked sections in a different source version")
        plan=unpack(original,row["plan"])
        tested=audit(original,plan)
        if (not first["valid"] or not tested["valid"]
                or digest(tested["outcomes"])!=row["evidence"]["people_hash"]):
            raise ValueError("Unverified parent allocation")
        doc,prior=extend(original,plan)
        parent=audit(doc,prior)
        if not parent["valid"] or any(tested[k]!=parent[k] for k in ("taught","events","occupancy","outcomes")):
            raise ValueError("Additional placement range changed the initial schedule")
        yield c,arm,row,doc,prior,parent,first


def _check_changes(doc,prior,after,a,b):
    if prior["assignments"]!=after["assignments"] or prior["open"].keys()!=after["open"].keys():
        raise ValueError("Enrollment changes are forbidden")
    if any(a[k]!=b[k] for k in ("occupancy","outcomes","taught","K","N")):
        raise ValueError("Seats or assignments changed")
    moves=[]
    for sec in doc["sections"]:
        sid=sec["id"]
        if after["open"].get(sid)==prior["open"].get(sid):
            continue
        s,t=(next(o for o in sec["options"] if o["id"]==x["open"][sid]) for x in (prior,after))
        if sec["component"]!="DIS" or dict(t,id=s["id"],pattern=s["pattern"])!=s:
            raise ValueError("Unregistered resource edit")
        old,=doc["patterns"][s["pattern"]]
        new,=doc["patterns"][t["pattern"]]
        left,right=a["events"][sid],b["events"][sid]
        if (len(left)!=len(right) or len(old["days"])!=1 or len(new["days"])!=1
                or any(z[2]-z[1]!=50 for z in (*left,*right))
                or new["start"] not in DAYS["starts"] or new["days"] not in DAYS["days"]):
            raise ValueError("Unapproved class hour or change of contact")
        moves.append(dict(id=sid,course=sec["course"],from_time=old,to_time=new,room=s["room"],
                           posts=s["teachers"],dates=len(right),minutes=50*len(right)))
    return moves


def review(doc,prior,parent,first,after,checked,*,inspect_moves=_check_changes):
    if after is None or not checked or not checked["valid"]:
        return None
    moves=inspect_moves(doc,prior,after,parent,checked)
    before=measure(doc,parent)
    final=measure(doc,checked)
    comp=comparison(parent,checked,before,final)
    other=comparison(first,checked,measure(doc,first),final)
    if not comp["no_loss_guard"]:
        raise ValueError("Failed aggregate protection")
    stats={}
    for role in ROLES:
        left=before[role]["people"]
        right=final[role]["people"]
        if any(x[field]>left[u][field] for u,x in right.items() for field in ("peak","adjacent_high")):
            raise ValueError("Individual overload increased")
        if any(left[u]["class_minutes"]!=right[u]["class_minutes"] for u in left):
            raise ValueError("Changed term contact")
        stats[role]=dict(common=comp[role]["common"],paired={k:comp[role]["paired"][k] for k in WATCH},
                         original=other[role]["paired"]["peak"],original_all=other[role]["all_before"]["peak"],
                         prior_all=before[role]["all"]["peak"],after_all=final[role]["all"]["peak"],
                         affected=sum(left[u]!=right[u] for u in left))
    return dict(**stats,moves=moves,prior_guard=comp["no_loss_guard"],prior_improved=comp["both_primary_improved"],
                initial_guard=other["no_loss_guard"],initial_improved=other["both_primary_improved"],
                allocation_hash=digest(after["assignments"]),event_hash=digest(checked["events"]),
                comparison_hash=digest([comp,other]))


def trial(parent_data,w,folder=None,stored=None,*,protocol=DAYS,mode="retime",name=None,compare=review):
    c,arm,row,doc,prior,parent,first=parent_data
    name=name or code(c,arm,*w)
    if stored is None:
        if folder is None:
            raise ValueError("Write results to a new output directory")
        m=seal(doc,folder/(name+".manifest.json"),DAYS["budget"])
    else:
        m=freeze(doc,variant=DAYS["budget"])
    if m["seed"]!=DAYS["seed"]:
        raise ValueError("Seed differs from registration")
    common=dict(name=name,version=protocol["version"],config_hash=digest(protocol),manifest_hash=digest(m),
                source_hash=digest(row),prior_hash=digest(prior),case=c["id"],arm=arm,weights=w)
    if stored is None:
        result=execute(doc,manifest=m,mode=mode,before=prior,weights=w,variant=DAYS["budget"])
        raw=result["solver"].copy()
        plan=raw.pop("plan")
        edits=None if plan is None else {sid:o for sid,o in plan["open"].items() if prior["open"].get(sid)!=o}
        detail=compare(doc,prior,parent,first,plan,result["audit"])
        payload=dict(**common,edits=edits,solver=raw,plan_hash=digest(plan),evidence=detail,
                     **{k:result[k] for k in ("summary","environment","started_utc","audit_s")})
        save(folder/(name+".json"),payload)
        return payload
    raw=stored["solver"]
    if (any(stored[k]!=v for k,v in common.items()) or raw["mode"]!=mode or raw["weights"]!=w
            or raw["seed"]!=m["seed"] or any(raw[k]!=v for k,v in m["limits"].items())):
        raise ValueError("Wrong trial or budget")
    plan=None if stored["edits"] is None else dict(prior,open={**prior["open"],**stored["edits"]})
    if digest(plan)!=stored["plan_hash"]:
        raise ValueError("Plan differs from saved witness")
    checked,summary=signpost(doc,m,dict(raw,plan=plan))
    evidence=compare(doc,prior,parent,first,plan,checked)
    if summary!=stored["summary"] or digest(evidence)!=digest(stored["evidence"]):
        raise ValueError("Different independently reconstructed results")
    return stored


def process(action,folder,archive=DATA):
    rows=[]
    if action=="run":
        folder.mkdir(exist_ok=False,parents=True)
        save(folder/"design.json",DAYS,pretty=True)
    elif folder and read(folder/"design.json")!=DAYS:
        raise ValueError("Not the same registration")
    lines=iter(archive.read_text("utf8").splitlines()) if action=="verify" else None
    for item in parents():
        c,arm=item[:2]
        for w in weights(c):
            name=code(c,arm,*w)
            path=folder/(name+".json") if folder else None
            if action=="verify":
                prev=json.loads(next(lines,"null"))
                if not prev:
                    raise ValueError("Missing trial")
            elif action=="collect" or action=="resume" and path.exists():
                prev=read(path)
            else:
                prev=None
            row=trial(item,w,folder,prev)
            rows.append(row)
            e=row["evidence"]
            print(name,row["solver"]["status"],row["summary"]["K"],
                  [e[role]["after_all"]["p95"] for role in ROLES] if e else None,
                  len(e["moves"]) if e else None,round(row["solver"]["runtime_s"],3),flush=True)
    if action=="collect":
        with archive.open("x",encoding="utf8",newline="\n") as f:
            for row in rows:
                f.write(json.dumps(row,ensure_ascii=False,separators=(",",":"),allow_nan=False)+"\n")
    if lines and next(lines,None) is not None:
        raise ValueError("Unexpected extra trial")
    return rows


def workbook(rows,dest,*,additional=None):
    main=[["试验","完整","名册","硬违规","改班数","相对换房保护","相对换房双降","相对最初保护","相对最初双降",
           "求解秒","复核秒","内存MiB","求解状态","全校结论","提交"]]
    loads=[["试验","对象","共同人数","最初全体P95","换房全体P95","新全体P95","换房全体最大","新全体最大","负荷结构变化人数"]]
    paired=[["试验","对象","指标","有效人数","原均值","新均值","原中位","新中位","原P90","新P90","原P95","新P95",
             "原最大","新最大","改善","恶化","数值上升","数值下降"]]
    moves=[["试验","班号","课程","教室","教师岗位","原星期","原开始","原结束","新星期","新开始","新结束","次数","学期分钟"]]
    for row in rows:
        k=row["name"]
        e=row["evidence"] or {}
        s=row["summary"]
        main.append([k,s["K"],s["N"],s["hard_violations"],len(e["moves"]) if e else None,
            *(e.get(f) for f in ("prior_guard","prior_improved","initial_guard","initial_improved")),
            row["solver"]["runtime_s"],row["audit_s"],row["solver"]["peak_mib"],
            row["solver"]["status"],"尚无法验证",row["environment"]["commit"]])
        if not e:
            continue
        for role in ROLES:
            r=e[role]
            loads.append([k,role,r["common"],r["original_all"]["p95"],r["prior_all"]["p95"],r["after_all"]["p95"],
                         r["prior_all"]["max"],r["after_all"]["max"],r["affected"]])
            for field,m in r["paired"].items():
                paired.append([k,role,field,m["before"]["n"],
                    *(m[side][key] for key in ("mean","median","p90","p95","max") for side in ("before","after")),
                    m["improved"],m["worse"],m["higher"],m["lower"]])
        for r in e["moves"]:
            moves.append([k,r["id"],r["course"],r["room"],", ".join(r["posts"]),
                *(r[t][f] for t in ("from_time","to_time") for f in ("days","start","end")),r["dates"],r["minutes"]])
    export_book(dest,{"课堂负荷试验":main,"峰值与变化":loads,"共同人员":paired,"调课证据":moves,
                      **(additional or {})})


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("run","resume","collect","verify"))
    cli.add_argument("--folder",type=Path)
    cli.add_argument("--archive",type=Path,default=DATA)
    cli.add_argument("--xlsx",type=Path)
    args=cli.parse_args()
    if (args.action=="verify")!=(args.folder is None):
        cli.error("Provide --folder for run, resume or collect only")
    batch=process(args.action,args.folder,args.archive)
    if args.xlsx:
        workbook(batch,args.xlsx)
