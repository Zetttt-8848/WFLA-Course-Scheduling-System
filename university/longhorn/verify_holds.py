"""Cross-check resource exposure independently on minute bitsets, never summing occupied seats."""
from collections import Counter,defaultdict
from datetime import date
from itertools import combinations

from ..policies.austin_rotation import ROOMS


def span(m):
    start=m["start"] or m.get("note_start")
    end=m["end"] or m.get("note_end")
    if not start or not end:
        return 0
    a,b=[int(s[:-3])*60+int(s[-2:]) for s in (start,end)]
    if not 0<=a<b<=1440:
        raise ValueError("Unusable time block")
    return (1<<b)-(1<<a)


def dates(m):
    return m.get("candidate_dates",m["dates"]) or []


def primary(r):
    return r["rank"] in ("upper","lower")


def measures(rows):
    totals=defaultdict(Counter)
    tags=defaultdict(set)
    active=defaultdict(set)
    locs=defaultdict(set)
    anomalies=[]
    for r in rows:
        if not primary(r):
            continue
        parts=r["meetings"]+r["extra_meetings"]
        count=len(parts)
        timed=[m for m in parts if dates(m) and span(m)]
        placed=[m for m in timed if m["building"] and m["room"]]
        credited=[m for m in timed if m["teachers"]]
        review=any(m.get("candidate_basis") in {"special_review","missing_weekday"} for m in parts)
        for unit in (r["division"],"ALL"):
            totals[unit].update(numbers=1,components=count,dated=int(len(timed)==count),
                   located=int(len(placed)==count),instructor_listed=int(len(credited)==count),
                   basic=int(len(placed)==len(credited)==count and not review),
                   unresolved_calendar=int(review or len(timed)<count))
            tags[unit].update(x for m in parts for x in m["teachers"])
            active[unit].update(x for m in timed for x in m["teachers"])
            locs[unit].update((m["building"],m["room"]) for m in placed)
        for a,b in combinations(timed,2):
            overlap=span(a)&span(b)
            n=sum(d in dates(b) for d in dates(a))
            if overlap and n:
                anomalies.append(dict(unique=r["unique"],course=r["course"],first=str(a["index"]),
                  second=str(b["index"]),days=n,overlap_minutes=overlap.bit_count(),
                  room_equal=(a["building"],a["room"])==(b["building"],b["room"])))
    info={k:dict(v,labels=len(tags[k]),dated_labels=len(active[k]),locations=len(locs[k])) for k,v in totals.items()}
    return info,sorted(anomalies,key=lambda x:x["unique"])


def positions(r,m,basis):
    sequence=dates(m)
    for index,d in enumerate(sequence):
        place=m["room"]
        if r["course"] in ("CH 104M","CH 104N"):
            alt=ROOMS[r["group"]]
            if basis=="calendar_week":
                laps=(date.fromisoformat(d).toordinal()-date.fromisoformat(sequence[0]).toordinal())//7
            else:
                laps=index
            place=alt[(alt.index(place)+laps)%2]
        yield d,(m["building"],place) if m["building"] and place else None


def recount(rows,basis):
    raw={}
    owners={}
    letters={r["unique"]:{a["course"] for a in r["note_links"]} for r in rows}
    events=defaultdict(list)
    for r in rows:
        owners[r["unique"]]=r
        for m in r["meetings"]+r["extra_meetings"]:
            mask=span(m)
            if not mask:
                continue
            key=r["unique"],str(m["index"])
            raw[key]=tuple(m[x] for x in ("days","start","end","building","room"))
            for d,loc in positions(r,m,basis):
                names=m["teachers"] if basis=="label" else ([loc] if loc else [])
                for name in names:
                    events[name,d].append((key,mask,primary(r)))
    names=set()
    touched=set()
    involved=set()
    cross=set()
    time=Counter()
    pairs=defaultdict(set)
    freq=Counter()
    minutes=Counter()
    for (actor,day),items in events.items():
        ours=[mask for _,mask,under in items if under]
        if not ours:
            continue
        names.add(actor)
        time["resource_days"]+=1
        time["ug_occurrences"]+=len(ours)
        layers=[]
        for m in ours:
            time["ug_gross_minutes"]+=m.bit_count()
            for j,q in enumerate(layers):
                layers[j],m=q|m,q&m
                if not m:
                    break
            if m:
                layers.append(m)
        time["ug_max_claims"]=max(time["ug_max_claims"],len(layers))
        time["ug_union_minutes"]+=layers[0].bit_count()
        time["ug_multiple_minutes"]+=layers[1].bit_count() if len(layers)>1 else 0
        other=0
        for _,m,under in items:
            if not under:
                other|=m
        time["mixed_minutes"]+=(other&layers[0]).bit_count()
        for (x,a,ug1),(y,b,ug2) in combinations(items,2):
            if not (ug1 or ug2) or not a&b:
                continue
            u,v=x[0],y[0]
            cx,cy=owners[u]["course"],owners[v]["course"]
            if u==v:
                name="same_registration"
            elif cx!=cy and raw[x]==raw[y] and all(raw[x]) and cx in letters[v] and cy in letters[u]:
                name="reciprocal_exact"
            else:
                name=("same_course_" if cx==cy else "other_")+("equal_clock" if a==b else "partial_clock")
            k=("ug_" if ug1==ug2 else "mixed_")+name
            pairs[k].add((actor,frozenset((x,y))))
            freq[k]+=1
            minutes[k]+=(a&b).bit_count()
            touched.add(actor)
            for token,flag in ((u,ug1),(v,ug2)):
                if flag:
                    involved.add(token)
                    if ug1!=ug2:
                        cross.add(token)
    return dict(resources=len(names),resources_with_overlap=len(touched),ug_with_overlap=len(involved),
                ug_with_cross_level_overlap=len(cross),time=dict(time),
                pairs={k:dict(actor_component_pairs=len(p),dates=freq[k],pair_minutes=minutes[k])
                       for k,p in pairs.items()})


def verify(rows,report):
    census,internal=measures(rows)
    if census!=report["census"] or internal!=report["internal"]:
        raise ValueError("Component coverage or self-overlap mismatch")
    for basis in ("calendar_week","meeting_index","label"):
        target=report["label"] if basis=="label" else report["room"][basis]
        if target!=recount(rows,basis):
            raise ValueError("Minute-by-minute occupancy check failed: "+basis)
    return True
