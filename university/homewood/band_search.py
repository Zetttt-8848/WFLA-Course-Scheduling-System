"""Develop on the v3 baselines, never alter which classes were exposed to an incident."""
from time import monotonic

from ..campus.protocol import digest
from .blocks import compress,guide_lp,integer_plan
from .band_grid import DESIGN
from .loss_bounds import replay
from .safe_bounds import witness,replay as bounds,restore_original


def protected_proof(graph,groups,actual,rooms,prior,safe,unsupported):
    proof,runs=witness(graph,groups,rooms,safe,unsupported)
    return proof,runs,bounds(actual,rooms,prior,proof)


def optimize(graph,groups,actual,rooms,start,old):
    closed=start is not None
    prior=start if closed else [None]*len(actual)
    legal={x["room_id"] for x in rooms}
    safe={i for i,r in enumerate(prior) if r in legal}
    affected={i for i,r in enumerate(prior) if r is not None and r not in legal}
    unsupported=set(range(len(actual)))-safe-affected
    source=old["plans"]
    data=compress(graph,rooms)
    log=dict(blocks=len(data.members),bands=len(data.bands),solves={},selection={},rollbacks={},rank={})
    evidence=replay(actual,rooms,old["dual"])
    base=evidence["lower"]
    if closed:
        proof,log["bounds"],limits=protected_proof(graph,groups,actual,rooms,prior,safe,unsupported)
        protected_lower=max(limits["minimum_total"],base)
    else:
        proof=None
        protected_lower=base
    incumbent={}

    def place(name,plan):
        if name in incumbent:
            raise ValueError("Duplicate alternative")
        incumbent[name]=plan
        restored,record=restore_original(graph,plan,prior,safe)
        log["rollbacks"][name]=record
        if record["returned"]:
            incumbent[name+"_back"]=restored

    def rank(p):
        return [p.count(None),sum(p[i] is None for i in safe),
                sum(p[i] is None for i in affected),sum(p[i] not in (None,prior[i]) for i in safe),
                sum(graph.weight[i] for i,v in enumerate(p) if v is None)]

    def best(policy):
        scores={k:rank(p) for k,p in incumbent.items()}
        candidates=[name for name,r in scores.items() if policy=="global" or not r[1]]
        def order(name):
            key=scores[name]
            return (key[2],key[0],*key[3:]) if policy=="recovery" else tuple(key)
        return min(candidates,key=order)

    if closed:
        for key in ("local","withdrawn","protected"):
            place(key,source[key])
    place("global",source["global"])

    def search(kind,lower):
        began=monotonic()
        anchor=best(kind)
        hint=incumbent[anchor]
        protect=safe if kind=="protected" else set()
        run=log["solves"][kind]=dict(anchor=anchor,lower=lower,repairs=[])
        if hint.count(None)==lower:
            run.update(status="CERTIFIED_INPUT",elapsed_s=monotonic()-began)
            return
        if hint.count(None)<lower:
            raise ValueError("An incumbent contradicts its lower bound")
        values,run["guide"]=guide_lp(data,hint,protect,DESIGN["guide_seconds"])
        if not values:
            run.update(status="NO_GUIDE",elapsed_s=monotonic()-began)
            return
        target=max(len(actual)-hint.count(None),min(len(actual)-lower,int(sum(values.values())+1e-5)))
        # Only exact unrounded equality in the original integral dual permits
        # a saturation constraint. A relaxed guide can never introduce one.
        cuts=old["dual"] if (len(actual)-target==base and
                base*evidence["unit"]==evidence["weighted_sum"]-evidence["overcount"]) else ()
        run["target"]=target
        for stage in ("tight","union"):
            p,info=integer_plan(data,hint,values,variant=stage,minimum=target,original=prior,
                affected=affected,safe=safe,protected=protect,seconds=DESIGN["color_seconds"],
                memory=DESIGN["memory_mib"],seed=DESIGN["seed"],saturate=cuts)
            run["repairs"].append(info)
            if p is not None:
                place(kind+"_"+stage,p)
                run.update(status="WITNESS",elapsed_s=monotonic()-began)
                return
        run.update(status="RESTRICTED_NO_WITNESS",elapsed_s=monotonic()-began)

    if closed:
        search("protected",protected_lower)
    search("global",base)
    strategies=("protected","recovery","global") if closed else ("global",)
    for key in strategies:
        log["selection"][key]=best(key)
    for key,p in incumbent.items():
        log["rank"][key]=rank(p)
    log["hashes"]={k:digest(v) for k,v in incumbent.items()}
    return dict(proof=proof,plans=incumbent),log
