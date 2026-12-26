"""Couple capacity tiers under a single disruption budget, retaining all projection failures."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from time import monotonic

from ..campus.protocol import digest
from ..campus.runner import read,save,environment,peak_mib
from .observation import BASE
from .fleet_bounds import prepare
from .fleet_trial import ARCHIVE as PRIOR, starting, validate as earlier
from .fleet_check import confirmed, fits, envelope
from .reserve_check import independent
from .portfolio_check import derive, optimum, slack

ARCHIVE=BASE/"portfolio_results.json"
CFG=read(BASE/"portfolio.json")


def inputs():
    prior=read(PRIOR)
    if prior["hash"]!=CFG["prior"]:
        raise ValueError("Changed comparative cohort")
    summary=earlier(prior)["95"]
    files=["portfolio_trial","portfolio_check","portfolio_search","fleet_search","fleet_check","fleet_trial",
           "reserve_check","verify_restore","restore","color_repair"]
    identity=dict(protocol=digest(CFG),lower=summary["lower"],
        source=digest({k:(BASE/(k+".py")).read_text("utf8") for k in files}))
    old={r["scenario_id"]:r for r in prior["payload"]["rows"] if r["goal"]=="95"}
    return identity,old


def observe(source,baseline,previous,old):
    v7=prepare()
    active={}
    reused={}
    for graph,groups,actual,arm,rooms,original in starting(source,baseline):
        tag=arm["scenario_id"]
        prior=old[tag]
        saved=read(previous/(tag+"-95.json"))
        if saved["record"]!=prior or digest(prior)!=saved["hash"]:
            raise ValueError("Tampered reference witness")
        record=v7[tag]["95"]
        current=prior["score"]
        t=monotonic()
        cache=independent(actual,rooms,original)
        result=confirmed(actual,rooms,original,record,current["sizes"],saved["plan"],prepared=cache)
        if result!=current:
            raise ValueError("Cannot confirm v8 witness")
        reused[tag]=dict(score=result,check_s=monotonic()-t)
        if prior["fallback"]:
            active[tag]=(graph,groups,actual,rooms,original,record,cache)
    if set(reused)!=set(old):
        raise ValueError("Missing closure")
    return active,reused


def cycle(folder, spec, tag, context, candidate, round_id, fresh):
    path=folder/f"{round_id:03d}"/(tag+".json")
    signature=digest([spec,tag,candidate,round_id])
    graph,groups,actual,rooms,initial,record,cache=context
    allowed=record["affected"]-record["required"]
    if fresh and not path.exists():
        from .portfolio_search import separate
        from .fleet_search import attempt
        start=monotonic()
        plan,history=attempt(graph,rooms,initial,allowed,candidate)
        proof=[]
        log=None
        if plan is None:
            proof,log=separate(graph,groups,actual,cache[1],candidate)
        elapsed=monotonic()-start
        new=True
    else:
        saved=read(path)
        row,plan,proof=saved["record"],saved["plan"],saved["proof"]
        if row["signature"]!=signature or digest(row)!=saved["hash"] or digest(proof)!=row["proof"]:
            raise ValueError("Invalid intermediate state")
        new=False
    start=monotonic()
    result=certificate=None
    if plan is not None:
        result=confirmed(actual,rooms,initial,record,candidate,plan,prepared=cache)
        if proof:
            raise ValueError("Inconsistent proof")
    else:
        certificate=derive(actual,cache[1],proof,allowed)
        rule=certificate["inequality"]
        certificate["excess"]=slack(candidate,rule)
    if new:
        row=dict(scenario_id=tag,signature=signature,proof=digest(proof),history=history,score=result,
                 certificate=certificate,lp=log,elapsed_s=elapsed,check_s=monotonic()-start,peak_mib=peak_mib())
        save(path,dict(record=row,hash=digest(row),plan=plan,proof=proof))
    elif (row["score"]!=result or row["certificate"]!=certificate or row["scenario_id"]!=tag):
        raise ValueError("Changed feasibility check")
    return row


def conclusions(log, feasible, proposed):
    witness={}
    for tag,attempts in feasible.items():
        good=[(j,r) for j,r in attempts if fits(r["sizes"],proposed["vector"])]
        j,row=good[-1] if good else attempts[0]
        witness[tag]=dict(source=j,score=row)
    seats=envelope([k["score"] for k in witness.values()],len(proposed["vector"]))
    if sum(seats)<proposed["seats"]:
        raise ValueError("Constructive upper violates reserve bound")
    return dict(upper=seats,seats=sum(seats),lower=proposed["seats"],
        exact=sum(seats)==proposed["seats"],rounds=len(log),source=witness)


def validate(archive):
    data=archive["result"]
    id_,old=inputs()
    if data["inputs"]!=id_ or archive["hash"]!=digest(data):
        raise ValueError("Wrong portfolio method or cohort")
    trial={tag:[(0,r["score"])] for tag,r in old.items()}
    exposed={k for k,v in old.items() if v["fallback"]}
    cuts=[]
    for index,entry in enumerate(data["rounds"],1):
        proposed=optimum(id_["lower"],cuts)
        fleet=proposed["vector"]
        required={k for k in exposed if not any(fits(r["sizes"],fleet) for j,r in trial[k])}
        if proposed!=entry["proposal"] or required!={a["scenario_id"] for a in entry["evaluated"]} or (
                len(required)!=len(entry["evaluated"])):
            raise ValueError("Trial did not cover required cases")
        for a in entry["evaluated"]:
            tag=a["scenario_id"]
            if a["signature"]!=digest([data["header"],tag,fleet,index]) or not a["history"]:
                raise ValueError("Mismatched trial record")
            if a["score"] is not None:
                r=a["score"]
                if (not fits(r["sizes"],fleet) or r["recovered"]<0 or
                    r["missing"]+r["recovered"]!=old[tag]["score"]["missing"]+old[tag]["score"]["recovered"]):
                    raise ValueError("Wrong recovered denominator")
                trial[tag].append((index,r))
            else:
                c=a["certificate"]
                rule=c["inequality"]
                if c["excess"]!=slack(fleet,rule) or slack(old[tag]["score"]["sizes"],rule)<0:
                    raise ValueError("Necessary bound contradicts prior placement")
                if c["excess"]<0:
                    cuts.append(rule)
    proved=optimum(id_["lower"],cuts)
    result=conclusions(data["rounds"],trial,proved)
    if result!=data["outcome"] or set(data["replays"])!=set(old):
        raise ValueError("Changed outcomes")
    for k,v in result["source"].items():
        cov=data["replays"][k]
        if v["score"]["assignment_hash"]!=cov["assignment_hash"] or cov["check_s"]<0:
            raise ValueError("Incorrect final replay")
    return result


def run(action,source,baseline,previous,folder,archive):
    spec,old=inputs()
    head=folder/"header.json"
    if action=="run" and not head.exists():
        save(head,dict(inputs=spec,environment=environment()))
    header=read(head)
    if header["inputs"]!=spec:
        raise ValueError("Different comparison")
    active,initial=observe(source,baseline,previous,old)
    print("Replayed",len(initial),"active",len(active),flush=True)
    pool={k:[(0,r["score"])] for k,r in initial.items()}
    rounds=[]
    cuts=[]
    for index in range(1,CFG["rounds_initial"]+1):
        proposed=optimum(spec["lower"],cuts)
        fleet=proposed["vector"]
        new=[]
        print("candidate",index,proposed,flush=True)
        t=len(cuts)
        for tag,values in sorted(active.items()):
            if any(fits(s["sizes"],fleet) for _,s in pool[tag]):
                continue
            row=cycle(folder,header,tag,values,fleet,index,action=="run")
            new.append(row)
            if row["score"] is None:
                bound=row["certificate"]
                if bound["excess"]<0:
                    cuts.append(bound["inequality"])
                print(tag,bound["excess"],bound["inequality"],flush=True)
            else:
                pool[tag].append((index,row["score"]))
        rounds.append(dict(proposal=proposed,evaluated=new))
        if len(cuts)==t:
            break
    result=conclusions(rounds,pool,optimum(spec["lower"],cuts))
    closed={}
    for tag,v in result["source"].items():
        j,score=v["source"],v["score"]
        if not fits(score["sizes"],result["upper"]):
            raise ValueError("Unable to reuse placement against inventory")
        if not j:
            # The full dated v8 solution was already checked in observe(), with
            # exactly its own smaller room sizes. Monotonicity proves this fit.
            check_s=initial[tag]["check_s"]
        else:
            _,_,actual,rooms,original,record,cache=active[tag]
            saved=read(folder/f"{j:03d}"/(tag+".json"))
            t=monotonic()
            r=confirmed(actual,rooms,original,record,result["upper"],saved["plan"],prepared=cache)
            check_s=monotonic()-t
            if r!=score:
                raise ValueError("Failed on common fleet")
        closed[tag]=dict(assignment_hash=score["assignment_hash"],check_s=check_s)
    if action=="run" and not (folder/"replays.json").exists():
        save(folder/"replays.json",closed)
    known=read(folder/"replays.json")
    if {k:v["assignment_hash"] for k,v in known.items()}!={k:v["assignment_hash"] for k,v in closed.items()}:
        raise ValueError("Different replay")
    payload=dict(inputs=spec,header=header,replays=known,rounds=rounds,outcome=result)
    packed=dict(result=payload,hash=digest(payload))
    validate(packed)
    if action=="collect":
        save(archive,packed)
    elif action=="verify" and packed!=read(archive):
        raise ValueError("Incorrect archive")
    print(action,packed["hash"],{k:v for k,v in result.items() if k!="source"},flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("run","collect","verify"))
    for arg in ("source","baseline","previous","folder"):
        cli.add_argument("--"+arg,required=True,type=Path)
    cli.add_argument("--archive",type=Path,default=ARCHIVE)
    opts=cli.parse_args()
    run(opts.action,opts.source,opts.baseline,opts.previous,opts.folder,opts.archive)
