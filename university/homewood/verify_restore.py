"""Replay closure assignments from calendar dates, without using solver conflict masks."""
from __future__ import annotations

from collections import defaultdict

from ..campus.protocol import digest
from .loss_bounds import replay,DESIGN


def occupancy(actual,rooms,plan,*,details=False):
    limits={r["room_id"]:r["capacity"] for r in rooms}
    if len(limits)!=len(rooms) or len(actual)!=len(plan) or None in limits:
        raise ValueError("Invalid roster or inventory")
    daily=defaultdict(list)
    missing=set()
    unserved_keys=set()
    minutes=0
    seat_minutes=0
    for i,(data,loc) in enumerate(zip(actual,plan,strict=True)):
        if loc is None:
            missing.add(i)
            unserved_keys.update(data["source"])
            duration=(data["end"]-data["begin"])*len(data["dates"])
            minutes+=duration
            seat_minutes+=duration*data["amount"]
            continue
        if loc not in limits or limits[loc]<data["amount"]:
            raise ValueError("Invalid, closed or insufficient room")
        for d in data["dates"]:
            daily[loc,d].append((data["begin"],data["end"],i))
    for entries in daily.values():
        entries.sort()
        if any(x[1]>y[0] for x,y in zip(entries,entries[1:])):
            raise ValueError("Two periods use one room at the same time")
    summary=dict(requested=len(actual),missing=len(missing),missing_keys=len(unserved_keys),
                 missing_minutes=minutes,missing_seat_minutes=seat_minutes,assignment_hash=digest(plan))
    return (summary,daily) if details else summary


def eligibility_report(actual,rooms,affected,busy):
    options=[]
    for i in sorted(affected):
        item=actual[i]
        places=[]
        for r in rooms:
            loc=r["room_id"]
            if r["capacity"]<item["amount"]:
                continue
            if not any(item["begin"]<b and a<item["end"] for day in item["dates"]
                       for a,b,_ in busy.get((loc,day),())):
                places.append(loc)
        options.append(len(places))
    return dict(no_option=options.count(0),options=sum(options))


def verify(actual,rooms,old,initial,output,log):
    """No-repair is derived directly from the normal plan and actual open room IDs."""
    base=occupancy(actual,rooms,old)
    proof=replay(actual,rooms,output["dual"])
    candidates=output["plans"]
    closed=initial is not None
    if set(candidates)!=({"withdrawn","local","protected","global"} if closed else {"global"}):
        raise ValueError("Missing policy")
    if not closed:
        initial=[None]*len(actual)
    available={r["room_id"] for r in rooms}
    frozen={i for i,v in enumerate(initial) if v in available}
    harmed={i for i,v in enumerate(initial) if v is not None and v not in available}
    unsupported={i for i,v in enumerate(initial) if v is None}
    if len(initial)!=len(actual):
        raise ValueError("Incident roster differs from normal")
    certificate=None
    if closed:
        correct=[v if i in frozen else None for i,v in enumerate(initial)]
        if candidates["withdrawn"]!=correct:
            raise ValueError("Changed a surviving class before the incident")
        _,busy=occupancy(actual,rooms,correct,details=True)
        certificate=eligibility_report(actual,rooms,harmed,busy)
        if any(v!=log["local"][k] for k,v in certificate.items()):
            raise ValueError("Different count of local repair options")
    checked={}
    for key,plan in candidates.items():
        row=occupancy(actual,rooms,plan)
        if row["missing"]<proof["lower"]:
            raise ValueError("Room assignments contradict a certified lower bound")
        row["exact_count"]=row["missing"]==proof["lower"]
        if closed:
            restored=sum(plan[i] is not None for i in harmed)
            lost=sum(plan[i] is None for i in frozen)
            moved=sum(plan[i] not in (None,initial[i]) for i in frozen)
            improved=sum(plan[i] is not None for i in unsupported)
            if row["missing"]!=len(unsupported)+len(harmed)-restored-improved+lost:
                raise ValueError("Inconsistent counts after repair")
            if key in ("withdrawn","local") and (lost or moved or improved):
                raise ValueError("Changed an unaffected class under a local-only policy")
            if key=="protected" and lost:
                raise ValueError("Unrelated service was lost")
            if key=="local" and restored>len(harmed)-certificate["no_option"]:
                raise ValueError("More recoveries than the local eligibility bound")
            target=DESIGN["targets"]
            row.update(affected=len(harmed),recovered=restored,unrelated_lost=lost,
                       unrelated_moved=moved,newly_placed=improved,
                       edits=sum(plan[i]!=initial[i] for i in range(len(actual))),
                       target_met=(100*restored>=target["affected_pct"]*len(harmed)
                           and lost<=target["new_losses"] and moved<=target["unaffected_moves"]) if harmed else None)
        checked[key]=row
    if checked["global"]["missing"]>base["missing"] or (closed and
            not checked["global"]["missing"]<=checked["protected"]["missing"]<=checked["local"]["missing"]
            <=checked["withdrawn"]["missing"]):
        raise ValueError("The registered policy family lost its comparator")
    for label,source in log["selection"].items():
        row=checked[label]
        expected=[row["missing"],len(harmed)-row.get("recovered",0),
                  row.get("unrelated_moved",0),row["missing_minutes"]]
        if expected!=log["costs"][source]:
            raise ValueError("Scoring differs from checked assignment")
    return dict(old=base,proof=proof,local_cut=certificate,policies=checked)
