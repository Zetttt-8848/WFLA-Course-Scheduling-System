"""Verify every concrete room used by the block search against the original calendar."""
from ..campus.protocol import digest
from .verify_restore import occupancy
from .loss_bounds import replay
from .safe_bounds import replay as protected
from .band_grid import DESIGN


def verify(actual,rooms,start,prior,result,log):
    closed=start is not None
    initial=start if closed else [None]*len(actual)
    plans=result["plans"]
    source=prior["plans"]
    rules={"global","protected","recovery"} if closed else {"global"}
    if (set(log["selection"])!=rules or set(log["rank"])!=set(plans)
        or log["hashes"]!={k:digest(v) for k,v in plans.items()}
        or not set(plans).issuperset(source) or any(plans[k]!=v for k,v in source.items())):
        raise ValueError("Missing comparator or changed proposal")
    original=replay(actual,rooms,prior["dual"])
    limits=protected(actual,rooms,initial,result["proof"]) if closed else None
    legal={r["room_id"] for r in rooms}
    unaffected={i for i,r in enumerate(initial) if r in legal}
    lost={i for i,r in enumerate(initial) if r is not None and r not in legal}
    missing={i for i,r in enumerate(initial) if r is None}
    n=len(actual)
    checked={}
    order={}
    target=DESIGN["thresholds"]
    for label,p in plans.items():
        stats=occupancy(actual,rooms,p)
        displaced=sum(p[i] is None for i in unaffected)
        remaining=sum(p[i] is None for i in lost)
        moves=sum(p[i] not in (None,initial[i]) for i in unaffected)
        additions=sum(p[i] is not None for i in missing)
        actual_loss=stats["missing"]
        if (stats["requested"]!=n or actual_loss<original["lower"] or
                actual_loss!=displaced+remaining+len(missing)-additions):
            raise ValueError("Missing periods or impossible improvement")
        lower=original["lower"]
        if closed:
            if not displaced:
                lower=max(lower,limits["minimum_total"])
                if actual_loss<lower or len(lost)-remaining>limits["recovery_ceiling"]:
                    raise ValueError("Protected ceiling contradicted")
            stats.update(affected=len(lost),recovered=len(lost)-remaining,
                         unrelated_lost=displaced,unrelated_moved=moves,newly_placed=additions,
                         edits=sum(r!=s for r,s in zip(p,initial,strict=True)),
                         target_met=(100*(len(lost)-remaining)>=target["affected_pct"]*len(lost)
                            and moves<=target["unaffected_moved"]
                            and displaced<=target["unaffected_lost"]) if lost else None)
        stats.update(lower=lower,gap=actual_loss-lower,exact_global=actual_loss==original["lower"],
                     exact_protected=closed and not displaced and actual_loss==lower)
        checked[label]=stats
        order[label]=[actual_loss,displaced,remaining,moves,stats["missing_minutes"]]
        if order[label]!=log["rank"][label]:
            raise ValueError("Score differs from plan")
        if label.endswith("_back"):
            before=plans[label[:-5]]
            if any((i not in unaffected or before[i] is None or current!=initial[i])
                   for i,current in enumerate(p) if current!=before[i]):
                raise ValueError("Invalid original-room rollback")
    for label,record in log["rollbacks"].items():
        if record["changed"]!=order[label][3]:
            raise ValueError("Different move count")
        if record["returned"] and order[label][3]-order[label+"_back"][3]!=record["returned"]:
            raise ValueError("Recovery moves differ")
    for kind,values in log["solves"].items():
        anchor=values["anchor"]
        if values["lower"]>order[anchor][0] or (kind=="protected" and order[anchor][1]):
            raise ValueError("Invalid search comparison")
        for stage in values["repairs"]:
            if stage["status"] in ("FEASIBLE","OPTIMAL"):
                key=kind+"_"+stage["variant"]
                if order[key][0]!=stage["missing"] or (kind=="protected" and order[key][1]):
                    raise ValueError("Different decoded candidate")
    output={}
    for kind in sorted(rules):
        options=[k for k,r in order.items() if kind=="global" or not r[1]]
        def rank(k):
            v=order[k]
            return (v[2],v[0],v[3],v[4]) if kind=="recovery" else tuple(v)
        key=log["selection"][kind]
        if key!=min(options,key=rank):
            raise ValueError("Wrong order or an omitted comparator")
        output[kind]=checked[key]
    return dict(unrestricted=original,protected=limits,policies=output)
