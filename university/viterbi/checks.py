"""Independently recheck the source snapshot, appointment budget and individual accounting."""
from collections import Counter

from ..campus.metrics import comparison,measure
from ..campus.protocol import digest
from ..campus.rest import losses
from .clocks import as_minutes,durations,proof,standard
from .data import evidence
from .grid import DESIGN


def bound(case,method):
    report=next(r for r in proof() if r["gap"]==case["gap"])
    fixed=method=="published"
    impossible=not (report["feasible"][0] if fixed else sum(report["feasible"]))
    background=DESIGN["background"][case["background"]]
    _,rows,_,_=evidence()
    seats=min(rows[k]["section_max"] for k in ("31628","31629"))-background["ise382"]
    if min(seats,case["cohort"])<0:
        raise ValueError("Cannot reserve negative seats")
    upper=0 if impossible else min(seats,case["cohort"])
    n=case["N"]
    bg=n-case["cohort"]
    return dict(ise_upper=upper,all_upper=bg+upper,ise_seats=seats,other=bg,
                min_time_edits=report["minimum"],obstruction="clock" if impossible else
                ("382" if seats<case["cohort"] else "none"),
                need_ise=(95*case["cohort"]+99)//100,need_all=(95*n+99)//100)


def resources(doc,plan,review):
    _,rows,_,_=evidence()
    if set(review["events"])!=set(rows) or set(plan["open"])!=set(rows):
        raise ValueError("Missing opening")
    length=durations(rows)
    teachers=Counter()
    room_minutes=Counter()
    for x in doc["sections"]:
        k=x["id"]
        r=rows[k]
        original=x["options"][0]
        o,=[v for v in x["options"] if v["id"]==plan["open"][k]]
        cal=review["events"][k]
        if (not cal or len(cal)!=len(r["calendar_dates"]) or sorted(d[0] for d in cal)!=sorted(r["calendar_dates"])
            or o["room"]!=original["room"] or o["teachers"]!=original["teachers"]
            or o["capacity"]!=r["section_max"] or not x["required"]
            or any(b-a!=length[k] or a not in standard(r) or room!=o["room"] or a!=cal[0][1]
                   for _,a,b,room,_,_ in cal)
            or (plan["open"][k]=="listed")!=(cal[0][1]==as_minutes(r["start"]))):
            raise ValueError("Source date, duration, capacity, template or staffing changed: "+k)
        tid,=o["teachers"]
        teachers[tid]+=len(cal)*length[k]
        room_minutes[o["room"]]+=len(cal)*length[k]
    if teachers!={t["id"]:t["max_minutes"] for t in doc["teachers"]}:
        raise ValueError("Different instructional budget")
    return dict(teachers=dict(teachers),rooms=dict(room_minutes),minutes=sum(teachers.values()))


def paired(previous,review,values,method,plan):
    old,old_values,prior=previous
    if method=="rest" and (plan["assignments"]!=prior["assignments"] or
                          next(losses(old_values,values),None) is not None):
        raise ValueError("A fixed roster or an individual guard was violated")
    changed=sorted(k for k,v in plan["open"].items() if prior["open"][k]!=v)
    delta=comparison(old,review,old_values,values)
    out=dict(edits=changed,lost=delta["lost"],lost_mandatory=delta["mandatory_losses"],
             strict=delta["both_primary_improved"],guard=delta["no_loss_guard"])
    if out["lost"] or out["lost_mandatory"]:
        raise ValueError("An earlier complete request was lost")
    for role in ("student","instructor"):
        p=delta[role]
        out[role]=dict(common=p["common"],differences=digest(p["deltas"]),paired=p["paired"])
    return out


def evaluate(case,doc,method,plan,review,previous):
    """Only a raw independently verified candidate contributes a score."""
    if not review or not review["valid"]:
        return None,None
    if method=="published" and plan["open"]!=doc["published"]:
        raise ValueError("Changed the published baseline")
    limits=bound(case,method)
    budget=resources(doc,plan,review)
    totals=Counter()
    roster={p["id"]:p for p in doc["students"]}
    for k,item in review["outcomes"].items():
        primary=k.startswith("ISE-")
        enrolled=item["sections"]
        if primary:
            if item["complete"]:
                if len(enrolled)!=7 or item["credits"]!=16 or item["required_met"]!=4:
                    raise ValueError("Incomplete named components")
                totals["ise"]+=1
            elif enrolled:
                raise ValueError("Partial package")
        else:
            if not item["complete"] or sorted(enrolled)!=sorted(roster[k]["locked_sections"]):
                raise ValueError("External request changed")
            totals["other"]+=1
    ise,other=totals["ise"],totals["other"]
    edits=sorted(k for k,v in plan["open"].items() if v!="listed")
    if (other!=limits["other"] or ise>limits["ise_upper"] or ise+other!=review["K"]
        or review["required_met"]!=ise*4+other
        or (ise and len(edits)<limits["min_time_edits"])):
        raise ValueError("An individual disagrees with the capacity or time certificate")
    values=measure(doc,review)
    record=dict(ise=ise,other=other,limits=limits,edits=edits,budget=budget,
                outcomes=digest(review["outcomes"]),occupancy=review["occupancy"],
                groups=review["groups"],student=values["student"]["all"],
                served=values["student"]["active"],instructor=values["instructor"]["all"],
                comparison=paired(previous,review,values,method,plan) if previous else None)
    return record,(review,values,plan)
