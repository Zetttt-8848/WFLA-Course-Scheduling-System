"""Create an immutable experimental case file after each decision, restartable per method."""
from __future__ import annotations
from pathlib import Path
import argparse
import json
import time
from ..campus.runner import execute,read,save,environment
from ..campus.protocol import SPEC,scenarios,digest,freeze
from ..campus.witness import compact,replay
from ..campus.disrupt import design
from ..campus.comparison import plan_set
from ..campus.recovery import repair
from .profile import generate
from .registry import schools,variant,DESIGN


def normal_methods():
    yield "published","published",(1,1)
    yield "coverage","coverage",(1,1)
    yield "decomposed","decomposed",(1,1)
    for a,b in SPEC["comfort"]["weights"]:
        yield f"balanced-{a}-{b}","balanced",(a,b)


def incidents():
    return [x for x in scenarios() if x!="normal"]+[SPEC["extreme"]["id"]]


def event_for(doc,plan,identifier,seed):
    if identifier==SPEC["extreme"]["id"]:
        return design(doc,plan,identifier,seed=seed)
    which,severity=identifier.split(".")
    return design(doc,plan,which,severity,seed=seed)


def save_once(path,payload):
    if path.exists():
        if digest(read(path))!=digest(payload):
            raise ValueError(f"Incompatible run {path.name}. Use a new registration.")
    else:
        save(path,payload)


def verify_registration(doc,registered):
    selected=registered["variant"]
    if registered["design"]!=DESIGN or registered["protocol"]!=SPEC:
        raise ValueError("Experiment or threshold changed")
    if freeze(doc,variant=selected)!=registered["frozen"]:
        raise ValueError("Demand, configuration or deadline was changed")
    if doc["evidence_type"]!="synthetic":
        raise ValueError("Only the synthetic policy experiment is permitted")


def run_one(doc,folder,*,config=None,registered=None):
    """Normally run from an isolated clean checkout. Identical partial work may resume."""
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    school=doc["school_id"]
    phase=variant(school)
    env=environment()
    m=freeze(doc,variant=phase)
    identity=dict(design=DESIGN,protocol=SPEC,variant=phase,environment=env,frozen=m,
                  strategies=SPEC["repairs"],events=incidents(),config=config or {})
    if registered is not None:
        verify_registration(doc,registered)
    save_once(folder/"registration.json",identity)
    save_once(folder/"instance.json",doc)
    for label,mode,weights in normal_methods():
        path=folder/("normal-"+label+".json")
        if not path.exists():
            b=execute(doc,variant=phase,manifest=m,mode=mode,weights=weights,**(config or {}))
            save(path,compact(b))
        record=read(path)
        replay(doc,m,record)
        print(school,"normal",label,record["summary"]["K"],m["N"],record["log"]["status"],
              round(record["log"]["runtime_s"],3),flush=True)
    incumbent=read(folder/"normal-balanced-1-1.json")
    plan,check=replay(doc,m,incumbent)
    if not plan or not check["valid"]:
        for scenario in incidents():
            save_once(folder/(scenario+".json"),dict(scenario=scenario,skip="no_verified_incumbent"))
        return
    for scenario in incidents():
        path=folder/(scenario+".json")
        if path.exists():
            continue
        shock=event_for(doc,plan,scenario,m["seed"])
        save_once(folder/"events"/(scenario+".json"),shock)
        result=repair(doc,plan,shock,variant=phase)
        rows={}
        for key,b in result["methods"].items():
            rows[key]=dict(certificate=compact(b),recovery_s=b["change"]["recovery_s"],
                           change_hash=digest(b["change"]))
        save(path,dict(scenario=scenario,incident_hash=digest(shock),impact_hash=digest(result["impact"]),
                       detection_s=result["detection_s"],methods=rows))
        print(school,scenario,"affected",len(result["impact"]["affected"]),
              *(r["certificate"]["summary"]["K"] for r in rows.values()),flush=True)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--split",choices=("development","transfer"),required=True)
    cli.add_argument("--out",required=True,type=Path)
    cli.add_argument("--school",action="append",help="Use only selected domains in the registered split")
    cli.add_argument("--partition",type=int,default=0)
    cli.add_argument("--parts",type=int,default=1)
    args=cli.parse_args()
    keys=schools(args.split)
    if not 0<=args.partition<args.parts or set(args.school or ())-set(keys):
        cli.error("Unknown school or wrong split / partition")
    for i,key in enumerate(keys):
        if i%args.parts==args.partition and (not args.school or key in args.school):
            run_one(generate(key),args.out/key)


if __name__=="__main__":
    main()
