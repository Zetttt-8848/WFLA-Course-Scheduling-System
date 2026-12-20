"""Project a fall timetable to its remaining term while retaining an immutable teaching history.

This is deliberately conservative. No late enrollment or section transfer into an
already started class is inferred from a student's program. An alternative time,
teacher or room may be used to finish that physical class.
"""
from __future__ import annotations
from collections import Counter,defaultdict
from copy import deepcopy
from datetime import date
from .protocol import digest
from .audit import audit,_calendar,_expand
from .schema import Invalid


def remaining_term(doc,plan,cutoff,original=None):
    if doc.get("history"):
        raise Invalid("Rebuild the incident on the original time horizon")
    if not doc["calendar"]["first"]<cutoff<=doc["calendar"]["last"]:
        raise Invalid("Invalid continuation date")
    if original is None:
        original=audit(doc,plan)
    if not original["valid"]:
        raise Invalid("Cannot fix an invalid teaching history")
    table=deepcopy(doc)
    cal=_calendar(doc["calendar"])
    expired=[]
    for key,rows in doc["patterns"].items():
        # Materialize authorized future dates so elapsed recurrences cannot be moved.
        future=[dict(date=d,start=r["start"],end=r["end"]) for r in rows
                for d,_,_ in _expand([r],cal) if d>=cutoff]
        if future:
            table["patterns"][key]=future
        else:
            expired.append(key)
    usage=defaultdict(lambda:{"minutes":0,"sections":[],"weeks":Counter()})
    journal={}
    courses={c["id"]:c for c in doc["courses"]}
    for s in table["sections"]:
        sid=s["id"]
        if sid not in plan["open"]:
            continue
        if s.get("status")=="async":
            raise Invalid("Need dated asynchronous workload before splitting this horizon")
        opt=next(x for x in s["options"] if x["id"]==plan["open"][sid])
        past=[e for e in original["events"][sid] if e[0]<cutoff]
        if not past:
            continue
        future=[e for e in original["events"][sid] if e[0]>=cutoff]
        nominal=courses[s["course"]].get("contact_minutes",{}).get(s["component"],0)
        taught=sum(e[2]-e[1] for e in past)
        left=max(nominal-taught,sum(e[2]-e[1] for e in future))
        if not future:
            s.update(history_finished=True,locked=opt["id"])
        journal[sid]=dict(option=opt["id"],teachers=opt["teachers"],room=opt["room"],
                          meetings=past,delivered=taught,outstanding=left)
        for tid in opt["teachers"]:
            staff=usage[tid]
            staff["sections"].append(sid)
            staff["minutes"]+=taught
            for d,a,b,*_ in past:
                mon=date.fromisoformat(d).isocalendar()[:2]
                staff["weeks"]["%d-W%02d"%mon]+=b-a
    attended={}
    for person in table["students"]:
        uid=person["id"]
        before=original["outcomes"].get(uid,{}).get("sections",[])
        actual=sorted(set(before) & journal.keys())
        if actual:
            person["continued_sections"]=actual
            attended[uid]=actual
    table["history"]=dict(cutoff=cutoff,original=digest(doc),timetable=digest(plan),
                          delivered=journal,teacher_usage=dict(usage),expired=expired,
                          roster_hash=digest(attended),rule="no-inferred-late-entry")
    prior={**plan,"input_hash":digest(table)}
    ref=audit(table,prior)
    if not ref["valid"] or ref["K"]!=original["K"]:
        raise Invalid(f"Time projection changed the unshocked incumbent: {ref['errors'][:1]}")
    return table


def verify_history(doc,plan,event,projected):
    """Require the original inputs and old timetable, including each frozen person's membership."""
    from .disrupt import apply
    expected=apply(doc,plan,event)
    if digest(projected)!=digest(expected):
        raise Invalid("History or resource mutation is inconsistent with the incident")
    return True
