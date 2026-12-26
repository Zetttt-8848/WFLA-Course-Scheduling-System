"""Place co-required classes near one another without adding any room or contact hour.

The caller supplies a registered original case. Only the room field can
change on a newly offered placement. Classes without a verified placement
stay blocked, even if the ledger appears to have ample free space.
"""
from collections import defaultdict
from copy import deepcopy
from itertools import combinations,product
from .registration import DESIGN,ROOT,cases
from .instance import build
from .bounds import events,ceiling
from ..campus.protocol import digest
from ..campus.runner import read
from ..campus.schema import validate
from ..policies.madison import rooms

CONFIG=read(ROOT/"followup.json")


def crosswalk(doc):
    """Distinct physical enrollments, honoring the language alternatives."""
    picks=defaultdict(list)
    for row in doc["fig"]["registrations"]:
        if row["required"] or doc["fig"]["case"]["optional"]=="all":
            picks[row["fig"]].append(row["alternatives"])
    return {key:[tuple(x for section_tuple in combo for x in section_tuple)
                 for combo in product(*slots)] for key,slots in picks.items()}


def touches(x,y,gap):
    if x[0].isdisjoint(y[0]):
        return False
    a,b=sorted((x,y),key=lambda v:v[1])
    return 0<=b[1]-a[2]<gap


def overlap(x,y):
    return not x[0].isdisjoint(y[0]) and x[1]<y[2] and y[1]<x[2]


def eligible_rooms(doc):
    table={r["room_id"]:r for r in rooms()}
    choices={}
    for r in doc["rooms"]:
        meta=table[r["id"]]
        if (not meta["static_candidate"] or meta["capacity"]!=r["capacity"]
                or meta["building"]!=r["building"]):
            raise ValueError("Room evidence is no longer applicable")
        choices[r["id"]]=meta
    return choices


def permits(doc,option,room):
    cutoff=room["local_control_after"]
    return (option["capacity"]<=room["capacity"] and
            (not cutoff or all(t["end"]<=cutoff for t in doc["patterns"][option["pattern"]])))


def expand(base,arm):
    if arm not in CONFIG["arms"] or digest(DESIGN)!=CONFIG["design_sha256"]:
        raise ValueError("Unregistered scheme")
    if base["fig"]["case"] not in cases() or base["fig"]["design_sha256"]!=digest(DESIGN):
        raise ValueError("Foreign FIG case")
    doc=deepcopy(base)
    doc["scenario_id"]+="-"+arm
    timed=events(base,"coverage")
    sections={s["id"]:s for s in doc["sections"] if s["required"]}
    allowed=eligible_rooms(doc)
    # Every old section has one published placement and at most one staff
    # assignment across both time and room variants.
    home={}
    exemplars={}
    existing=set()
    occupied=defaultdict(list)
    for sid,s in sections.items():
        for t,o in zip(timed[sid],s["options"],strict=True):
            key=(sid,o["pattern"])
            exemplars.setdefault(key,(t,o))
            existing.add((*key,o["room"]))
            if o["id"]==base["published"][sid]:
                home[sid]=t[3]
                occupied[o["room"]].append((sid,t))
    if set(home)!=set(sections):
        raise ValueError("Not all sections have a constructed baseline")
    close=defaultdict(set)
    gap=doc["fig"]["case"]["interbuilding_minutes"]
    for lists in crosswalk(base).values():
        for combo in lists:
            for a,b in combinations(combo,2):
                if a not in home or b not in home:
                    continue
                if any(touches(x,y,gap) for x in timed[a] for y in timed[b]):
                    close[a].add(home[b])
                    close[b].add(home[a])
    def append(sid,orig,r):
        key=(sid,orig["pattern"],r)
        if key in existing:
            return False
        row=sections[sid]
        existing.add(key)
        row["options"].append(dict(orig,id=f"near-{len(row['options']):04}",room=r))
        return True
    blockers=set()
    direct=0
    for (sid,period),(t,o) in exemplars.items():
        if sid not in close:
            continue
        for rid,meta in allowed.items():
            if arm=="same-building" and meta["building"] not in close[sid]:
                continue
            if not permits(doc,o,meta):
                continue
            direct+=append(sid,o,rid)
            if arm=="shared-book":
                blockers.update(k for k,other in occupied[rid] if k not in close and overlap(t,other))
    # A single extra layer. Each obstructing baseline class may acquire
    # one additional free room at its existing published time; no cascades.
    release=0
    for sid in sorted(blockers):
        o=next(z for z in sections[sid]["options"] if z["id"]==base["published"][sid])
        t=exemplars[sid,o["pattern"]][0]
        for rid,room in allowed.items():
            if (permits(doc,o,room) and all(k==sid or not overlap(t,other) for k,other in occupied[rid])
                    and append(sid,o,rid)):
                release+=1
                break
    immutable(base,doc)
    return doc,dict(threatened=sorted(close),extra_options=direct,obstructions=sorted(blockers),
                    extra_obstruction_options=release)


def immutable(base,doc):
    """Verify input changes field by field before counterfactual enrollment."""
    if ({k:v for k,v in base.items() if k not in ("sections","scenario_id")}!=
            {k:v for k,v in doc.items() if k not in ("sections","scenario_id")}):
        raise ValueError("Ledger changed outside room alternatives")
    rooms_by_id=eligible_rooms(base)
    for s,new in zip(base["sections"],doc["sections"],strict=True):
        old=s["options"]
        if s!=dict(new,options=new["options"][:len(old)]):
            raise ValueError("Changed or withdrawn original option")
        for added in new["options"][len(old):]:
            room=rooms_by_id.get(added["room"])
            if (not room or not permits(doc,added,room) or
                    not any(dict(added,id=o["id"],room=o["room"])==o for o in old)):
                raise ValueError("Unauthorized alteration to resource or time")
    validate(doc)


def relaxed(base,doc):
    """Verify every FIG independently with full room choices but no inter-group competition.

    Projection to zero travel gives an upper bound with the original rooms
    since additional locations never change periods. Refine it by looking
    for a simultaneous compatible selection of periods and buildings for
    that individual. This cannot assert feasibility of a shared timetable.
    """
    shortcut=dict(base,travel={k:dict.fromkeys(row,0) for k,row in base["travel"].items()})
    caps=ceiling(shortcut,"coverage")
    ev=events(doc,"coverage")
    signatures={}
    for sid,domain in ev.items():
        signatures[sid]=list(dict.fromkeys((frozenset(dt),i,j,b) for dt,i,j,b in domain))
    def fits(a,b):
        if a[0].isdisjoint(b[0]):
            return True
        x,y=(a,b) if a[1]<=b[1] else (b,a)
        return y[1]>=x[2]+(0 if x[3]==y[3] else doc["travel"][x[3]][y[3]])
    def possible(domains):
        if not domains:
            return True
        if not all(domains):
            return False
        first,*rest=sorted(domains,key=len)
        return any(possible([[y for y in ys if fits(x,y)] for ys in rest]) for x in first)
    groups=crosswalk(doc)
    output=[]
    for record in caps:
        fig=record["fig"]
        n=record["N"]
        k=record["upper"]
        reasons=sorted({r for vals in record["missing"].values() for r in vals})
        if record["conflicts"]:
            reasons.append("overlap")
        if k and not any(possible([signatures[i] for i in combo]) for combo in groups[fig]):
            k=0
            reasons.append("walk")
        if record["cap_witness"]:
            reasons.append("reserved_limit")
        output.append(dict(fig=fig,N=n,upper=k,reasons=reasons))
    return output
