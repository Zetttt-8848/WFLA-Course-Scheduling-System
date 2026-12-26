"""Map dated printed components to room and teaching-label occupancy without merging seats."""
from __future__ import annotations

from collections import Counter,defaultdict
from dataclasses import dataclass,replace
from itertools import combinations

from ..policies import austin_notes as notes
from ..policies import austin_rotation as rotations

UNDERGRAD={"lower","upper"}


@dataclass(frozen=True,slots=True)
class Block:
    unique:str
    index:str
    course:str
    division:str
    ug:bool
    basis:str
    dates:tuple[str,...]
    start:int|None
    end:int|None
    building:str|None
    room:str|None
    labels:tuple[str,...]

    @property
    def key(self):
        return self.unique,self.index

    @property
    def location(self):
        return (self.building,self.room) if self.building and self.room else None

    @property
    def timed(self):
        return bool(self.dates and self.start is not None and self.end is not None)


def minute(text):
    if text is None:
        return None
    h,m=map(int,text.split(":"))
    if not 0<=h<=23 or not 0<=m<60:
        raise ValueError("Invalid campus time")
    return 60*h+m


def blocks(rows):
    seen=set()
    for r in rows:
        for m in [*r["meetings"],*r["extra_meetings"]]:
            b=Block(r["unique"],str(m["index"]),r["course"],r["division"],r["rank"] in UNDERGRAD,
                m.get("candidate_basis",m["date_basis"]),tuple(m.get("candidate_dates",m["dates"]) or ()),
                minute(m["start"] or m.get("note_start")),minute(m["end"] or m.get("note_end")),
                m["building"],m["room"],tuple(m["teachers"]))
            if (b.key in seen or len(set(b.dates))!=len(b.dates) or len(set(b.labels))!=len(b.labels)
                or (b.timed and not b.start<b.end)):
                raise ValueError("Repeated reference or non-positive slot")
            seen.add(b.key)
            yield b


def reciprocal(rows):
    return {frozenset(((p["left"],str(p["left_index"])),(p["right"],str(p["right_index"]))))
            for p in notes.pairs(rows)}


def split_rooms(items,rows,basis):
    """Split the same component into disjoint dates. Never create a second seat pool."""
    phases=defaultdict(lambda:defaultdict(list))
    for event in rotations.expand(rows,basis=basis):
        phases[event["unique"],str(event["index"])][event["room"]].append(event["date"])
    for b in items:
        if b.key not in phases:
            yield b
            continue
        dates=phases.pop(b.key)
        if sorted(d for group in dates.values() for d in group)!=sorted(b.dates):
            raise ValueError("Alternation changed dates")
        for room,days in sorted(dates.items()):
            yield replace(b,room=room,dates=tuple(days))
    if phases:
        raise ValueError("Missing assigned components")


def internal(items):
    by_number=defaultdict(list)
    for b in items:
        if b.ug and b.timed:
            by_number[b.unique].append(b)
    result=[]
    for key,values in by_number.items():
        for a,b in combinations(values,2):
            minutes=min(a.end,b.end)-max(a.start,b.start)
            n=len(set(a.dates)&set(b.dates))
            if n and minutes>0:
                result.append(dict(unique=key,course=a.course,first=a.index,second=b.index,
                                   days=n,overlap_minutes=minutes,room_equal=a.location==b.location))
    return sorted(result,key=lambda row:row["unique"])


def classification(a,b,links):
    """Classify printed intersections only. This does not certify a physical conflict."""
    same=(a.start,a.end)==(b.start,b.end)
    if a.unique==b.unique:
        return "same_registration"
    if a.course==b.course:
        return "same_course_equal_clock" if same else "same_course_partial_clock"
    if frozenset((a.key,b.key)) in links:
        return "reciprocal_exact"
    return "other_equal_clock" if same else "other_partial_clock"


def calendars(components,kind):
    if kind not in ("room","label"):
        raise ValueError("Unknown resource")
    book=defaultdict(list)
    for b in components:
        if b.timed:
            actors=[b.location] if kind=="room" and b.location else b.labels if kind=="label" else []
            for resource in actors:
                for day in b.dates:
                    book[resource,day].append(b)
    return book


def sweep(items):
    """Return half-open interval union, multi-use minutes, peak claim count and every pair."""
    events=defaultdict(int)
    pairs=[]
    live=[]
    for v in sorted(items,key=lambda x:(x.start,x.end,x.key)):
        live=[u for u in live if u.end>v.start]
        pairs.extend((u,v,min(u.end,v.end)-v.start) for u in live)
        live.append(v)
        events[v.start]+=1
        events[v.end]-=1
    used=multiple=maximum=active=prev=0
    for t,n in sorted(events.items()):
        if active:
            used+=t-prev
        if active>1:
            multiple+=t-prev
        active+=n
        maximum=max(maximum,active)
        prev=t
    return used,multiple,maximum,pairs


def overlap_summary(components,kind,links):
    by_day=calendars(components,kind)
    names={actor for (actor,_),day in by_day.items() if any(c.ug for c in day)}
    counts=Counter()
    risks=defaultdict(set)
    classes=Counter()
    totals=Counter()
    touched=set()
    involved=set()
    cross_layer=set()
    for (actor,day),claims in by_day.items():
        if actor not in names:
            continue
        our=[b for b in claims if b.ug]
        if not our:
            continue
        counts["resource_days"]+=1
        counts["ug_occurrences"]+=len(our)
        counts["ug_gross_minutes"]+=sum(x.end-x.start for x in our)
        used,multiple,level,_=sweep(our)
        counts["ug_union_minutes"]+=used
        counts["ug_multiple_minutes"]+=multiple
        counts["ug_max_claims"]=max(level,counts["ug_max_claims"])
        contacts=[b for b in claims if not b.ug]
        external=sweep(contacts)[0]
        all_used,_,_,pairs=sweep(claims)
        counts["mixed_minutes"]+=used+external-all_used
        for a,b,duration in pairs:
            if not (a.ug or b.ug):
                continue
            touched.add(actor)
            line="mixed" if a.ug!=b.ug else "ug"
            tag=line+"_"+classification(a,b,links)
            u,v=sorted([a.key,b.key])
            risks[tag].add((actor,u,v))
            classes[tag]+=1
            totals[tag]+=duration
            for x in (a,b):
                if x.ug:
                    involved.add(x.unique)
                    if line=="mixed":
                        cross_layer.add(x.unique)
    return dict(resources=len(names),resources_with_overlap=len(touched),ug_with_overlap=len(involved),
                ug_with_cross_level_overlap=len(cross_layer),time=dict(sorted(counts.items())),
                pairs={k:dict(actor_component_pairs=len(risks[k]),dates=classes[k],pair_minutes=totals[k])
                       for k in sorted(risks)})


def audit(rows):
    items=list(blocks(rows))
    groups=defaultdict(list)
    for b in items:
        if b.ug:
            groups[b.unique].append(b)
    if len(groups)!=sum(r["rank"] in UNDERGRAD for r in rows):
        raise ValueError("Missing registration components")
    both=reciprocal(rows)
    census={}
    for unit in sorted({b.division for b in items if b.ug}|{"ALL"}):
        sample=[x for x in groups.values() if unit=="ALL" or unit==x[0].division]
        census[unit]=dict(numbers=len(sample),components=sum(map(len,sample)),
             dated=sum(all(m.timed for m in group) for group in sample),
             located=sum(all(m.timed and m.location for m in group) for group in sample),
             instructor_listed=sum(all(m.timed and m.labels for m in group) for group in sample),
             basic=sum(all(m.timed and m.location and m.labels and m.basis!="special_review"
                           for m in group) for group in sample),
             unresolved_calendar=sum(any(m.basis in ("special_review","missing_weekday") or not m.timed
                                         for m in group) for group in sample),
             labels=len({v for group in sample for m in group for v in m.labels}),
             dated_labels=len({v for group in sample for m in group if m.timed for v in m.labels}),
             locations=len({m.location for group in sample for m in group if m.location and m.timed}))
    room={}
    for basis in rotations.BASES:
        day_items=list(split_rooms(items,rows,basis))
        room[basis]=overlap_summary(day_items,"room",both)
    return dict(census=census,room=room,label=overlap_summary(items,"label",both),internal=internal(items))
