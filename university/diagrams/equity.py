"""Fresh prepublication allocations and person-level changes, using frozen v1 demand."""
from __future__ import annotations

import argparse
from fractions import Fraction
from pathlib import Path
import subprocess
import sys

from ..campus.protocol import digest,freeze
from ..campus.runner import read,save,environment,execute,signpost
from ..campus.metrics import measure,comparison
from .design import HERE,SPEC,build,bound,identity
from .ledger import FAIR
from .run import ARCHIVE,compress,expand,inspect,metrics

DEST=HERE/"balanced.json"


def inputs():
    previous=read(ARCHIVE)
    grid=inspect(previous)
    source={r["label"].removesuffix("-flow"):r for r in grid["rows"] if r["raw"]["mode"]=="flow"}
    if set(source)!={c["id"] for c in SPEC["cases"]} or any((
        FAIR["limits"]!=SPEC["limits"],FAIR["cap"]!=SPEC["expansion_cap"],FAIR["seed"]!=SPEC["seed"],
        FAIR["attempts"]!=1)):
        raise ValueError("Different baseline or trial grid")
    return previous["hash"],grid["registration"]["inputs"],source


def spec():
    ref,_,_=inputs()
    return dict(archive=ref,criteria=digest(FAIR),driver=digest({k:(HERE/k).read_text("utf8")
           for k in ("design.py","run.py","equity.py")}),engine=environment()["code_sha256"])


def minimum(score):
    return dict(K=score["K"],required_met=score["required_met"])


def comparison_row(doc,baseline,review):
    m=freeze(doc,variant=SPEC["variant"])
    before=expand(baseline["packed"],m["member_ids"])
    a,s=signpost(doc,m,dict(baseline["raw"],plan=before))
    if (not a or not a["valid"] or s!=baseline["summary"] or a["K"]!=bound(doc)
            or digest(a["outcomes"])!=baseline["metrics"]["outcomes_hash"]):
        raise ValueError("Invalid reference or insufficient evidence of the cut")
    if review is None:
        return None
    results=comparison(a,review,measure(doc,a),measure(doc,review))
    gains=[u for u,x in review["outcomes"].items() if x["complete"] and not a["outcomes"][u]["complete"]]
    mandatory=[u for u,x in review["outcomes"].items() if x["required_met"]>a["outcomes"][u]["required_met"]]
    changes=dict(gained=sorted(gains),lost=results["lost"],required_gain=sorted(mandatory),
                 required_loss=results["mandatory_losses"])
    counts={k:len(v) for k,v in changes.items()}
    if (counts["gained"]!=counts["lost"] or review["K"]<a["K"]
            or review["required_met"]<a["required_met"]):
        raise ValueError("Lost an aggregate service guarantee")
    # Hash the full paired ledger. Retain the aggregate distributions and both
    # signs separately so improvements cannot hide personal deterioration.
    paired={}
    for role in ("student","instructor"):
        item=results[role]
        paired[role]=dict(common=item["common"],changes_hash=digest(item["deltas"]),
            paired=item["paired"],all_before=item["all_before"],all_after=item["all_after"])
    def lowest(outcome):
        return min(Fraction(x["K"],x["N"]) for x in outcome["groups"])
    # A disjoint, equal-size major partition implies a simultaneous upper bound.
    groups=[x for x in review["groups"] if x["axis"]=="major"]
    n=groups[0]["N"]
    if (not all(len(u["majors"])==1 for u in doc["students"]) or
        len({g["N"] for g in groups})!=1 or n*len(groups)!=m["N"]):
        raise ValueError("This ratio certificate requires a single-major equal partition")
    upper=Fraction(bound(doc)//len(groups),n)
    if lowest(review)>upper:
        raise ValueError("Impossible group guarantee")
    return dict(counts=counts,exchanges_hash=digest(changes),paired=paired,
        prior_min=str(lowest(a)),minimum=str(lowest(review)),upper=str(upper),
        optimal=lowest(review)==upper,retaining_all_can_improve=False,
        prior_below=s["groups_below"],below=sum(not g["threshold_met"] for g in review["groups"]))


def work(folder,name):
    _,templates,source=inputs()
    head=read(folder/"registration.json")
    if spec()!=head:
        raise ValueError("Different study")
    i=next(i for i,c in enumerate(SPEC["cases"]) if c["id"]==name)
    case=SPEC["cases"][i]
    doc=build(case)
    if identity(case,doc)!=templates[i]:
        raise ValueError("Demand or supply changed")
    bundle=execute(doc,mode="fair_flow",variant=SPEC["variant"],retain=True,max_routes=FAIR["cap"],
                   service_minimum=minimum(source[name]["summary"]))
    raw=bundle["solver"]
    plan=compress(raw.pop("plan"),bundle["manifest"]["member_ids"])
    stats=metrics(doc,bundle["audit"])
    comparison_data=comparison_row(doc,source[name],bundle["audit"])
    row=dict(case=name,registration=digest(head),raw=raw,summary=bundle["summary"],packed=plan,
             started_utc=bundle["started_utc"],environment=bundle["environment"],audit_s=bundle["audit_s"],
             metrics=stats,comparison=comparison_data)
    save(folder/(name+".json"),row)
    print(name,raw["status"],bundle["summary"]["K"],comparison_data and comparison_data["minimum"],
          comparison_data and comparison_data["counts"],flush=True)


def validated(archive,deep=False):
    original,templates,source=inputs()
    data=archive["payload"]
    head=data["head"]
    if (digest(data)!=archive["hash"] or head["archive"]!=original or head["criteria"]!=digest(FAIR)
       or len(data["rows"])!=len(SPEC["cases"])):
        raise ValueError("Incorrect study hash or trial count")
    for case,row,template in zip(SPEC["cases"],data["rows"],templates,strict=True):
        name=case["id"]
        raw=row["raw"]
        a=row["summary"]
        paired=row["comparison"]
        prior=source[name]["summary"]
        if (row["case"]!=name or row["registration"]!=digest(head) or raw["mode"]!="fair_flow"
                or raw["seed"]!=FAIR["seed"] or any(raw[k]!=v for k,v in FAIR["limits"].items())
                or row["environment"]["code_sha256"]!=head["engine"] or raw["service_minimum"]!=minimum(prior)
                or a["pass_95"] is not None or a["N"]!=case["N"]):
            raise ValueError("Incorrect case or limits")
        if a["K"] is not None:
            g=paired["counts"]
            share=Fraction(paired["minimum"])
            if (a["K"]!=prior["K"] or a["required_met"]<prior["required_met"]
                    or g["gained"]!=g["lost"] or a["hard_violations"]!=0
                    or share>Fraction(paired["upper"]) or paired["optimal"]!=(share==Fraction(paired["upper"]))
                    or paired["retaining_all_can_improve"] or a["groups_below"]!=paired["below"]):
                raise ValueError("Broken cohort accounting")
            if raw["complete_search"]:
                stage=next(s for s in raw["stages"] if s["name"]=="worst_group_scaled")
                if -stage["value"]!=int(share*raw["ratio_scale"]):
                    raise ValueError("Objective and worst group differ")
        elif row["packed"] or paired or row["metrics"]:
            raise ValueError("Unexpected score without a usable plan")
        if deep:
            doc=build(case)
            if identity(case,doc)!=template:
                raise ValueError("Original roster or timetable changed")
            m=freeze(doc,variant=SPEC["variant"])
            restored=expand(row["packed"],m["member_ids"])
            review,score=signpost(doc,m,dict(raw,plan=restored))
            if (score!=a or metrics(doc,review)!=row["metrics"] or
                    comparison_row(doc,source[name],review)!=paired):
                raise ValueError("Paired raw-input audit differs")
    return data


def process(action,folder,output=DEST):
    if action=="verify":
        print(len(validated(read(output),True)["rows"]),"paired checks passed")
        return
    head=spec()
    if action=="run":
        folder.mkdir(exist_ok=False,parents=True)
        save(folder/"registration.json",head)
    if read(folder/"registration.json")!=head:
        raise ValueError("Use original sources and code")
    rows=[]
    for c in SPEC["cases"]:
        path=folder/(c["id"]+".json")
        if action in ("run","resume") and not path.exists():
            subprocess.run([sys.executable,"-m","university.diagrams.equity","worker","--label",c["id"],
                            "--folder",str(folder)],check=True,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        entry=read(path)
        if entry["case"]!=c["id"] or entry["registration"]!=digest(head):
            raise ValueError("Wrong trial")
        rows.append(entry)
    if action=="collect":
        payload=dict(head=head,rows=rows)
        report=dict(payload=payload,hash=digest(payload))
        validated(report,True)
        save(output,report)
        print(len(rows),report["hash"])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["run","resume","worker","collect","verify"])
    p.add_argument("--folder",type=Path)
    p.add_argument("--label")
    p.add_argument("--archive",type=Path,default=DEST)
    args=p.parse_args()
    if args.action!="verify" and not args.folder:
        p.error("Specify a local folder")
    if args.action=="worker":
        work(args.folder,args.label)
    else:
        process(args.action,args.folder,args.archive)
