"""Tighten the room lower bound using only integral omission weights from the v5 certificates."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from time import monotonic

from ..campus.protocol import digest
from ..campus.runner import read,save
from .observation import BASE
from .reserve_trial import ARCHIVE as PREVIOUS,PRIOR,validate as v5

ARCHIVE=BASE/"reserve_rank.json"
VERSION="homewood-reserve-rank-v6"


def upper_charge(prices,allow):
    """One missed period has at most one charge per set, no matter how many alternatives it has."""
    if type(allow) is not int or not 0<=allow<=len(prices) or any(type(q) is not int or q<0 for q in prices):
        raise ValueError("Bad price or allowed omissions")
    return sum(sorted(prices,reverse=True)[:allow])


def compress(proof,n,signature):
    if digest(proof)!=signature["hash"]:
        raise ValueError("Changed v5 cut witness")
    loads=Counter()
    for term in proof:
        if term["ids"]!=sorted(set(term["ids"])) or not term["ids"]:
            raise ValueError("Repeated or missing period")
        for i in term["ids"]:
            loads[i]+=term["weight"]
    if (signature["weighted_deficit"]!=sum(t["weight"]*t["deficit"] for t in proof)
        or signature["total_weights"]!=sum(t["weight"] for t in proof)
        or len(proof)!=signature["cuts"] or len(loads)>n):
        raise ValueError("Cut inputs differ")
    hist=Counter(loads.values())
    if len(loads)<n:
        hist[0]+=n-len(loads)
    return [[k,v] for k,v in sorted(hist.items(),reverse=True)]


def bound(hist,n,signature):
    if (not hist or len(hist)>n or any(type(k) is not int or type(v) is not int or v<=0 or
         not 0<=k<=signature["total_weights"] for k,v in hist)
         or [t[0] for t in hist]!=sorted({t[0] for t in hist},reverse=True)
         or sum(q for _,q in hist)!=n):
        raise ValueError("Incorrect count histogram")
    amounts=[k for k,v in hist for _ in range(v)]
    allowed=signature["allowance"]
    deduct=upper_charge(amounts,allowed)
    # A second check uses the Lagrange threshold at the last price that fits.
    pivot=amounts[allowed-1] if allowed else amounts[0]
    prior=signature["overcount"]+allowed*signature["unit"]
    if (sum(max(0,k-pivot) for k in amounts)+allowed*pivot!=deduct or
        sum(max(0,k-signature["unit"]) for k in amounts)!=signature["overcount"] or prior<deduct):
        raise ValueError("Invalid omission penalty")
    weight=signature["total_weights"]
    lower=max(0,-((deduct-signature["weighted_deficit"])//weight)) if weight else 0
    if lower<signature["lower"]:
        raise ValueError("New pricing should dominate v5")
    return dict(lower=lower,penalty=deduct,previous_penalty=prior,threshold=pivot)


def run(archive,reference,folder):
    data=v5(archive,reference)
    rows=[]
    for record in data["rows"]:
        start=monotonic()
        tag=record["arm"]["scenario_id"]
        source=read(folder/(tag+".json"))
        if source["record"]!=record or source["hash"]!=digest(record) or source["ticket"]!=record["ticket"]:
            raise ValueError("Not the v5 witness")
        s=record["score"]
        targets={}
        for label,z in s["targets"].items():
            plan=source["plans"][label]
            if plan["required"]!=z["attained_capacities"] or digest(plan["plan"])!=z["assigned"]["assignment_hash"]:
                raise ValueError("Different room plan")
            hist=compress(plan["proof"],s["affected"],z["proof"])
            q=bound(hist,s["affected"],z["proof"])
            targets[label]=dict(**q,frequencies=hist,proof=z["proof"]["hash"])
        rows.append(dict(scenario_id=tag,targets=targets,runtime_s=monotonic()-start))
    payload=dict(version=VERSION,v5=archive["hash"],rows=rows)
    report=dict(payload=payload,hash=digest(payload))
    validate(report,archive,reference)
    return report


def validate(report,archive,reference):
    data=report["payload"]
    v=v5(archive,reference)
    if (digest(data)!=report["hash"] or data["version"]!=VERSION or data["v5"]!=archive["hash"]):
        raise ValueError("Altered release")
    for row,prior in zip(data["rows"],v["rows"],strict=True):
        s=prior["score"]
        if (row["scenario_id"]!=prior["arm"]["scenario_id"] or
                set(row["targets"])!=set(s["targets"]) or row["runtime_s"]<0):
            raise ValueError("Missing or invalid condition")
        for label,x in row["targets"].items():
            z=s["targets"][label]
            q=bound(x["frequencies"],s["affected"],z["proof"])
            if (not q.items()<=x.items() or q["lower"]>z["additional_rooms"] or x["proof"]!=z["proof"]["hash"]):
                raise ValueError("Bad lower bound")
        if row["targets"]["95"]["lower"]>row["targets"]["100"]["lower"]:
            raise ValueError("Check nested targets")
    return data


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("build","check","replay"))
    cli.add_argument("--folder",type=Path)
    cli.add_argument("--archive",type=Path,default=ARCHIVE)
    args=cli.parse_args()
    source,reference=read(PREVIOUS),read(PRIOR)
    if args.action in ("build","replay"):
        if not args.folder:
            cli.error("Local v5 records required to recheck cut membership and projection")
        new=run(source,reference,args.folder)
        if args.action=="build":
            save(args.archive,new)
        elif any(r["targets"]!=b["targets"] for r,b in zip(new["payload"]["rows"],
                    read(args.archive)["payload"]["rows"],strict=True)):
            raise ValueError("Changed projection")
    checked=validate(read(args.archive),source,reference)
    for t in ("95","100"):
        pairs=[(a["targets"][t]["lower"],b["score"]["targets"][t])
             for a,b in zip(checked["rows"],source["payload"]["rows"],strict=True)]
        print(t,len(pairs),"exact before",sum(z["exact"] for q,z in pairs),
              "exact after",sum(q==z["additional_rooms"] for q,z in pairs),
              "improved",sum(q>z["proof"]["lower"] for q,z in pairs))
