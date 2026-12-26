"""Use the same resources to test room time-sharing, then separately authorize test seat increments."""
from __future__ import annotations

import argparse
from collections import Counter
from functools import lru_cache
from pathlib import Path
import subprocess
import sys

from ..campus.metrics import measure
from ..campus.protocol import digest,freeze
from ..campus.runner import signpost,read,save,environment
from ..diagrams.run import compress,expand
from .clocks import durations,standard,as_minutes
from .checks import paired
from .data import build as frozen,evidence
from .grid import BASE,DESIGN
from .room_grid import SPEC,panels,steps
from .run import ARCHIVE as PRIOR,candidate,validate as inspect

ARCHIVE=BASE/"room_runs.json"
IDS=("31628","31629")
DEST="THH-208"


@lru_cache(maxsize=1)
def registered():
    prior=read(PRIOR)
    source=inspect(prior)
    baseline={p["scenario_id"]:p["runs"] for p in source["panels"]}
    return prior["hash"],baseline


def build(panel):
    c=panel["source"]
    d=frozen(c)
    d["scenario_id"]=panel["scenario_id"]
    n=panel["increment"]
    if (n not in steps(c).values() or n<0 or not any(r["id"]==DEST and r["capacity"]>=40+n for r in d["rooms"])):
        raise ValueError("Unregistered seat request or room too small")
    d["scope_notes"].update(
        relocation="Conditional ISE 382 room access to THH-208 only",
        extra_382_seats_per_component=n)
    for s in d["sections"]:
        if s["id"] not in IDS:
            continue
        new=[]
        for opt in s["options"]:
            if opt["room"]!="THH-118" or opt["capacity"]!=40:
                raise ValueError("Check the original resource mapping")
            # Original alternatives remain available including published starts and room.
            new.append(dict(opt,id="same-"+opt["id"],room=DEST,capacity=40+n))
        s["options"].extend(new)
    return d


def resources(panel,doc,review,plan):
    """Check actual choices against v1 and the independently registered permission scope."""
    original=frozen(panel["source"])
    fields=("calendar","teachers","students","rooms","travel","courses","patterns","published")
    if (any(digest(original[k])!=digest(doc[k]) for k in fields)
        or len(doc["sections"])!=len(original["sections"])):
        raise ValueError("Changed people, rights or calendars")
    _,rows,_,_=evidence()
    lengths=durations(rows)
    if set(rows)!=set(plan["open"]) or set(rows)!=set(review["events"]):
        raise ValueError("Missing shared resource")
    moves=[]
    clocks=[]
    seats={}
    teacher_minutes=Counter()
    room_minutes=Counter()
    for x,y in zip(original["sections"],doc["sections"],strict=True):
        k=x["id"]
        if {a:v for a,v in x.items() if a!="options"}!={a:v for a,v in y.items() if a!="options"}:
            raise ValueError("Changed section identity")
        o,=[z for z in y["options"] if z["id"]==plan["open"][k]]
        original_choice=x["options"][0]
        loc=o["room"]
        added=o["capacity"]-original_choice["capacity"]
        if loc!=original_choice["room"]:
            if k not in IDS or loc!=DEST or added!=panel["increment"]:
                raise ValueError("Unregistered room change")
            moves.append(k)
        elif added:
            raise ValueError("Extra seats in an unchanged room")
        if k in IDS:
            seats[k]=added
        cal=review["events"][k]
        if (o["teachers"]!=original_choice["teachers"] or sorted(d[0] for d in cal)!=sorted(rows[k]["calendar_dates"])
            or any(a!=cal[0][1] or a not in standard(rows[k]) or b-a!=lengths[k] or loc!=room
                   for _,a,b,room,_,_ in cal)):
            raise ValueError("Changed staffing, day or duration")
        if cal[0][1]!=as_minutes(rows[k]["start"]):
            clocks.append(k)
        t,=o["teachers"]
        teacher_minutes[t]+=len(cal)*lengths[k]
        room_minutes[loc]+=len(cal)*lengths[k]
    if teacher_minutes!={t["id"]:t["max_minutes"] for t in original["teachers"]}:
        raise ValueError("Different teaching budget")
    changed=sorted(set(moves+clocks))
    if changed!=sorted(k for k,v in plan["open"].items() if v!="listed"):
        raise ValueError("Invalid edit accounting")
    return dict(moves=sorted(moves),clocks=sorted(clocks),changes=changed,added=seats,
                teacher_minutes=dict(teacher_minutes),room_minutes=dict(room_minutes))


def reference(panel,doc,m):
    c=panel["source"]
    ref=registered()[1][c["scenario_id"]][0]
    if not ref["scores"]:
        return None
    d=frozen(c)
    original=freeze(d,variant=DESIGN["variant"])
    plan=expand(ref["packed"],original["member_ids"])
    raw=ref["raw"]
    review,score=signpost(d,original,dict(raw,plan=plan))
    if (not review or not review["valid"] or score!=ref["summary"] or
            digest(review["outcomes"])!=ref["scores"]["outcomes"] or plan["open"]!=doc["published"]):
        raise ValueError("Invalid v1 published candidate")
    # New permitted choices change the input hash but cannot change the observed v1 choices.
    plan=dict(plan,input_hash=m["input_hash"])
    checked,score2=signpost(doc,m,dict(raw,plan=plan))
    if (score2!=score or not checked["valid"] or checked["outcomes"]!=review["outcomes"]
            or checked["occupancy"]!=review["occupancy"] or resources(panel,doc,checked,plan)["changes"]):
        raise ValueError("The v1 allocation no longer replays")
    return checked,measure(doc,checked),plan


def evaluate(p,doc,mode,plan,review,prior):
    if not review or not review["valid"]:
        return None,None
    c=p["source"]
    n=c["cohort"]
    b=DESIGN["background"][c["background"]]["ise382"]
    upper=min(n,40+p["increment"]-b)
    budget=resources(p,doc,review,plan)
    people={x["id"]:x for x in doc["students"]}
    ise=other=0
    for uid,x in review["outcomes"].items():
        if uid.startswith("ISE-"):
            if x["complete"]:
                if len(x["sections"])!=7 or x["credits"]!=16 or x["required_met"]!=4:
                    raise ValueError("Not a complete registration")
                ise+=1
            elif x["sections"]:
                raise ValueError("Student received only part of the basket")
        else:
            if not x["complete"] or sorted(x["sections"])!=sorted(people[uid]["locked_sections"]):
                raise ValueError("Original request displaced")
            other+=1
    if (ise>upper or other!=c["N"]-n or ise+other!=review["K"] or review["required_met"]!=4*ise+other
        or any(review["occupancy"][k]["assigned"]!=ise+b or budget["added"][k]<ise+b-40 for k in IDS)
        or (ise and not budget["clocks"]) or (ise and c["gap"]==15 and "31628" not in budget["moves"])):
        raise ValueError("Time, seat or roster mismatch")
    baseline=registered()[1][c["scenario_id"]][1]
    prior_ise=baseline["scores"]["ise"] if baseline.get("scores") else None
    need=(95*n+99)//100
    values=measure(doc,review)
    cost=steps(c)
    facts=dict(ise=ise,other=other,required_for_95=need,ise_upper=upper,prior_ise=prior_ise,
               bound_reached=ise==upper,threshold_lower=cost["threshold_budget"],all_lower=cost["complete_budget"],
               threshold_certified=ise>=need and p["increment"]==cost["threshold_budget"],
               all_certified=ise==n and p["increment"]==cost["complete_budget"],
               budget=budget,outcomes=digest(review["outcomes"]),occupancy=review["occupancy"],
               groups=review["groups"],student=values["student"]["all"],served=values["student"]["active"],
               instructor=values["instructor"]["all"],comparison=paired(prior,review,values,mode,plan))
    return facts,(review,values,plan)


def manifest(p,d):
    m=freeze(d,variant=SPEC["variant"])
    if (m["N"]!=p["source"]["N"] or m["seed"]!=SPEC["seed"] or
        m["evidence_type"]!=SPEC["evidence"] or m["limits"]!=SPEC["limits"]):
        raise ValueError("Budget or roster not registered")
    return m


def registration():
    code={s:(BASE/s).read_text("utf8") for s in ("room_grid.py","room_run.py","data.py","run.py",
        "clocks.py","checks.py","../diagrams/run.py")}
    return dict(driver=digest(code),engine=environment()["code_sha256"],study=digest(SPEC),
                prior=registered()[0],grid=digest(list(panels())))


def replay(p,d,m,r,previous):
    method=r["mode"]
    if not previous:
        if r!=dict(mode=method,blocked="no_valid_predecessor"):
            raise ValueError("Missing baseline")
        return None
    raw=r["raw"]
    plan=expand(r["packed"],m["member_ids"])
    a,s=signpost(d,m,dict(raw,plan=plan))
    scores,previous=evaluate(p,d,method,plan,a,previous)
    if r["scores"]!=scores or s!=r["summary"] or s["pass_95"] is not None:
        raise ValueError("Decoded outcome differs")
    return previous


def worker(folder,label):
    p=next(r for r in panels() if r["scenario_id"]==label)
    d=build(p)
    m=manifest(p,d)
    head=read(folder/"registration.json")
    if (registration()!=head["version"] or head["inputs"][label]!=digest(m)):
        raise ValueError("Registration mismatch")
    prior=reference(p,d,m)
    for method in SPEC["methods"]:
        path=folder/(label+"-"+method+".json")
        if path.exists():
            item=read(path)
            if (item["registration"]!=digest(head) or item["scenario_id"]!=label or item["row"]["mode"]!=method):
                raise ValueError("Changed case")
            prior=replay(p,d,m,item["row"],prior)
            continue
        if not prior:
            r=dict(mode=method,blocked="no_valid_predecessor")
        else:
            save(path.with_suffix(".started"),dict(registration=digest(head),scenario_id=label,method=method))
            answer=candidate(d,m,method,prior)
            raw=answer["solver"]
            plan=raw.pop("plan")
            scores,prior=evaluate(p,d,method,plan,answer["audit"],prior)
            r=dict(mode=method,packed=compress(plan,m["member_ids"]),raw=raw,
                   scores=scores,summary=answer["summary"],environment=answer["environment"],
                   started_utc=answer["started_utc"],audit_s=answer["audit_s"])
        save(path,dict(registration=digest(head),scenario_id=label,row=r))
        a=r.get("scores") or {}
        print(label,method,r.get("raw",{}).get("status"),a.get("ise"),a.get("ise_upper"),
              a.get("budget",{}).get("changes"),flush=True)


def validate(report,deep=False):
    data=report["payload"]
    head=data["registration"]
    version=head["version"]
    original=registered()[1]
    if (digest(data)!=report["hash"] or version["study"]!=digest(SPEC) or
        version["prior"]!=registered()[0] or version["grid"]!=digest(list(panels())) or
        set(head["inputs"])!={x["scenario_id"] for x in panels()}):
        raise ValueError("Changed evidence or roster")
    for p,pair in zip(panels(),data["panels"],strict=True):
        c=p["source"]
        if pair["scenario_id"]!=p["scenario_id"]:
            raise ValueError("Missing panel")
        available=bool(original[c["scenario_id"]][0].get("scores"))
        if deep:
            d=build(p)
            m=manifest(p,d)
            if digest(m)!=head["inputs"][p["scenario_id"]]:
                raise ValueError("Input differs")
            prior=reference(p,d,m)
        for name,r in zip(SPEC["methods"],pair["runs"],strict=True):
            if not available:
                if r!=dict(mode=name,blocked="no_valid_predecessor"):
                    raise ValueError("No earlier witness")
                continue
            raw=r["raw"]
            s=r["summary"]
            a=r["scores"]
            if (r["mode"]!=name or raw["mode"]!=name or s["N"]!=c["N"] or s["pass_95"] is not None
                or r["environment"]["code_sha256"]!=version["engine"] or raw["seed"]!=SPEC["seed"]
                or any(raw[k]!=v for k,v in SPEC["limits"].items()) or raw["weights"]!=[1,1]
                or (name=="flow" and not (raw.get("package_matching") and raw.get("retain_incumbents")))):
                raise ValueError("Mismatched case or budget")
            available=a is not None
            bg=DESIGN["background"][c["background"]]["ise382"]
            if a and (a["ise_upper"]!=min(c["cohort"],40+p["increment"]-bg)
                or a["ise"]>a["ise_upper"] or a["other"]!=c["N"]-c["cohort"] or s["hard_violations"]
                or s["K"]!=a["ise"]+a["other"] or s["open_count"]!=29 or r["packed"] is None):
                raise ValueError("Invalid room or seat accounting")
            if deep:
                prior=replay(p,d,m,r,prior)
    return data


def process(action,folder,dst):
    if action=="verify":
        print(len(validate(read(dst),True)["panels"]),"panels checked")
        return
    head=dict(version=registration(),inputs={p["scenario_id"]:digest(manifest(p,build(p))) for p in panels()})
    if action=="run":
        folder.mkdir(exist_ok=False,parents=True)
        save(folder/"registration.json",head)
    if head!=read(folder/"registration.json"):
        raise ValueError("This experiment has changed")
    rows=[]
    for p in panels():
        label=p["scenario_id"]
        files=[folder/(label+"-"+k+".json") for k in SPEC["methods"]]
        if action!="collect" and not all(f.exists() for f in files):
            subprocess.run([sys.executable,"-m","university.viterbi.room_run","worker",
                            "--folder",str(folder),"--label",label],
                           check=True,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        runs=[]
        for f in files:
            cell=read(f)
            if cell["registration"]!=digest(head) or cell["scenario_id"]!=label:
                raise ValueError("Different checkpoint")
            runs.append(cell["row"])
        rows.append(dict(scenario_id=label,runs=runs))
    if action=="collect":
        data=dict(registration=head,panels=rows)
        report=dict(hash=digest(data),payload=data)
        validate(report,True)
        save(dst,report)
        print(len(rows),report["hash"])


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("run","resume","worker","collect","verify"))
    cli.add_argument("--folder",type=Path)
    cli.add_argument("--label")
    cli.add_argument("--archive",type=Path,default=ARCHIVE)
    arg=cli.parse_args()
    if arg.action!="verify" and not arg.folder:
        cli.error("Choose a new, local run directory")
    if arg.action=="worker":
        worker(arg.folder,arg.label)
    else:
        process(arg.action,arg.folder,arg.archive)
