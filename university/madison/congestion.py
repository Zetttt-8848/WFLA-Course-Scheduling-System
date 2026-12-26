"""Additional development diagnoses. Independent interval and room matching certificates."""
from collections import defaultdict
from .bounds import events,ceiling


def hall(graph):
    """A forced activity with no augmenting path witnesses a deficient room set."""
    occupants={}
    def visit(k):
        if k in seen:
            return False
        seen.add(k)
        for r in sorted(graph[k]):
            if r not in occupants or visit(occupants[r]):
                occupants[r]=k
                return True
        return False
    for activity in sorted(graph):
        seen=set()
        if not visit(activity):
            neighbors=set.union(*(graph[k] for k in seen))
            if len(neighbors)>=len(seen):
                raise ValueError("Invalid alternating-tree witness")
            return dict(sections=sorted(seen),rooms=sorted(neighbors))
    return None


def room_bound(doc,trial):
    """Only remove a time if it lacks even one compatible partner for a mandatory companion.

    For each common teaching instant, keep classes which must all be held
    then. Even in the relaxation giving each class its entire surviving room
    neighborhood, a Hall deficit is a contradiction. Absence of a deficit
    is not a claim that these classes can run together.
    """
    if "history" in doc:
        raise ValueError("Only registered FIG normal units")
    full=events(doc,"coverage")
    required={s["id"]:s for s in doc["sections"] if s.get("required")}
    model={k:list(zip(full[k],s["options"],strict=True)) for k,s in required.items()}
    forced=trial["forced"]
    if not set(forced)<=required.keys() or not trial["upper"]:
        return None
    def compatible(a,b):
        if a[0].isdisjoint(b[0]):
            return True
        x,y=(a,b) if a[1]<=b[1] else (b,a)
        gap=0 if x[3]==y[3] else doc["travel"][x[3]][y[3]]
        return y[1]>=x[2]+gap
    while True:
        changed=False
        for k in forced:
            left=[(x,o) for x,o in model[k] if all(any(compatible(x,y) for y,_ in model[j])
                                                 for j in forced if j!=k)]
            if not left:
                return dict(kind="incompatible",section=k)
            if len(left)<len(model[k]):
                changed=True
                model[k]=left
        if not changed:
            break

    spans=[]
    instants=set()
    for k,domain in model.items():
        dates=set.intersection(*(x[0] for x,_ in domain))
        start=max(x[1] for x,_ in domain)
        end=min(x[2] for x,_ in domain)
        if start>=end or not dates:
            continue
        spans.append((k,dates,start,end,{o["room"] for _,o in domain}))
        instants.update((day,start) for day in dates)
    tested=set()
    for date,t in sorted(instants):
        graph={k:rooms for k,days,a,b,rooms in spans if date in days and a<=t<b}
        if not set(forced).intersection(graph) or tuple(graph) in tested:
            continue
        tested.add(tuple(graph))
        proof=hall(graph)
        if proof:
            return dict(kind="rooms",date=date.isoformat(),minute=t,
                        options={k:[o["id"] for x,o in model[k]] for k in proof["sections"]},**proof)
    return None


def prove(doc,counts):
    rows=ceiling(doc,"coverage")
    if len(rows)!=len(counts):
        raise ValueError("Incorrect FIG count")
    for row,k in zip(rows,counts,strict=True):
        row["K"]=k
        if k>row["upper"]:
            raise ValueError("Contradicts relaxed bound")
        if k<row["upper"]:
            proof=room_bound(doc,row)
            if proof and k:
                raise ValueError("Contradicts resource witness")
            row["proof"]=proof
        row["conditional_upper"]=0 if row.get("proof") else row["upper"]
    return rows
