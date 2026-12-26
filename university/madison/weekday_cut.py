"""Independent necessary load in a complete calendar week.

Every possible placement contributes a nonnegative load on the selected
dates. Sum the per-class minima, not the full course load, over that subset.
Even a solution ignoring all room and attendance conflicts must put the
result somewhere in these dates. Use all 31 nonempty weekday subsets.
"""
from datetime import date,timedelta
from itertools import combinations
from collections import Counter
from pathlib import Path
import argparse

from ..campus.protocol import digest
from ..campus.runner import read,save
from .day_trials import parents
from .rest_menu import expand

WEEK=date(2026,9,14)
DATES=tuple((WEEK+timedelta(days=i)).isoformat() for i in range(5))
SETS=tuple(s for n in range(1,6) for s in combinations(range(5),n))
ARCHIVE=Path(__file__).with_name("weekday_cut.json")


def charges(pattern,intensity):
    value=[0]*5
    for row in pattern:
        if set(row)-{"start","end","days","omit"}:
            raise ValueError("New date rule needs direct review")
        def at(k):
            h,m=map(int,row[k].split(":"))
            return h*60+m
        for i,day in enumerate("MTWRF"):
            if day in row["days"] and DATES[i] not in row.get("omit",()):
                value[i]+=intensity*(at("end")-at("start"))
    return value


def bounds_for_week(doc,assigned):
    cal=doc["calendar"]
    if (not cal["first"]<=DATES[0]<=DATES[-1]<=cal["last"] or cal.get("windows") or cal.get("overrides")
            or any(b["first"]<=d<=b["last"] for d in DATES for b in cal["breaks"])):
        raise ValueError("Reference week is no longer a regular week")
    minimum={}
    for s in doc["sections"]:
        sid=s["id"]
        chosen=assigned["open"].get(sid)
        if not chosen:
            continue
        options=[q for q in s["options"] if s.get("locked") in (None,q["id"])]
        if chosen not in {q["id"] for q in options}:
            raise ValueError("Locked original changed")
        vectors={tuple(charges(doc["patterns"][q["pattern"]],s["intensity"])) for q in options}
        minimum[sid]=[min(sum(v[i] for i in subset) for v in vectors) for subset in SETS]
    return minimum


def bound(sids,minimum):
    # Each individual has to take the same physical courses throughout.
    value,at=0,0
    for j,group in enumerate(SETS):
        need=sum(minimum[s][j] for s in sids)
        candidate=(need+len(group)-1)//len(group)
        if candidate>value:
            value,at=candidate,j
    return dict(days=["MTWRF"[i] for i in SETS[at]],
                charges={k:minimum[k][at] for k in sorted(sids) if minimum[k][at]},floor=value)


def witness(doc,prior,review):
    minimum=bounds_for_week(doc,prior)
    lower={uid:bound(sids,minimum) for uid,sids in review["taught"].items()}
    actual={}
    for u,sids in review["taught"].items():
        days=Counter()
        for sid in sids:
            for when,a,b,_,_,effort in review["events"][sid]:
                days[when]+=(b-a)*effort
        actual[u]=max(days.values(),default=0)
        if lower[u]["floor"]>actual[u]:
            raise ValueError("Witness contradicts the given input")
    result={}
    for label,ids in (("all",sorted(actual)),("active",[u for u in sorted(actual) if review["taught"][u]])):
        n=len(ids)
        if not n:
            raise ValueError("Empty reference population")
        order=sorted(ids,key=lambda u:(-lower[u]["floor"],u))[:1+n//20]
        initial=sorted(actual[u] for u in ids)[(95*n-1)//100]
        result[label]=dict(n=n,floor=lower[order[-1]]["floor"],before=initial,
            proof={uid:lower[uid] for uid in order})
    return result


def generate():
    entries=[]
    for case,arm,row,doc,prior,check,first in parents():
        group=witness(*expand(doc,prior,check))
        entries.append(dict(origin=case["id"],arm=arm,allocation=digest(prior["assignments"]),teacher=group))
    return dict(week=DATES[0],method="weekday_subset_sum",scope="fixed classes and posts in the weekly permission set",
                rows=entries)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--new",type=Path)
    args=cli.parse_args()
    results=generate()
    if args.new:
        save(args.new,results,pretty=True)
    elif results!=read(ARCHIVE):
        raise ValueError("Teacher lower bounds differ from the archive")
    for row in results["rows"]:
        print(row["origin"],row["arm"],[(s["floor"],s["before"]) for s in row["teacher"].values()])
