"""Registered fixed-allocation rest and conditional WF comparisons."""
import argparse
from functools import partial
from pathlib import Path
import json

from ..campus.metrics import measure,paired
from ..campus.rest import losses
from ..campus.protocol import digest
from ..campus.runner import read,save
from .day_ledger import archived
from .day_trials import DAYS,ROOT,ROLES,trial,review,workbook,parents,weights
from .rest_menu import CONFIG,expand,inspect,bounds
from .registration import SCHOOL,DESIGN

DATA=ROOT/"rest.jsonl"
EXTRA=("gap_minutes","high_same_day","building_changes","campus_changes","preference_rate")


def references():
    rows=list(archived())
    if digest([row for *_,row in rows])!=CONFIG["prior_sha256"]:
        raise ValueError("Day-only comparison changed")
    return {(c["id"],arm,tuple(w)):row for c,arm,w,row in rows}


def identify(prior,cond):
    return prior["name"].replace("-days-","-limits-"+cond["id"]+"-")


def registered():
    for prior in references().values():
        for arm in CONFIG["groups"]:
            yield dict(school_id=SCHOOL,term=DESIGN["term"],scenario_id=identify(prior,arm),
                       run_id=CONFIG["version"]+"-registered",evidence_type=DESIGN["evidence_type"],
                       coverage=dict(source=digest(prior),protocol=digest(CONFIG),arm=arm,
                                     frozen_complete=prior["summary"]["K"],weights=prior["weights"]),
                       N=prior["summary"]["N"],status="registered",blocker="fixed_roster_conditional_time_menu",
                       artifact_path="university/madison/recovery_windows.json")


def results(doc,prior,parent,first,after,checked,*,arm,floors,matched):
    detail=review(doc,prior,parent,first,after,checked,inspect_moves=inspect)
    if detail is None:
        return None
    old=measure(doc,parent)
    final=measure(doc,checked)
    violations=list(losses(old,final))
    if arm["mode"]=="rest" and violations:
        raise ValueError("Rest limit violated after independent reconstruction")
    detail.update(prior_time_hash=digest(matched),time_group=arm["id"],limits=floors,
                  secondary_increases=violations,lecture_changes=sum(m["from_time"]["days"]=="TR" for m in detail["moves"]))
    for role in ROLES:
        a,b=old[role],final[role]
        if a["active_ids"]!=b["active_ids"]:
            raise ValueError("Active roster changed")
        for key in EXTRA:
            detail[role]["paired"][key]=paired(a["people"],b["people"],a["active_ids"],key)
        for k in ("all","active"):
            cert=floors[role][k]
            actual=b[k]["peak"]
            if cert and (actual["p95"]<cert["p95_floor"] or actual["max"]<cert["max_floor"]
                         or cert["n"]!=actual["n"] or cert["at_or_above"]<cert["minimum_witness"]):
                raise ValueError("Contradiction with an independent lower bound")
        detail[role]["active_before"]=a["active"]["peak"]
        detail[role]["active_after"]=b["active"]["peak"]
    return detail


def execute_trial(item,cond,base,w,folder=None,row=None,floors=None):
    if floors is None:
        floors=bounds(*item[3:6])
    return trial(item,w,folder,row,protocol=CONFIG,mode=cond["mode"],name=identify(base,cond),
                 compare=partial(results,arm=cond,matched=base,floors=floors))


def process(action,folder=None,archive=DATA):
    rows=[]
    design=dict(schedule=CONFIG,original=DAYS)
    if action=="run":
        folder.mkdir(exist_ok=False,parents=True)
        save(folder/"design.json",design,pretty=True)
    elif folder and read(folder/"design.json")!=design:
        raise ValueError("Different comparison or input version")
    lines=iter(archive.read_text("utf8").splitlines()) if action=="verify" else None
    inputs=references()
    for data in parents():
        c,arm,record,doc,prior,check,first=data
        extended=(c,arm,record,*expand(doc,prior,check),first)
        floors={k:bounds(*v[3:6]) for k,v in [(False,data),(True,extended)]}
        for w in weights(c):
            base=inputs[c["id"],arm,tuple(w)]
            for group in CONFIG["groups"]:
                name=identify(base,group)
                src=extended if group["lecture"] else data
                path=folder/(name+".json") if folder else None
                if action=="verify":
                    stored=json.loads(next(lines,"null"))
                    if not stored:
                        raise ValueError("Missing result")
                elif action=="collect" or action=="resume" and path.exists():
                    stored=read(path)
                else:
                    stored=None
                result=execute_trial(src,group,base,w,folder,stored,floors[group["lecture"]])
                rows.append(result)
                e=result["evidence"]
                print(name,result["solver"]["status"],result["summary"]["K"],
                      [e[role]["after_all"]["p95"] for role in ROLES] if e else None,
                      (len(e["moves"]),e["lecture_changes"],len(e["secondary_increases"])) if e else None,
                      round(result["solver"]["runtime_s"],2),flush=True)
    if action=="collect":
        with archive.open("x",encoding="utf8",newline="\n") as f:
            for row in rows:
                f.write(json.dumps(row,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n")
    if lines and next(lines,None) is not None:
        raise ValueError("Extra trial")
    return rows


def report(rows,dest):
    inputs=references()
    cert=[["情景","对象","范围","人数","推定下界","下界所需人数","达到下界或以上","实际P95","个人最大下界","个人最大值","示例匿名标识"]]
    effects=[["情景","对象","匿名标识","增加负担或偏好损失"]]
    comparison=[["情景","对象","原换房P95","首轮调课P95","新P95","首轮调课峰值降低人数","新峰值降低人数",
                 "首轮长空档增加人数","新长空档增加人数","首轮通勤增加人数","新通勤增加人数","新调讲课数","新调讨论数"]]
    for row in rows:
        name=row["name"]
        e=row["evidence"]
        if not e:
            continue
        prior=inputs[row["case"],row["arm"],tuple(row["weights"])]["evidence"]
        effects.extend([name,*item] for item in e["secondary_increases"])
        for role in ROLES:
            for pop,source in (("all","after_all"),("active","active_after")):
                v=e["limits"][role][pop]
                actual=e[role][source]
                if v:
                    cert.append([name,role,pop,v["n"],v["p95_floor"],v["minimum_witness"],v["at_or_above"],
                                actual["p95"],v["max_floor"],actual["max"],", ".join(v["examples"])])
            a,b=prior[role],e[role]
            comparison.append([name,role,a["prior_all"]["p95"],a["after_all"]["p95"],b["after_all"]["p95"],
                *(panel["paired"][k][flag] for k,flag in (("peak","improved"),("long_gaps","worse"),
                   ("travel_minutes","worse")) for panel in (a,b)),e["lecture_changes"],len(e["moves"])-e["lecture_changes"]])
    workbook(rows,dest,additional={"个人下界证书":cert,"保护项违规对照":effects,"各版本对照":comparison})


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
        report(batch,args.xlsx)
