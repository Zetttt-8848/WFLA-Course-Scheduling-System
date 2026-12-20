"""Translate scoped public offerings into explicit, conditional, synthetic baskets."""
from __future__ import annotations
from collections import defaultdict
from functools import lru_cache
from math import ceil
from pathlib import Path

from ..campus.fixtures import system,course,building,person,staff,section,slot,option
from ..campus.protocol import digest
from ..campus.runner import read
from ..campus.schema import validate,Invalid
from ..catalogs.requirements.leaf.records import read_school
from ..policies import atlanta,rice_cases,rice_reservations
from ..trials.profile import calendar_for
from ..trials.registry import variant

ROOT=Path(__file__).parent
DESIGN=read(ROOT/"registry.json")
SCHOOLS=("gatech.edu","rice.edu")
TAG=DESIGN["id"]


def cases():
    for key in SCHOOLS:
        for scenario in DESIGN[key]["scenarios"]:
            yield key,scenario["id"]


def _start(key,scenario):
    if key not in SCHOOLS or variant(key)!=DESIGN["split"]:
        raise Invalid("Wrong profile or split")
    spec=next((r for r in DESIGN[key]["scenarios"] if r["id"]==scenario),None)
    if spec is None:
        raise Invalid("Unregistered scenario")
    d=system("blank",0)
    cal,assumed=calendar_for(key)
    if assumed or DESIGN["term"]!=d["term"]:
        raise Invalid("Term not supported")
    d.update(school_id=key,scenario_id=TAG+"-"+scenario,calendar=cal,patterns={},published={},
             evidence_type="public_simulation",seat_pools=[],
             provenance=dict(registration=digest(DESIGN),source=DESIGN[key]["source"],scenario=spec,
                   partial=True,official_registration=False,teacher_and_demand_assumptions=True,
                   scope="Restricted published course subset; attendance, eligibility and other bookings unknown.",
                   offerings={},degrees={}))
    return d,spec


def _release(d):
    d["population"]["enrolled_count"]=len(d["students"])
    d["provenance"]["generated_fields"]=["staff","individual_requests","eligibility","travel",
        "preferences","focus_intensity","other_occupancy","availability"]
    validate(d)
    return d


def _item(d,s,source):
    d["sections"].append(s)
    d["published"][s["id"]]=s["options"][0]["id"]
    d["provenance"]["offerings"][s["id"]]=source


def _times(d,key,r,dated=False):
    slots=d["patterns"].setdefault(key,[])
    if r["clock_status"]!="fixed":
        raise Invalid("Unknown time")
    dates={"first":r["first"],"last":r["last"]} if dated else {}
    slots.append(slot(r["days"],r["start"],r["end"],**dates))


def _gt(scenario):
    key="gatech.edu"
    d,spec=_start(key,scenario)
    degrees=DESIGN[key]["degrees"]
    codes=DESIGN[key]["courses"]
    pairs=[p for p in atlanta.alternatives() if p["course"] in codes and p["times_known"] and p["both_av_counts"]]
    refs={p[k] for p in pairs for k in ("lecture","studio")}
    shown=defaultdict(list)
    for r in atlanta.meetings():
        if r["ref"] in refs:
            if not r["ug_catalog_listed"] or not r["studio_required"] or not r["nominal_capacity"]:
                raise Invalid("Incomplete cross-check")
            shown[r["ref"]].append(r)
    if set(shown)!=refs:
        raise Invalid("Missing linked section")
    for code in codes:
        hours={r["catalog_credits"] for rows in shown.values() for r in rows if r["course"]==code}
        if hours!={"2"}:
            raise Invalid("Course credits changed")
        d["courses"].append(course(code,components=["LEC","STUDIO"],credits=2))
    rooms={}
    role_count={"lecture":3,"studio":6}
    for role,n in role_count.items():
        for i in range(n):
            component="LEC" if role=="lecture" else "STUDIO"
            d["teachers"].append(staff(f"{role}-{i+1}",[k+":"+component for k in codes],
                max_minutes=13000,max_daily=300,max_weekly=600,max_sections=7,
                available=[slot("MTWRF","07:00","20:00")]))
    # Synthetic staff assignment runs in chronological order and respects the
    # assumed transfer matrix. The source discloses no such staffing permission.
    busy=defaultdict(list)
    standard=defaultdict(lambda:defaultdict(int))
    for ref,rows in sorted(shown.items(),key=lambda x:(x[1][0]["start"],x[0])):
        r=rows[0]
        room=r["room_id"]
        if not room or not all(a["room_id"]==room and a["course"]==r["course"] for a in rows):
            raise Invalid("Location changed within a CRN")
        rooms[room]=building(room,r["nominal_capacity"],r["building"],"Atlanta")
        for block in rows:
            _times(d,ref,block)
        role=r["type"]
        component="LEC" if role=="lecture" else "STUDIO"
        standard[r["course"],r["group_id"]][component]+=r["nominal_capacity"]
        cap=r["nominal_capacity"]*spec["seating_pct"]//100
        def minute(t):
            return 60*int(t[:2])+int(t[-2:])
        teachers=[f"{role}-{i+1}" for i in range(role_count[role])]
        def conflicts(tid):
            return any(set(now["days"])&set(prev["days"]) and
                       minute(now["start"])-minute(prev["end"])<(0 if now["building"]==prev["building"] else spec["walk"])
                       for prev in busy[tid] for now in rows)
        ranked=sorted(teachers,key=lambda t:(conflicts(t),len(busy[t]),t))
        busy[ranked[0]].extend(rows)
        choices=[option("primary",ref,room,ranked[0],cap),
                 option("backup",ref,room,ranked[1],cap)]
        unit=section(ref,r["course"],choices,component=component,link=r["group_id"],
                     intensity=4 if role=="studio" else 3)
        _item(d,unit,dict(reference=ref,source=r["source"],calendar="term span assumed",
                          room_source=r["room_source"],AV_seating=r["nominal_capacity"],
                          enrollment_limit=None,admitted_capacity_assumed=cap,link_rule=DESIGN[key]["rule"]))
    d["rooms"]=list(rooms.values())
    sites=sorted({x["building"] for x in d["rooms"]})
    d["travel"]={a:{b:spec["walk"] for b in sites if b!=a} for a in sites}
    ceilings={cid:sum(min(x["LEC"],x["STUDIO"]) for (c,g),x in standard.items() if c==cid) for cid in codes}
    n=ceil(min(ceilings.values())*spec["demand_pct"]/100)
    for i in range(n):
        d["students"].append(person(f"GT-{i:05}",codes,year="1",campus="Atlanta",majors=[degrees[i%2]],
                                   disciplines=["Physics"],min_credits=4,max_credits=4))
    d["provenance"].update(linked_pairs=len(pairs),AV_ceiling=ceilings,
                           degrees={k:dict(year="First Year",term="Fall Semester",portion=4,
                                            printed_total=15) for k in degrees})
    return _release(d)


@lru_cache(None)
def _degree(key):
    candidates=[x for x in read_school("rice.edu") if x["url"].endswith("/"+key+"/")]
    if len(candidates)!=1:
        raise Invalid("Ambiguous Rice degree page")
    return candidates[0]


def _rice(scenario):
    key="rice.edu"
    d,spec=_start(key,scenario)
    paths=DESIGN[key]["paths"]
    codes={s for _,_,_,items in paths for s in items}
    by_ref=defaultdict(list)
    for rows in (rice_cases.meetings("CMOR"),rice_reservations.meetings()):
        for r in rows:
            if r["primary"] and r["course"] in codes:
                if not r["ug_listed"] or not r["section_max"] or "permission_required" in r["flags"]:
                    raise Invalid("Missing undergraduate scope or explicit approval needed")
                by_ref[r["ref"]].append(r)
    units={}
    for cid in sorted(codes):
        points={row["section_credits"] for records in by_ref.values() for row in records if row["course"]==cid}
        if len(points)!=1:
            raise Invalid("Inconsistent credit unit")
        units[cid]=int(next(iter(points)))
        d["courses"].append(course(cid,credits=units[cid],components=["LEC","EXTRA"] if cid=="CMOR 220" else ["LEC"]))
    def add_teacher(name,cid):
        d["teachers"].append(staff(name,[cid],max_minutes=5000,max_daily=180,max_weekly=260,max_sections=3,
                                    available=[slot("MTWRF","07:00","21:00")]))
    def add_room(name,size):
        d["rooms"].append(building(name,size,"Hypothetical shared site","Houston"))
    linked={k:v for k,v in by_ref.items() if v[0]["course"]=="CMOR 220"}
    pools={v[0]["group_id"] for v in linked.values()}
    limits={r["group_max"] for rows in linked.values() for r in rows}
    common={(x[0]["days"],x[0]["start"],x[0]["end"],x[0]["first"],x[0]["last"]) for x in linked.values()}
    if (len(linked)!=9 or len(pools)!=1 or limits!={153} or len(common)!=1
            or not all(len(v)==2 for v in linked.values())):
        raise Invalid("Unresolved shared meeting")
    for n in range(1,5):
        add_teacher(f"TA-{n}","CMOR 220")
        add_room(f"lab-{n}",max(v[0]["section_max"] for v in linked.values()))
    counts=defaultdict(int)
    for ref,rows in sorted(by_ref.items()):
        r=rows[0]
        cid=r["course"]
        maximum=r["section_max"]
        source=dict(reference=ref,url=r["source"],section_max=maximum,group_max=r["group_max"],
                    dates=r["date_basis"],location="assumed",cohort=r.get("cohort"))
        if cid=="CMOR 220":
            b=rows[1]
            counts[b["days"]]+=1
            i=counts[b["days"]]
            if i>4:
                raise Invalid("Concurrent practical sections exceed registered resources")
            _times(d,ref,b,True)
            choices=[option("base",ref,f"lab-{i}",f"TA-{i}",maximum),
                     option("next",ref,f"lab-{i}",f"TA-{i%4+1}",maximum)]
            unit=section(ref,cid,choices,component="EXTRA",intensity=4)
        else:
            add_teacher("T-"+ref,cid)
            add_room("R-"+ref,maximum)
            for item in rows:
                _times(d,ref,item,True)
            unit=section(ref,cid,[option("base",ref,"R-"+ref,"T-"+ref,maximum)],
                         intensity=4 if cid=="COMP 140" else 3)
            if cid=="COMP 140":
                if not r.get("cohort") or r.get("reserved") is None:
                    raise Invalid("Missing reserve")
                unit["reserves"]={"FA26":r["reserved"]}
            if cid=="CMOR 420":
                if set(r["cross_list"])!={"13099"} or r["group_max"]!=40:
                    raise Invalid("Unverified joint ceiling")
                unit["occupied"]=spec["outside_520"]
                d["seat_pools"].append(dict(id=r["group_id"],sections=[ref],capacity=r["group_max"],
                                           source="Rice fall 2026 cross-list maximum"))
        _item(d,unit,source)
    first=linked[sorted(linked)[0]][0]
    add_teacher("T-common","CMOR 220")
    add_room("R-common",153)
    _times(d,"common",first,True)
    _item(d,section("220-common","CMOR 220",[option("base","common","R-common","T-common",153)]),
          dict(refs=sorted(linked),shared_lecture_assumed=True,url=first["source"]))
    d["seat_pools"].append(dict(id=first["group_id"],sections=sorted(linked),capacity=first["group_max"],
                               source="Rice fall 2026 group maximum, extra meetings only"))
    for j,(degree,year,size,items) in enumerate(paths):
        g=_degree(degree)
        links={cid:[[t["table"],r[0]] for t in g["tables"] for r in t["rows"] if cid in r[3]] for cid in items}
        if not all(links.values()):
            raise Invalid("Course not linked to program evidence")
        d["provenance"]["degrees"][str(j)]=dict(url=g["url"],program_ids=g["program_ids"],
                 table_rows=links,year_assumed=year,simultaneous_demand_assumed=True)
        n=ceil(size*spec["demand_pct"]/100)
        enrolled=n*spec["matriculant_pct"]//100 if "COMP 140" in items else 0
        points=sum(units[c] for c in items)
        for i in range(n):
            d["students"].append(person(f"R{j}-{i:04}",items,year=str(year),majors=[degree],
                disciplines=["Engineering"],campus="Houston",tags=["FA26"] if i<enrolled else [],
                min_credits=points,max_credits=points))
    return _release(d)


def generate(key,scenario="base"):
    if key not in SCHOOLS:
        raise Invalid("Unknown public adapter")
    return _gt(scenario) if key=="gatech.edu" else _rice(scenario)
