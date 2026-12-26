"""Independent integer arithmetic for total protected losses and affected-period limits."""
from dataclasses import replace
from collections import defaultdict

from .loss_bounds import constraints,certificate,PRECISION


def apply(cuts,safe,omit):
    """Eliminate forced zero losses. For affected-only bounds omit old deficits entirely."""
    best={}
    for cut in cuts:
        amount=cut.missing-sum(i in omit for i in cut.ids)
        if amount<=0:
            continue
        left=tuple(i for i in cut.ids if i not in safe and i not in omit)
        if amount>len(left):
            raise ValueError("Even the protected comparator was infeasible")
        if left not in best or amount>best[left].missing:
            best[left]=replace(cut,ids=left,missing=amount)
    return list(best.values())


def witness(graph,groups,rooms,safe,unsupported):
    shared=constraints(graph,groups,rooms)
    outputs={}
    log={}
    for key,omit in (("safe",set()),("affected",unsupported)):
        active=apply(shared,safe,omit)
        outputs[key],log[key]=certificate(active,len(graph.items))
    return outputs,log


def replay(actual,rooms,prior,proofs):
    """Rebuild all requested capacities at each cut from original clocks and room IDs."""
    legal={r["room_id"] for r in rooms}
    safe={i for i,v in enumerate(prior) if v in legal}
    affected={i for i,v in enumerate(prior) if v is not None and v not in legal}
    unsupported=set(range(len(actual)))-safe-affected
    if len(actual)!=len(prior) or set(proofs)!={"safe","affected"}:
        raise ValueError("Invalid prior ledger or proof scope")
    out={}
    for label,omit in (("safe",set()),("affected",unsupported)):
        load=defaultdict(int)
        rhs=0
        for p in proofs[label]:
            date,t,c,w=(p[k] for k in ("date","minute","threshold","weight"))
            if any(type(k) is not int for k in (t,c,w)) or c<1 or w<=0:
                raise ValueError("Invalid multiplier")
            present={i for i,x in enumerate(actual) if i not in omit and x["amount"]>=c
                     and date in x["dates"] and x["begin"]<=t<x["end"]}
            missing=len(present)-sum(r["capacity"]>=c for r in rooms)
            if missing<=0 or missing>len(present-safe):
                raise ValueError("Not a protected demand cut")
            rhs+=w*missing
            for i in present-safe:
                load[i]+=w
        excess=sum(max(0,v-PRECISION) for v in load.values())
        lower=max(0,(rhs-excess+PRECISION-1)//PRECISION)
        out[label]=dict(terms=len(proofs[label]),weighted_sum=rhs,overcount=excess,unit=PRECISION,lower=lower)
    # If the two objectives count different losses, neither sum is admissible.
    out["minimum_total"]=max(out["safe"]["lower"],out["affected"]["lower"])
    out["lost_affected"]=max(out["affected"]["lower"],out["safe"]["lower"]-len(unsupported))
    out["recovery_ceiling"]=len(affected)-out["lost_affected"]
    if out["recovery_ceiling"]<0:
        raise ValueError("Invalid subset proof")
    return out


def restore_original(graph,plan,original,safe):
    """Maximum simultaneous reversions with two allowed choices, selected room or original.

    A move back requires each present conflicting user of the old room to move
    back too. All other conflicts between restored entries are impossible by
    validity of the original assignment. Removing blocked returns to a fixed
    point therefore leaves the greatest feasible subset of simultaneous returns.
    """
    current=list(plan)
    candidates={i for i in safe if plan[i] is not None and plan[i]!=original[i]}
    occupancy=defaultdict(int)
    for i,r in enumerate(plan):
        if r is not None:
            occupancy[r]|=1<<i
    active=sum(1<<i for i in candidates)
    dependencies={i:occupancy[original[i]]&graph.adjacent[i] for i in candidates}
    while True:
        removed=sum(1<<i for i,w in dependencies.items() if (1<<i)&active and w&~active)
        if not removed:
            break
        active^=removed
    for i in candidates:
        if active&(1<<i):
            current[i]=original[i]
    return current,dict(changed=len(candidates),returned=active.bit_count())
