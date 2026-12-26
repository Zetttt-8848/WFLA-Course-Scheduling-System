"""Second-round permission sets, independent date checks and peak lower bounds."""
from collections import Counter
from copy import deepcopy
from datetime import date

from ..campus.audit import audit
from ..campus.choices import minute,occurrence
from ..campus.fixtures import slot
from ..campus.protocol import digest
from ..campus.runner import read
from ..campus.schema import validate
from .day_trials import DAYS,ROOT,ROLES
from .instance import time_string
from .neighbors import eligible_rooms,permits

CONFIG=read(ROOT/"recovery_windows.json")


def weeks(dates):
    return Counter(date.fromisoformat(d).isocalendar()[:2] for d in dates)


def expand(doc,baseline,check):
    """Start from the exact day-only comparison. Only unlock the experiment's own TR locks."""
    if baseline["input_hash"]!=digest(doc) or not check.get("valid"):
        raise ValueError("Day-only baseline differs")
    extended=deepcopy(doc)
    extended["scenario_id"]+="-wf"
    # The new published reference is the room solution. Hold it fixed when no alternate is chosen.
    extended["published"]=baseline["open"].copy()
    cal=doc["calendar"]
    rooms=eligible_rooms(doc)
    for section in extended["sections"]:
        sid=section["id"]
        pick=baseline["open"].get(sid)
        if (not pick or section["component"]!="LEC" or section.get("occupied")
                or section.get("locked")!=pick):
            continue
        current=next(o for o in section["options"] if o["id"]==pick)
        template,=doc["patterns"][current["pattern"]]
        length=minute(template["end"])-minute(template["start"])
        if template["days"]!="TR" or str(length) not in CONFIG["slots"]:
            continue
        before=weeks(x[0] for x in check["events"][sid])
        opts=[current]
        for st in CONFIG["slots"][str(length)]:
            pattern=slot("WF",st,time_string(minute(st)+length))
            dates=sorted(occurrence(pattern,cal))
            if not dates:
                continue
            if weeks(dates)!=before:
                if dates[0]!=cal["first"] or date.fromisoformat(dates[0]).weekday()!=2:
                    continue
                pattern["omit"]=[dates[0]]
            if weeks(occurrence(pattern,cal))!=before:
                continue
            name=f"WF-{length}-{st.replace(':','')}"
            if extended["patterns"].setdefault(name,[pattern])!=[pattern]:
                raise ValueError("Pattern identifier reused")
            new=dict(current,id=name,pattern=name)
            if permits(extended,new,rooms[new["room"]]):
                opts.append(new)
        if len(opts)>1:
            section["options"]=opts
            del section["locked"]
    validate(extended)
    before=dict(baseline,input_hash=digest(extended))
    verified=audit(extended,before)
    if not verified["valid"] or any(verified[k]!=check[k] for k in ("events","outcomes","occupancy","taught")):
        raise ValueError("The starting allocation has changed")
    return extended,before,verified


def inspect(doc,prior,after,a,b):
    """Check actual dated events, staff and sections, without using the time-menu generator."""
    if (prior["assignments"]!=after["assignments"] or prior["open"].keys()!=after["open"].keys()
            or any(a[k]!=b[k] for k in ("occupancy","outcomes","taught","K","N"))):
        raise ValueError("Roster or seat reallocation")
    moves=[]
    for s in doc["sections"]:
        k=s["id"]
        if prior["open"].get(k)==after["open"].get(k):
            continue
        left,right=a["events"][k],b["events"][k]
        x,y=(next(o for o in s["options"] if o["id"]==t["open"][k]) for t in (prior,after))
        src,=doc["patterns"][x["pattern"]]
        dst,=doc["patterns"][y["pattern"]]
        if s.get("occupied") or dict(y,id=x["id"],pattern=x["pattern"])!=x:
            raise ValueError("Resource replacement")
        lengths={r[2]-r[1] for r in [*left,*right]}
        if len(lengths)!=1 or len(right)!=len(left):
            raise ValueError("Different duration or total meetings")
        length,=lengths
        if s["component"]=="DIS":
            ok=(length==50 and len(src["days"])==len(dst["days"])==1
                and dst["start"] in DAYS["starts"] and dst["days"] in DAYS["days"])
        else:
            ok=(s["component"]=="LEC" and doc["scenario_id"].endswith("-wf")
                and src["days"]=="TR" and dst["days"]=="WF" and not s.get("locked")
                and dst["start"] in CONFIG["slots"].get(str(length),())
                and dst.get("omit",[]) in ([],[doc["calendar"]["first"]])
                and weeks(t[0] for t in left)==weeks(t[0] for t in right))
        if not ok:
            raise ValueError("Class time or calendar amendment was not authorized")
        moves.append(dict(id=k,course=s["course"],from_time=src,to_time=dst,room=x["room"],
                          posts=x["teachers"],dates=len(right),minutes=length*len(right)))
    return moves


def bounds(doc,prior,check):
    """An immovable-day lower bound strengthened by the heaviest single meeting.

    Each remaining person must still attend each individual meeting at its full
    length and intensity. Sum only the locked occurrences by date, then take the
    larger of the two bounds, so an event cannot be charged twice. The same
    order statistic applied to the lower bounds remains a lower bound.
    """
    fixed={s["id"] for s in doc["sections"] if s.get("locked") and s["id"] in prior["open"]}
    populations={}
    for role in ROLES:
        teacher=role=="instructor"
        people=check["taught"] if teacher else check["outcomes"]
        full={}
        common={}
        cache={}
        for uid,obj in people.items():
            ids=tuple(sorted(obj if teacher else obj["sections"]))
            if ids not in cache:
                days=Counter()
                maximum=0
                for sid in ids:
                    for d,x,y,_,_,intensity in check["events"][sid]:
                        value=(y-x)*intensity
                        maximum=max(maximum,value)
                        if sid in fixed:
                            days[d]+=value
                cache[ids]=max(maximum,max(days.values(),default=0))
            full[uid]=cache[ids]
            if (bool(ids) if teacher else obj["complete"]):
                common[uid]=cache[ids]
        def certificate(values):
            n=len(values)
            if not n:
                return None
            threshold=sorted(values.values(),reverse=True)[n//20]
            evidence=sorted(u for u,v in values.items() if v>=threshold)
            return dict(n=n,p95_floor=threshold,minimum_witness=n//20+1,at_or_above=len(evidence),
                        examples=evidence[:n//20+1],max_floor=max(values.values()),individual_hash=digest(values))
        populations[role]=dict(all=certificate(full),active=certificate(common))
    return populations
