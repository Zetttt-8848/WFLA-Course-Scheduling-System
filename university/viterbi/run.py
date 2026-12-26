"""Run every registered cell once, with compact per-person witnesses and independent replay."""
from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
import sys

from ..campus.protocol import digest,freeze
from ..campus.runner import read,save,environment,signpost,execute
from ..diagrams.run import compress,expand
from .grid import BASE,DESIGN,cases
from .data import build
from .clocks import proof,contact
from .checks import evaluate,bound

ARCHIVE=BASE/"runs.json"


def identity(c,d):
    m=freeze(d,variant=DESIGN["variant"])
    if (m["N"]!=c["N"] or m["seed"]!=DESIGN["seed"] or m["limits"]!=DESIGN["limits"]
           or m["evidence_type"]!=DESIGN["evidence_type"] or m["scenario_id"]!=c["scenario_id"]):
        raise ValueError("Registration differs from scenario")
    return dict(case=c,manifest=digest(m))


def version():
    files=("grid.py","data.py","checks.py","clocks.py","run.py","../diagrams/run.py")
    return dict(engine=environment()["code_sha256"],study=digest(DESIGN),
                driver=digest({k:(BASE/k).read_text("utf8") for k in files}))


def registration():
    return dict(**version(),cells=[identity(c,build(c)) for c in cases()],
                time_proof=proof(),contacts=list(contact()))


def candidate(doc,registration,method,prior):
    config={}
    if method=="flow":
        config.update(before=prior[2],match_before=True,retain=True)
    elif method=="rest":
        config.update(before=prior[2])
    elif method=="published":
        config.update(retain=True)
    else:
        raise ValueError("Unknown stage")
    return execute(doc,manifest=registration,variant=registration["variant"],mode=method,**config)


def replay(c,doc,m,method,r,prior):
    if r["mode"]!=method:
        raise ValueError("Unexpected order")
    if method!="published" and not prior:
        if r!=dict(mode=method,blocked="no_valid_predecessor"):
            raise ValueError("Stage after missing allocation")
        return None
    raw=r["raw"]
    if (raw["mode"]!=method or raw["seed"]!=m["seed"] or raw["weights"]!=[1,1]
        or any(raw[k]!=v for k,v in m["limits"].items()) or
        (method!="rest" and not raw["retain_incumbents"]) or
        (method=="flow" and not raw["package_matching"])):
        raise ValueError("Seed, objective or budget mismatch")
    plan=expand(r["packed"],m["member_ids"])
    review,summary=signpost(doc,m,dict(raw,plan=plan))
    scores,prior=evaluate(c,doc,method,plan,review,prior)
    if (scores!=r["scores"] or summary!=r["summary"] or summary["pass_95"] is not None):
        raise ValueError("Reconstructed occupancy, roster or coverage differs")
    return prior


def worker(folder,label):
    head=read(folder/"registration.json")
    c=next(c for c in cases() if c["scenario_id"]==label)
    doc=build(c)
    inputs=identity(c,doc)
    if (any(head.get(k)!=v for k,v in version().items()) or inputs not in head["cells"]):
        raise ValueError("Use a new directory for altered engine or inputs")
    m=freeze(doc,variant=DESIGN["variant"])
    before=None
    for method in DESIGN["methods"]:
        file=folder/(label+"-"+method+".json")
        if file.exists():
            old=read(file)
            if old["registration"]!=digest(head) or old["scenario_id"]!=label:
                raise ValueError("Wrong checkpoint")
            before=replay(c,doc,m,method,old["row"],before)
            continue
        if method!="published" and not before:
            r=dict(mode=method,blocked="no_valid_predecessor")
        else:
            attempt=folder/(label+"-"+method+".started")
            # An interrupted optimization requires an explicit review. Never silently take a best retry.
            save(attempt,dict(method=method,scenario_id=label,registration=digest(head)))
            result=candidate(doc,m,method,before)
            raw=result["solver"]
            plan=raw.pop("plan")
            scores,before=evaluate(c,doc,method,plan,result["audit"],before)
            r=dict(mode=method,raw=raw,packed=compress(plan,m["member_ids"]),
                   environment=result["environment"],started_utc=result["started_utc"],audit_s=result["audit_s"],
                   scores=scores,summary=result["summary"])
        save(file,dict(registration=digest(head),scenario_id=label,row=r))
        print(label,method,r.get("raw",{}).get("status"),r.get("summary",{}).get("K"),
              (r.get("scores") or {}).get("edits"),flush=True)


def validate(report,deep=False):
    data=report["payload"]
    head=data["registration"]
    if (digest(data)!=report["hash"] or head["study"]!=digest(DESIGN) or head["time_proof"]!=proof()
          or head["contacts"]!=list(contact())):
        raise ValueError("Registration or input evidence changed")
    for c,t,p in zip(cases(),head["cells"],data["panels"],strict=True):
        label=c["scenario_id"]
        if t["case"]!=c or p["scenario_id"]!=label:
            raise ValueError("Missing test or changed denominator")
        if deep:
            d=build(c)
            if identity(c,d)!=t:
                raise ValueError("Input digest changed")
            m=freeze(d,variant=DESIGN["variant"])
            before=None
        available=True
        for method,r in zip(DESIGN["methods"],p["runs"],strict=True):
            if not available:
                if r!=dict(mode=method,blocked="no_valid_predecessor"):
                    raise ValueError("Score after invalid predecessor")
                continue
            s=r["summary"]
            a=r["scores"]
            raw=r["raw"]
            if (r["mode"]!=method or raw["mode"]!=method or s["N"]!=c["N"] or s["pass_95"] is not None or
                r["environment"]["code_sha256"]!=head["engine"] or raw["seed"]!=DESIGN["seed"] or
                any(raw[k]!=v for k,v in DESIGN["limits"].items())):
                raise ValueError("Mismatched case, code or budget")
            available=a is not None
            if a and (a["limits"]!=bound(c,method) or s["hard_violations"] or a["ise"]+a["other"]!=s["K"]
                or a["ise"]>a["limits"]["ise_upper"] or s["open_count"]!=29 or r["packed"] is None):
                raise ValueError("Invalid service accounting")
            if deep:
                before=replay(c,d,m,method,r,before)
    return data


def process(action,folder,dst):
    if action=="verify":
        print(len(validate(read(dst),True)["panels"]),"panels checked")
        return
    head=registration()
    if action=="run":
        folder.mkdir(exist_ok=False,parents=True)
        save(folder/"registration.json",head)
    if head!=read(folder/"registration.json"):
        raise ValueError("Different run")
    panels=[]
    for c in cases():
        label=c["scenario_id"]
        files=[folder/(label+"-"+k+".json") for k in DESIGN["methods"]]
        if action!="collect" and not all(f.exists() for f in files):
            subprocess.run([sys.executable,"-m","university.viterbi.run","worker","--label",label,
                          "--folder",str(folder)],check=True,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        rows=[]
        for f in files:
            block=read(f)
            if block["registration"]!=digest(head) or block["scenario_id"]!=label:
                raise ValueError("Different study or group")
            rows.append(block["row"])
        panels.append(dict(scenario_id=label,runs=rows))
    if action=="collect":
        data=dict(registration=head,panels=panels)
        report=dict(payload=data,hash=digest(data))
        validate(report,True)
        save(dst,report)
        print(len(panels),report["hash"])


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("run","resume","worker","collect","verify"))
    cli.add_argument("--folder",type=Path)
    cli.add_argument("--label")
    cli.add_argument("--archive",type=Path,default=ARCHIVE)
    arg=cli.parse_args()
    if arg.action!="verify" and not arg.folder:
        cli.error("Use a local run directory")
    if arg.action=="worker":
        worker(arg.folder,arg.label)
    else:
        process(arg.action,arg.folder,arg.archive)
