"""Cross-check exact integer diagram search against two enumeration baselines."""
from __future__ import annotations
import argparse
from pathlib import Path
import subprocess
import sys

from ..campus.metrics import measure
from ..campus.protocol import digest, freeze
from ..campus.runner import read, save, execute, environment, signpost
from .design import HERE, SPEC, build, identity, bound

ARCHIVE=HERE/"witnesses.json"


def registration():
    return dict(study=digest(SPEC),engine=environment()["code_sha256"],
                driver=digest({p:(HERE/p).read_text("utf8") for p in ("design.py","run.py")}),
                inputs=[identity(c,build(c)) for c in SPEC["cases"]])


def compress(plan,ids):
    if plan is None:
        return None
    if sorted(plan["assignments"])!=ids:
        raise ValueError("Roster does not match")
    labels={}
    patterns=[]
    by_id=[]
    for uid in ids:
        item=plan["assignments"][uid]
        key=digest(item)
        if key not in labels:
            labels[key]=len(patterns)
            patterns.append(item)
        by_id.append(labels[key])
    return dict(open=plan["open"],input_hash=plan["input_hash"],patterns=patterns,by_id=by_id,
                plan_hash=digest(plan))


def expand(packed,ids):
    if packed is None:
        return None
    index=packed["by_id"]
    if (len(index)!=len(ids) or any(type(i) is not int for i in index) or
            set(index)!=set(range(len(packed["patterns"])))):
        raise ValueError("Invalid profile assignment")
    value=dict(input_hash=packed["input_hash"],open=packed["open"],
               assignments={uid:packed["patterns"][i] for uid,i in zip(ids,index)})
    if digest(value)!=packed["plan_hash"]:
        raise ValueError("Assignment digest differs")
    return value


def metrics(doc,a):
    if a is None:
        return None
    if not a["valid"]:
        raise ValueError("Independent checker rejected a candidate")
    measured=measure(doc,a)
    return dict(groups=a["groups"],outcomes_hash=digest(a["outcomes"]),
                open_hash=digest(a["occupancy"]),K_upper=bound(doc),
                student=measured["student"]["all"],instructor=measured["instructor"]["all"])


def suffix(case,method):
    return case["id"]+"-"+method


def work(folder,label):
    # One fresh interpreter per cell. No student data or plans are supplied by CLI.
    case,method=next((c,k) for c in SPEC["cases"] for k in SPEC["methods"] if suffix(c,k)==label)
    head=read(folder/"registration.json")
    doc=build(case)
    if (head["study"]!=digest(SPEC) or head["engine"]!=environment()["code_sha256"]
            or identity(case,doc)!=head["inputs"][SPEC["cases"].index(case)]):
        raise ValueError("Changed registration")
    result=execute(doc,mode=method,variant=SPEC["variant"],max_routes=SPEC["expansion_cap"],
                   retain=SPEC["retention"])
    raw=result["solver"]
    packed=compress(raw.pop("plan"),result["manifest"]["member_ids"])
    data=metrics(doc,result["audit"])
    save(folder/(label+".json"),dict(label=label,registration=digest(head),raw=raw,
         packed=packed,metrics=data,summary=result["summary"],audit_s=result["audit_s"],
         environment=result["environment"],started_utc=result["started_utc"]))
    print(label,raw["status"],result["summary"]["K"],round(raw["runtime_s"],3),
          raw.get("flow_arcs"),raw.get("limit_reason"),flush=True)


def launch(folder,action):
    head=registration()
    if action=="run":
        folder.mkdir(parents=True,exist_ok=False)
        save(folder/"registration.json",head,pretty=True)
    elif read(folder/"registration.json")!=head:
        raise ValueError("Different inputs or code")
    for case in SPEC["cases"]:
        for mode in SPEC["methods"]:
            tag=suffix(case,mode)
            file=folder/(tag+".json")
            if file.exists():
                row=read(file)
                if row["registration"]!=digest(head) or row["label"]!=tag:
                    raise ValueError("Invalid checkpoint")
                continue
            subprocess.run([sys.executable,"-m","university.diagrams.run","worker","--folder",str(folder),
                            "--label",tag],check=True,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))


def check(head,case,mode,row,doc,deep):
    raw=row["raw"]
    n=case["N"]
    score=row["summary"]
    a=row["metrics"]
    if (head["study"]!=digest(SPEC) or row["registration"]!=digest(head) or row["label"]!=suffix(case,mode)
            or raw["mode"]!=mode or any(raw[k]!=v for k,v in SPEC["limits"].items())
            or raw["seed"]!=SPEC["seed"] or row["environment"]["code_sha256"]!=head["engine"]
            or score["N"]!=n or score["pass_95"] is not None):
        raise ValueError("Registration, limits, or scope changed")
    if a is not None:
        if (score["K"]>case["limit"] or a["K_upper"]!=case["limit"] or score["hard_violations"]
                or not row["packed"] or raw["status"] not in ("OPTIMAL","FEASIBLE")
                or raw["candidate_s"]>raw["seconds"] or len(row["packed"]["by_id"])!=n):
            raise ValueError("Invalid service or time claim")
        for axis in ("major","year","campus","discipline","major_year"):
            groups=[g for g in a["groups"] if g["axis"]==axis]
            if sum(g["N"] for g in groups)!=n or sum(g["K"] for g in groups)!=score["K"]:
                raise ValueError("The synthetic track partitions do not reconcile")
    elif row["packed"] is not None or score["K"] is not None or score["threshold_met"] is not None:
        raise ValueError("A missing assignment cannot be scored")
    if deep:
        m=freeze(doc,variant=SPEC["variant"])
        plan=expand(row["packed"],m["member_ids"])
        review,s=signpost(doc,m,dict(raw,plan=plan))
        if s!=score or metrics(doc,review)!=a:
            raise ValueError("Independent audit and report disagree")


def inspect(report,deep=False):
    if digest(report["payload"])!=report["hash"]:
        raise ValueError("Archive changed")
    body=report["payload"]
    head=body["registration"]
    if len(body["rows"])!=len(SPEC["cases"])*len(SPEC["methods"]) or len(head["inputs"])!=len(SPEC["cases"]):
        raise ValueError("Missing or duplicate cells")
    entries=iter(body["rows"])
    for i,case in enumerate(SPEC["cases"]):
        doc=build(case) if deep else None
        if deep and identity(case,doc)!=head["inputs"][i]:
            raise ValueError("Instance changed")
        proven=set()
        for mode in SPEC["methods"]:
            row=next(entries)
            check(head,case,mode,row,doc,deep)
            if row["raw"]["complete_search"]:
                proven.add(tuple((x["name"],x["value"]) for x in row["raw"]["stages"] if x.get("value")))
        if len(proven)>1:
            raise ValueError("Conflicting proven objectives")
    return body


def collect(folder,dst):
    head=read(folder/"registration.json")
    if head!=registration():
        raise ValueError("Collect under the originally frozen code and data")
    body=dict(registration=head,rows=[read(folder/(suffix(c,k)+".json"))
              for c in SPEC["cases"] for k in SPEC["methods"]])
    report=dict(payload=body,hash=digest(body))
    inspect(report,True)
    save(dst,report)
    print(len(body["rows"]),report["hash"])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=["run","resume","worker","collect","verify"])
    parser.add_argument("--folder",type=Path)
    parser.add_argument("--label")
    parser.add_argument("--archive",type=Path,default=ARCHIVE)
    args=parser.parse_args()
    if args.action=="verify":
        print(len(inspect(read(args.archive),True)["rows"]),"independently checked")
    elif args.folder is None:
        parser.error("Specify a local checkpoint folder")
    elif args.action=="collect":
        collect(args.folder,args.archive)
    elif args.action=="worker":
        work(args.folder,args.label)
    else:
        launch(args.folder,args.action)
