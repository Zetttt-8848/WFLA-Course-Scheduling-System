"""Lower bounds for the seat profile of a common set of reserve rooms using Hall subsets."""
from __future__ import annotations

from collections import Counter
from time import monotonic
from pathlib import Path
import argparse

from ..campus.runner import read,save,environment,peak_mib
from ..campus.protocol import digest
from .observation import BASE
from .reserve_cuts import candidates,weights
from .reserve_refine import compress,bound
from .reserve_check import replay,independent
from .band_trial import check_parent,context
from .color_trial import ARCHIVE as FLEET,PRIOR
from .color_ledger import rows as base_rows

DESIGN=read(BASE/"fleet.json")
ARCHIVE=BASE/"fleet_bounds.json"


def prepare():
    solved=read(FLEET)
    if solved["hash"]!=DESIGN["v7"]:
        raise ValueError("Unexpected v7 source")
    base={}
    for r in base_rows(solved):
        base.setdefault(r["scenario_id"],{})[str(r["target"])]=r
    if len(base)!=180:
        raise ValueError("Original closures missing")
    return base


def identity():
    files=("fleet_bounds.py","reserve_cuts.py","reserve_refine.py","reserve_check.py","verify_restore.py")
    return dict(design=digest(DESIGN),code=digest({k:(BASE/k).read_text("utf8") for k in files}))


def certify(actual,options,threshold,proof,allow):
    subset={k:v for k,v in options.items() if actual[k]["amount"]>=threshold}
    raw=replay(actual,subset,proof,allow)
    # Keep zero-price low-seat periods in the original harmed group.
    hist=compress(proof,len(options),raw)
    sharp=bound(hist,len(options),raw)
    return dict(**sharp,prices=hist,summary=raw,eligible_periods=len(subset))


def profile(records,goal,count):
    result=[0]*count
    for row in records:
        value=row["bounds"][goal]["lower"]
        if not 0<=value<=count:
            raise ValueError("Seat count exceeds feasible inventory")
        for j in range(value):
            result[j]=max(result[j],row["q"])
    return result


def project(graph,groups,actual,options,records=None):
    allow=len(options)//20
    levels=sorted({actual[i]["amount"] for i in options},reverse=True)
    if not levels or records is not None and len(levels)!=len(records):
        raise ValueError("Capacity breakpoints changed")
    proofs=[]
    summary=[]
    for j,threshold in enumerate(levels):
        if records is None:
            choices={i:sorted(v) for i,v in sorted(options.items()) if actual[i]["amount"]>=threshold}
            cuts=candidates(graph,groups,choices)
            top=max(cuts,key=lambda c:c["deficit"]) if cuts else None
            full=[dict(top,weight=1_000_000)] if top else []
            if not allow or not full:
                partial=full
                log=dict(status="SAME" if not allow else "NO_CUT")
            else:
                partial,log=weights(cuts,options,allow)
            proofs.append(dict(q=threshold,proofs={"95":partial,"100":full},log=log))
        else:
            if records[j]["q"]!=threshold or set(records[j]["proofs"])!={"95","100"}:
                raise ValueError("Wrong threshold or test")
            proofs.append(records[j])
        bounds={k:certify(actual,options,threshold,proof,allow if k=="95" else 0)
                for k,proof in proofs[-1]["proofs"].items()}
        summary.append(dict(q=threshold,bounds=bounds))
    return summary,proofs


def validate(archive):
    payload=archive["payload"]
    if archive["hash"]!=digest(payload) or payload["identity"]!=identity():
        raise ValueError("Changed capacity trial")
    base=prepare()
    for row in payload["rows"]:
        old=base.pop(row["scenario_id"])
        for goal,count in DESIGN["target"].items():
            source=old[goal]
            given=[int(v) for v in source["capacities"].split(" / ")]
            numbers=row["profile"][goal]
            if (len(numbers)!=count or numbers!=sorted(numbers,reverse=True)
                or sum(t>0 for t in numbers)>source["upper"] or
                not all(0<=a<=b for a,b in zip(numbers,given+[0]*(count-len(given)),strict=True))
                or source["affected"]!=row["affected"]):
                raise ValueError("Threshold bound contradicts a placement")
    if base:
        raise ValueError("Omitted closures")
    result={}
    for goal,count in DESIGN["target"].items():
        common=[max(x["profile"][goal][k] for x in payload["rows"]) for k in range(count)]
        if common[-1]<=0:
            raise ValueError("Missing required rooms")
        result[goal]=common
    return result


def process(action,source,baseline,folder,dst):
    base=prepare()
    table={r["arm"]["scenario_id"]:r for r in read(PRIOR)["payload"]["rows"]}
    code=identity()
    if action=="run" and not (folder/"registration.json").exists():
        save(folder/"registration.json",code)
    if read(folder/"registration.json")!=code:
        raise ValueError("Cannot mix trials")
    normal={}
    rows=[]
    for graph,groups,actual,arm,rooms in context(source,table):
        tag=arm["scenario_id"]
        key=arm["demand"],arm["capacity"],arm["identity"]
        if not arm["closed"]:
            normal[key]=check_parent(baseline,table[tag])["plans"]["global"]
            continue
        start=monotonic()
        _,options=independent(actual,rooms,normal[key])
        if len(options)!=base[tag]["95"]["affected"]:
            raise ValueError("Changed original exposure")
        seal=digest([code,tag,normal[key],{i:sorted(o) for i,o in options.items()}])
        path=folder/(tag+".json")
        new=action=="run" and not path.exists()
        old=None if new else read(path)
        tests,proofs=project(graph,groups,actual,options,None if new else old["proofs"])
        lower={k:profile(tests,k,v) for k,v in DESIGN["target"].items()}
        record=dict(scenario_id=tag,seal=seal,profile=lower,affected=len(options),levels=len(tests),
                    proof=digest(tests),certificate_hash=digest(proofs),
                    status=dict(Counter(p["log"]["status"] for p in proofs)))
        if new:
            row=dict(**record,runtime_s=monotonic()-start,peak_mib=peak_mib(),environment=environment())
            save(path,dict(record=row,proofs=proofs,hash=digest(row)))
        else:
            row=old["record"]
            if digest(row)!=old["hash"] or any(row[k]!=v for k,v in record.items()):
                raise ValueError("Altered projected proof")
        rows.append(row)
        if len(rows)%10==0 or len(rows)==1:
            print(len(rows),tag,len(tests),sum(lower["95"]),sum(lower["100"]),round(monotonic()-start,2),flush=True)
    data=dict(identity=code,rows=rows)
    report=dict(payload=data,hash=digest(data))
    result=validate(report)
    if action=="collect":
        save(dst,report)
    elif action=="verify" and report!=read(dst):
        raise ValueError("Different archive")
    print(action,report["hash"],{k:(sum(v),v) for k,v in result.items()},flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("run","collect","verify"))
    for arg in ("source","baseline","folder"):
        parser.add_argument("--"+arg,required=True,type=Path)
    parser.add_argument("--archive",default=ARCHIVE,type=Path)
    args=parser.parse_args()
    process(args.action,args.source,args.baseline,args.folder,args.archive)
