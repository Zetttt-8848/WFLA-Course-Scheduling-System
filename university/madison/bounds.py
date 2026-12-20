"""Relax all interactions between groups. Prove conditional ceilings without CP or solver routes."""
from collections import Counter, defaultdict
from itertools import combinations,product
from datetime import date,timedelta
from ..campus.protocol import at_least


def events(doc,mode):
    """Rebuild term days independently. The registered calendar has no substitutions."""
    cal=doc["calendar"]
    if cal.get("overrides") or cal.get("windows"):
        raise ValueError("Review independent date proof for a new semester")
    day=date.fromisoformat(cal["first"])
    last=date.fromisoformat(cal["last"])
    dates=defaultdict(set)
    while day<=last:
        if not any(s["first"]<=day.isoformat()<=s["last"] for s in cal["breaks"]):
            dates["MTWRFSU"[day.weekday()]].add(day)
        day+=timedelta(days=1)
    def minute(t):
        h,m=map(int,t.split(":"))
        return 60*h+m
    building={r["id"]:r["building"] for r in doc["rooms"]}
    result=defaultdict(list)
    for s in doc["sections"]:
        for o in s["options"]:
            if mode=="published" and o["id"]!=doc["published"].get(s["id"]):
                continue
            row,=doc["patterns"][o["pattern"]]
            if set(row)!={"days","start","end"}:
                raise ValueError("Unexpected date exceptions")
            result[s["id"]].append((set.union(*(dates[d] for d in row["days"])),
                                   minute(row["start"]),minute(row["end"]),building[o["room"]]))
    return result


def ceiling(doc,mode):
    """A necessary condition for each distinct request roster under its own reservations.

    Every person's complete enrollment consumes a seat in every compulsory
    component. Reservations cover all of each section. The admitted people
    carry exactly one FIG label. Dummy students outside the group cannot lend
    a seat. Keep the union across options, then choose the weakest valid cut.
    """
    section={s["id"]:s for s in doc["sections"]}
    courses={c["id"]:c for c in doc["courses"]}
    groups=defaultdict(list)
    for p in doc["students"]:
        key,admit=p["tags"]
        if admit!="admitted" or any(admit in s["reserves"] for s in doc["sections"]):
            raise ValueError("Unexpected multiple reservation access")
        groups[key].append(p)
    for s in section.values():
        if any(sum(s["reserves"].values())!=o["capacity"] for o in s["options"]):
            raise ValueError("Unrestricted seats need a different proof")
    choices=events(doc,mode)
    blocks=doc["fig"]["blocked"]
    result=[]
    for key,rows in groups.items():
        if not all(p["requests"]==rows[0]["requests"] for p in rows):
            raise ValueError("Unequal demand within group")
        capacity=len(rows)
        witness=None
        bundles=[]
        unavailable=set()
        forced=[]
        for req in rows[0]["requests"]:
            cid,=req["courses"]
            approved=[e["sections"] for e in courses[cid]["registration_sets"]
                      if key in e["any_tags"]]
            for sid in sorted(set.intersection(*map(set,approved))):
                forced.append(sid)
                cap=section[sid]["reserves"][key]
                if cap<capacity:
                    capacity=cap
                    witness=sid
            ok=[q for q in approved if all(choices[n] for n in q)]
            if not ok:
                unavailable.update(n for q in approved for n in q if not choices[n])
            bundles.append(ok)
        conflicts=Counter()
        feasible=False
        checked=0
        for combination in product(*bundles):
            ids=[s for tup in combination for s in tup]
            for assignment in product(*(choices[s] for s in ids)):
                checked+=1
                for (sid,a),(tid,b) in combinations(zip(ids,assignment),2):
                    if a[0].isdisjoint(b[0]):
                        continue
                    x,y=(a,b) if a[1]<=b[1] else (b,a)
                    gap=0 if x[3]==y[3] else doc["travel"][x[3]][y[3]]
                    if y[1]<x[2]+gap:
                        reason="overlap" if y[1]<x[2] else "walk"
                        conflicts[f"{sid}/{tid}/{reason}"]+=1
                        break
                else:
                    feasible=True
                    break
            if feasible:
                break
        upper=capacity if feasible else 0
        result.append(dict(fig=key,N=len(rows),upper=upper,can_meet_95=at_least(upper,len(rows)),
                           missing={k:blocks[k] for k in sorted(unavailable)},
                           conflicts={} if feasible else dict(conflicts),
                           cap_witness=witness,forced=sorted(forced),tested=checked))
    return result
