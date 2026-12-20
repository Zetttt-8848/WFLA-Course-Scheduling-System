"""Certified room envelopes and conditional activation of a pre-announced timetable."""
from __future__ import annotations
from collections import Counter,defaultdict
from copy import deepcopy
from itertools import combinations
from math import ceil
from pathlib import Path

from .archive import require
from .standby import TRACKS,ELECTIVES,track,ceiling,duration,activate
from ..campus.audit import audit
from ..campus.choices import occurrence
from ..campus.protocol import cohort,digest,SPEC
from ..campus.runner import read

DESIGN=read(Path(__file__).with_name("callup.json"))
ID=DESIGN["id"]


def room_witness(d,patterns):
    """Maximum number of distinct, compatible occupied patterns in one room.

    Deduplication of pattern IDs is safe because a valid lecture has positive
    contact and two uses of the same pattern in the same room would collide.
    A section and staff may be counted in several rooms in this relaxation.
    """
    events={}
    for name in sorted(patterns):
        rows=sorted((day,s["start"],s["end"]) for s in d["patterns"][name]
                    for day in occurrence(s,d["calendar"]))
        if rows:
            events[name]=rows
    collisions={}
    for u,v in combinations(sorted(events),2):
        when=next((day for day,a,b in events[u] for day2,c,e in events[v]
                   if day==day2 and a<e and c<b),None)
        if when:
            collisions[u,v]=when
    require(len(events)<=14,"Room enumeration only valid for registered small grids")
    for count in range(len(events),-1,-1):
        for selected in combinations(sorted(events),count):
            if not any(pair in collisions for pair in combinations(selected,2)):
                return dict(limit=count,patterns=sorted(events),independent=list(selected),
                            overlaps=[[u,v,day] for (u,v),day in collisions.items()])


def room_bound(d,arrivals=None):
    """Necessary lecture count under full incumbent protection.

    Without arrivals require ability to admit every one of H students into
    each track separately using common placements. With arrivals, give the
    model the benefit of choosing any subset attaining the new-student gate.
    """
    totals=Counter(track(p) for p in cohort(d)[0].values())
    require(set(totals)==set(TRACKS),"Not the four-track panel")
    places=defaultdict(set)
    supply=defaultdict(list)
    for c in d["courses"]:
        if c["id"] in TRACKS:
            require("LEC" in c["components"] and not c.get("aliases"),"Unexpected track")
    for s in d["sections"]:
        k=s["course"]
        if k not in TRACKS or s["component"]!="LEC":
            continue
        for o in s["options"]:
            require(o.get("room") and o.get("pattern"),"Only physical lecture options in this bound")
            places[o["room"]].add(o["pattern"])
        supply[k].append(max(o["capacity"] for o in s["options"]))
    rooms={k:room_witness(d,v) for k,v in sorted(places.items())}
    upper=sum(r["limit"] for r in rooms.values())
    new=Counter(track(p) for p in arrivals) if arrivals is not None else {k:ceiling(d) for k in TRACKS}
    asked=sum(new.values())
    threshold=asked if arrivals is None else (SPEC["goal"][0]*asked+99)//100
    # Maximum additional demand that can fit for each possible lecture count.
    frontier={0:0}
    detail={}
    for k in TRACKS:
        caps=sorted(supply[k],reverse=True)
        choices={n:min(new[k],sum(caps[:n])-totals[k]) for n in range(len(caps)+1)
                 if sum(caps[:n])>=totals[k]}
        detail[k]=dict(target=new[k],incumbents=totals[k],capacities=caps)
        cur={}
        for n,v in frontier.items():
            for m,w in choices.items():
                cur[n+m]=max(cur.get(n+m,-1),v+w)
        frontier=cur
    need=min((n for n,v in frontier.items() if v>=threshold),default=None)
    can=max((v for n,v in frontier.items() if n<=upper),default=None)
    return dict(scope="all_mixtures" if arrivals is None else "event",per_track=detail,rooms=rooms,
                min_lectures=need,max_lectures=upper,lecture_gap=max(0,need-upper) if need is not None else None,
                excluded=need is None or need>upper,frontier=[[n,v] for n,v in sorted(frontier.items())],
                new_upper=can if arrivals is not None else None,
                entry_target=threshold if arrivals is not None else None)


def authorize_rooms(base):
    """Authorize existing same-building elective rooms only for standby lectures."""
    d=deepcopy(base)
    rooms={r["id"]:r for r in d["rooms"]}
    leases={o["room"] for s in d["sections"] if s["course"] in ELECTIVES and
            s["component"]=="LEC" and not s["id"].startswith("ST-") for o in s["options"]}
    for s in d["sections"]:
        if s["course"] not in TRACKS or not s["id"].startswith("ST-") or s["component"]!="LEC":
            continue
        for o in list(s["options"]):
            for rid in sorted(leases):
                dest=rooms[rid]
                if (rid!=o["room"] and dest["building"]==rooms[o["room"]]["building"]
                        and dest["capacity"]>=o["capacity"] and
                        set(s.get("features",()))<=set(dest.get("features",()))):
                    s["options"].append(dict(o,id=f"pool-{rid}-{o['id']}",room=rid))
    d["provenance"]["conditional_room_authority"]=digest(DESIGN)
    check_authority(base,d)
    return d


def check_authority(base,d):
    require({k:v for k,v in d.items() if k not in ("sections","provenance")}==
            {k:v for k,v in base.items() if k not in ("sections","provenance")} and
            d["provenance"]==dict(base["provenance"],conditional_room_authority=digest(DESIGN)),
            "Unexpected resource or demand change")
    active={r["id"]:r for r in base["rooms"]}
    leased=set()
    for s in base["sections"]:
        if s["component"]=="LEC" and s["course"] in ELECTIVES and not s["id"].startswith("ST-"):
            leased.update(o["room"] for o in s["options"])
    for orig,current in zip(base["sections"],d["sections"],strict=True):
        n=len(orig["options"])
        require(dict(current,options=current["options"][:n])==orig,"Original option or policy changed")
        for opt in current["options"][n:]:
            dst=active[opt["room"]]
            require(current["id"].startswith("ST-") and current["course"] in TRACKS and
                    current["component"]=="LEC" and opt["room"] in leased and dst["capacity"]>=opt["capacity"]
                    and set(current.get("features",()))<=set(dst.get("features",())) and
                    any(o==dict(opt,id=o["id"],room=o["room"]) and
                        dst["building"]==active[o["room"]]["building"] and o["room"]!=opt["room"]
                        for o in orig["options"]),"Unauthorized extension")


def sections(package):
    return {sid for choices in package.values() for entry in choices for sid in entry["sections"]}


def mask_table(tickets,ids):
    """All reachable unions after each prefix, using a small bit mask per reserve section."""
    bits={s:1<<j for j,s in enumerate(ids)}
    masks=[{0}]
    for ticket in tickets:
        require(set(ticket)==set(TRACKS),"Missing slot alternative")
        actions={sum(bits.get(s,0) for s in sections(p)) for p in ticket.values()}
        masks.append({prior|add for prior in masks[-1] for add in actions})
    return masks


def levels(n,slots):
    return {level:dict(share=round(100*v["max_changed_share"]),count=min(slots,ceil(n*v["new_share"])))
            for level,v in SPEC["levels"].items()}


def pending(d,plan,a):
    menu={s["id"]:s for s in d["sections"]}
    return sorted(sid for sid in plan["open"] if sid.startswith("ST-") and
                  not a["occupancy"][sid]["assigned"] and not menu[sid].get("occupied")
                  and not menu[sid].get("required") and not menu[sid].get("locked"))


def charge(d,plan):
    """Instruction, counting each teacher in the team once, not their availability."""
    by={s["id"]:s for s in d["sections"]}
    return {sid:duration(d,o["pattern"])*len(o["teachers"]) for sid,x in plan["open"].items()
            for o in by[sid]["options"] if o["id"]==x}


def suspend(plan,idle):
    return dict(plan,open={k:v for k,v in plan["open"].items() if k not in idle})


def minimize_idle(d,old,plan,tickets):
    """Maximum pending minutes, then most closures, then smallest sorted ID tuple."""
    checked=audit(d,plan)
    require(checked["valid"],"Unverified reserve plan")
    ids=pending(d,plan,checked)
    require(len(ids)<=11,"More options than the registered panel")
    loads=charge(d,plan)
    rank=None
    masks=mask_table(tickets,ids)
    stats=levels(checked["N"],len(tickets))
    feasible=0
    for x in range(1<<len(ids)):
        k=x.bit_count()
        n=min(len(old["open"]),len(plan["open"])-k)
        limits={}
        for level,cfg in stats.items():
            count=cfg["count"]
            maximum=max((m&x).bit_count() for m in masks[count])
            limit=n*cfg["share"]//100
            if maximum>limit:
                break
            limits[level]=dict(limit=limit,maximum=maximum,count=count,states=len(masks[count]))
        else:
            chosen=[sid for i,sid in enumerate(ids) if x>>i&1]
            value=sum(loads[s] for s in chosen)
            score=(-value,-k,chosen)
            feasible+=1
            if rank is None or score<rank:
                result=dict(idle=chosen,minutes=value,budgets=limits)
                rank=score
    result.update(eligible=ids,subsets=1<<len(ids),accepted=feasible,complete_search=True)
    return result


def certify_idle(d,old,plan,tickets,decision):
    """Independent set-valued replay on every prefix. No bit positions or CP variables."""
    full=audit(d,plan)
    idle=set(decision["idle"])
    cold=suspend(plan,idle)
    a=audit(d,cold)
    require(full["valid"] and a["valid"] and full["outcomes"]==a["outcomes"] and
            set(cold["open"])|idle==set(plan["open"]) and len(idle)==len(decision["idle"]),
            "Suspension changed the incumbent plan")
    by={s["id"]:s for s in d["sections"]}
    for sid in idle:
        require(sid.startswith("ST-") and not full["occupancy"][sid]["assigned"]
                and not any(by[sid].get(k) for k in ("required","locked","occupied")),"Not a vacant option")
    minutes=sum(e[2]-e[1] for teaching in full["taught"].values()
                for sid in teaching if sid in idle for e in full["events"][sid])
    require(minutes==decision["minutes"],"Instructional time changed")
    reached={frozenset()}
    maxima=[0]
    for ticket in tickets:
        alternatives={frozenset(s for values in ticket[k].values() for v in values for s in v["sections"] if s in idle)
                      for k in TRACKS}
        reached={x|y for x in reached for y in alternatives}
        maxima.append(max(map(len,reached)))
    require(decision["budgets"].keys()==SPEC["levels"].keys(),"Missing intensity")
    for level,params in SPEC["levels"].items():
        c=decision["budgets"][level]
        count=min(len(tickets),ceil(a["N"]*params["new_share"]))
        n=min(len(cold["open"]),len(old["open"]))
        limit=round(100*params["max_changed_share"])*n//100
        require(count==c["count"] and limit==c["limit"] and
                max(maxima[:count+1])==c["maximum"]<=limit,"Mixture can break activation promise")
    return cold,a


def dispatch(cold,full,people,tickets,doc):
    """Open only requested held options. Preserve all placements, including ones reopened."""
    proposal=activate(cold,people,tickets,doc)
    needed=set()
    for p in people:
        needed.update(sections(proposal["assignments"][p["id"]]))
    selected={sid:opt for sid,opt in full["open"].items() if sid in needed or sid in cold["open"]}
    return dict(proposal,open=selected)
