"""A common artificial undergraduate allocation network instantiated on each policy calendar."""
from __future__ import annotations
from copy import deepcopy
from datetime import date,timedelta
from functools import lru_cache
from ..policies import load_profiles
from ..pathways import grouped_directory
from ..inventory import data
from ..campus.protocol import digest,SPEC
from ..campus.schema import validate
from ..campus.fixtures import system,staff,course,person,section,option,slot,building
from .registry import DESIGN,variant


@lru_cache(maxsize=1)
def _profiles():
    return load_profiles()


@lru_cache(maxsize=1)
def _totals():
    return {r["school_id"]:r for r in data("census/institutions.json")}


def _time(t):
    return int(t[:2])*60+int(t[-2:])


def _pool(profile):
    official={(v["days"],v["start"],v["end"]):v for v in profile["templates"]}
    result=[]
    seen=set()
    for i,(days,start,end) in enumerate(DESIGN["anchors"]):
        def distance(row):
            d,a,b=row
            return (len(set(days)^set(d)),abs(_time(start)-_time(a))+abs(_time(end)-_time(b)),a,b,d)
        usable=set(official)-seen
        if usable:
            key=min(usable,key=distance)
            choice=official[key]
            seen.add(key)
            result.append(dict(key=f"P{i}",days=key[0],start=key[1],end=key[2],
                               origin=choice["status"],source=choice.get("source")))
        else:
            result.append(dict(key=f"P{i}",days=days,start=start,end=end,origin="assumed",source=None))
    return result


def calendar_for(key):
    p=_profiles()[key]
    cal=deepcopy(p["calendar"])
    inferred=cal.get("last") is None
    if inferred:
        cal["last"]=(date.fromisoformat(cal["first"])+timedelta(days=67)).isoformat()
    return cal,inferred


def generate(key):
    source=_profiles()[key]
    stats=_totals()[key]
    labels=sorted(grouped_directory(key),key=lambda p:digest([key,p["program_id"],"policy-grid-v1"]))
    ug=stats["undergraduates"]
    size=16 if ug<10000 else 24 if ug<25000 else 32
    n=size*4
    d=system("unused",n)
    cal,assumed_end=calendar_for(key)
    pool=_pool(source)
    standard={t["key"]:[slot(t["days"],t["start"],t["end"])] for t in pool}
    weeks=((date.fromisoformat(cal["last"])-date.fromisoformat(cal["first"])).days+1)//7
    min_contact=40*max(weeks-1,1)
    d.update(school_id=key,calendar=cal,patterns=standard,published={},
             provenance=dict(study=DESIGN["id"],calendar_system=source["system"],calendar_version=source["version"],
                             end_assumed=assumed_end,templates=pool,split=variant(key),
                             ipeds_undergraduates=ug,ipeds_year=stats["enrollment_year"],
                             cohort_size=size,program_label_ids=[v["program_ids"] for v in labels[:4]],
                             program_scope="Four labels only. No actual curricula or majors inferred.",
                             synthetic=["availability","travel","demand","teachers","rooms","capacities",
                                        "eligibility","credits","load","protected_seats","course_structure"]))
    d["travel"]={"Commons":{"West":10,"East":15},"West":{"Commons":10,"East":18},
                 "East":{"Commons":15,"West":18}}
    d["rooms"]=[building("Hall",n+4,"Commons","Main",["step_free"]),
                building("Forum",n+4,"West","Main",["step_free"]),
                building("StudioW",2*size+4,"West","Main",["step_free"]),
                building("StudioE",2*size+4,"East","Annex",["step_free"])]
    for j in range(2):
        site="West" if not j else "East"
        d["rooms"].extend([building(f"Class{j}",size+2,site,"Main" if not j else "Annex",["step_free"]),
                           building(f"Lab{j}",size+2,site,"Main" if not j else "Annex",["step_free","lab"])])
    d["rooms"].append(building("Flex",size+2,"Commons","Main",["step_free","lab"]))
    def teacher(k,auth,avoid=()):
        return staff(k,auth,max_minutes=weeks*650,max_daily=300,max_weekly=650,max_sections=4,
                     preferences=dict(avoid_days=list(avoid)),
                     available=[slot("MTWRFSU","06:00","23:59")])
    d["teachers"]=[teacher("C",["Core"],"F"),teacher("E0",["Option0","Core"],"M"),
                   teacher("E1",["Option1","Core"],"F"),
                   teacher("Sub",["Core","Option0","Option1"],"T")]
    d["courses"]=[course("Core",aliases=["Gen"],min_sections=1,contact_minutes={"LEC":min_contact}),
                  *[course("Option"+str(i),contact_minutes={"LEC":min_contact}) for i in range(2)]]
    def add(s,primary="a"):
        d["sections"].append(s)
        if primary:
            d["published"][s["id"]]=primary
    add(section("Core-A","Core",[option("a","P0","Hall","C",n+2),
                option("b","P4","Forum","Sub",n+2)],intensity=4,occupied=2))
    add(section("Core-B","Core",[option("a","P7","Flex","E0",8)],intensity=4),None)
    for j in range(2):
        room="StudioW" if j==0 else "StudioE"
        add(section(f"Elect-{j}",f"Option{j}",[
            option("a","P1",room,f"E{j}",2*size+4),
            option("b","P5","Forum","Sub",2*size+4)],intensity=3))
    for g in range(4):
        cid=f"Track{g}"
        pair=g%2
        d["courses"].append(course(cid,components=["LEC","LAB"],credits=4,
                                prerequisites=["Foundation"] if g else [],
                                contact_minutes={"LEC":min_contact,"LAB":min_contact}))
        d["teachers"].extend([teacher("F"+str(g),[cid,f"Track{(g+1)%4}:LEC"],"R"),
                               teacher("B"+str(g),[cid+":LAB",f"Track{(g+1)%4}:LAB"],"F")])
        add(section(f"L{g}",cid,[option("a",f"P{2 if g<2 else 4}",f"Class{pair}",f"F{g}",size+1),
                                 option("b",f"P{4 if g<2 else 6}",f"Class{1-pair}",f"F{(g-1)%4}",size+1)],
                    intensity=5,link=cid,reserves={"priority":2}))
        add(section(f"B{g}",cid,[option("a",f"P{3 if g<2 else 5}",f"Lab{pair}",f"B{g}",size+1),
                                option("b",f"P{5 if g<2 else 7}","Flex",f"B{(g-1)%4}",size+1)],
                    component="LAB",intensity=4,features=["lab"],link=cid))
        major=labels[g%len(labels)]
        for j in range(size):
            primary=(pair+(j>=size//2))%2
            names=[major["name"]]
            if j<2:
                other=labels[(g+1)%len(labels)]["name"]
                if other not in names:names.append(other)
            student=person(f"G{g}-{j:03d}",["Core" if g%2==0 else "Gen",cid,f"Option{primary}"],
                           majors=names,disciplines=[f"Design stream {g+1}"],year=str(g+1),graduating=g==3,
                           tags=["priority"] if j<2 else [],completed=["Foundation"] if g else [],
                           campus="Main" if not pair else "Annex",min_credits=10,max_credits=10,
                           preferences=dict(pace="compact" if primary==0 else "spread"),
                           features=["step_free"] if j<2 else [])
            student["requests"][-1].update(courses=[f"Option{primary}",f"Option{1-primary}"],mandatory=False)
            d["students"].append(student)
    validate(d)
    return d
