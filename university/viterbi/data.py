"""Conditional translation of the named USC ISE curriculum rows to one shared instance."""
from __future__ import annotations

from collections import defaultdict
from itertools import combinations
from functools import lru_cache

from ..campus.fixtures import course,building,staff,person,system,slot,section,option
from ..campus.schema import validate
from ..catalogs.pathways.viterbi26 import records
from ..policies import load_profiles,usc_dialogs,usc
from .grid import DESIGN

MATH=("MATH 226","MATH 229")
COMPONENT={"Lecture":"LEC","Lecture/Lab":"COMBINED","Lab":"LAB","Discussion":"DIS"}


def minute(t):
    h,m=map(int,t.split(":"))
    return 60*h+m


@lru_cache(maxsize=1)
def evidence():
    chart,=[x for x in records.term_options(DESIGN["year"]) if x["path_id"]==DESIGN["path"]]
    if (chart["season"]!="fall" or [q["codes"] for q in chart["items"]]!=[
        ["ISE 315L"],["ISE 370L"],["ISE 382"],list(MATH),[]] or
        [q["units"] for q in chart["items"]]!=["4","4","4","4","2"] or chart["items"][-1]["slot"]!="optional"):
        raise ValueError("Named curriculum positions changed")
    panels=list(usc_dialogs.meetings("pressure"))
    lookup={r["section"]:r for r in panels}
    if (len(panels)!=len(lookup) or len(lookup)!=29 or set(q["course"] for q in panels)!=set(DESIGN["courses"])
        or any(r["session"]!="001" or not r["calendar_dates"] or r["identity_conflict"] or
               not r["section_max"] or r["intervals_in_section"]!=1 for r in panels)):
        raise ValueError("Check the original section panel")
    bundles={}
    for label in MATH:
        groups={}
        key=None
        for r in panels:
            if r["course"]!=label:
                continue
            if r["component"]=="Lecture":
                key=r["section"]
                groups[key]=[]
            elif r["component"]=="Discussion" and key is not None:
                groups[key].append(r["section"])
            else:
                raise ValueError("Unexpected printed order")
        for s,partners in groups.items():
            if len(partners)!=2 or lookup[s]["section_max"]!=sum(lookup[k]["section_max"] for k in partners):
                raise ValueError("Printed adjacency does not reconcile, manually review")
        bundles[label]=groups
    profile=load_profiles()[DESIGN["school_id"]]
    if any((r["first"],r["last"])!=(profile["calendar"]["first"],profile["calendar"]["last"]) for r in panels):
        raise ValueError("Term windows differ")
    return chart,lookup,bundles,profile


def alternatives(r,profile):
    original=(r["days"],r["start"],r["end"])
    choices=[original]
    if (r["course"] in MATH and r["component"]=="Lecture") or r["section"] in ("31628","31683"):
        a,b,c=original
        legal={(x["days"],x["start"],x["end"]) for x in profile["templates"]
               if x["days"]==a and minute(x["end"])-minute(x["start"])==minute(c)-minute(b)}
        if original not in legal or len(legal)!=(10 if a=="MWF" else 5):
            raise ValueError("Calendar templates changed")
        choices.extend(sorted(legal-{original}))
    return choices


def room_book(data):
    """Anonymous capacity lanes based on the published schedule only. No adaptive inflation."""
    public=sorted((x for x in usc.rooms("UPC") if x["building"]=="THH"),key=lambda x:(x["capacity"],x["room"]))
    lanes=[]
    owners={}
    def add(group,rows):
        need=max(r["section_max"] for r in rows)
        seat=next(x for x in public if x["capacity"]>=need)
        public.remove(seat)
        item=dict(room="THH-"+seat["room"],capacity=seat["capacity"],group=group,meetings=list(rows))
        lanes.append(item)
        return item
    for code in DESIGN["courses"]:
        if code not in MATH:
            add(code,[r for r in data.values() if r["course"]==code])
    def overlap(x,y):
        return (x["start"]<y["end"] and y["start"]<x["end"]
            and not set(x["calendar_dates"]).isdisjoint(y["calendar_dates"]))
    for group in ("Lecture","Discussion"):
        requests=sorted((r for r in data.values() if r["course"] in MATH and r["component"]==group),
                        key=lambda r:(-r["section_max"],r["section"]))
        for r in requests:
            loc=next((x for x in lanes if x["group"]==group and x["capacity"]>=r["section_max"]
                      and not any(overlap(a,r) for a in x["meetings"])),None)
            if loc:
                loc["meetings"].append(r)
            else:
                add(group,[r])
    faculty=[]
    rooms=[]
    for j,item in enumerate(lanes):
        assignments=item["meetings"]
        if any(overlap(a,b) for a,b in combinations(assignments,2)):
            raise ValueError("Initial room or staff collision")
        rid=item["room"]
        tid=f"Role-{j+1:02d}"
        qualifications=sorted({r["course"]+":"+COMPONENT[r["component"]] for r in assignments})
        load=sum((minute(r["end"])-minute(r["start"]))*len(r["calendar_dates"]) for r in assignments)
        faculty.append(staff(tid,qualifications,max_minutes=load))
        # Per-room locations in the transition matrix are conditional zones, not actual buildings.
        rooms.append(building(rid,item["capacity"],building=rid,campus="UPC"))
        for r in assignments:
            owners[r["section"]]=rid,tid
    if set(data)!=set(owners):
        raise ValueError("A section lacks a resource pair")
    return owners,faculty,rooms


def students(case,bundles):
    others=DESIGN["background"][case["background"]]
    for i in range(case["cohort"]):
        p=person(f"ISE-{i+1:03}",["ISE 315","ISE 370","ISE 382",MATH[0]],year="3",
                 majors=["Industrial and Systems Engineering (BS)"],disciplines=["Engineering"],
                 campus="UPC",min_credits=16,max_credits=16)
        p["requests"][-1].update(courses=list(MATH),primary=[MATH[0]])
        p["atomic_requests"]=[dict(id="ISE-named",requests=[r["id"] for r in p["requests"]],
                                   source="Conditional all-or-none service of four named positions")]
        yield p
    def other(k,label,locked):
        p=person(k,[label],majors=["Other requests"],disciplines=["Unspecified"],campus="UPC",
                 min_credits=4,max_credits=4,protected=True,locked_sections=locked)
        p.pop("year")
        return p
    for code in MATH:
        for lecture,ds in bundles[code].items():
            for dis in ds:
                for j in range(others["math_per_discussion"]):
                    yield other(f"B-{dis}-{j+1:02}",code,[lecture,dis])
    for j in range(others["ise382"]):
        yield other(f"B-ISE-{j+1:02}","ISE 382",["31628","31629"])


def build(case):
    chart,data,bundles,profile=evidence()
    d=system("clock",case["N"])
    owners,faculty,rooms=room_book(data)
    d.update(school_id=DESIGN["school_id"],term=DESIGN["term"],evidence_type=DESIGN["evidence_type"],
             scenario_id=case["scenario_id"],calendar=profile["calendar"],patterns={},teachers=faculty,
             rooms=rooms,students=list(students(case,bundles)),published={},
             travel={x["id"]:{y["id"]:case["gap"] for y in rooms if x!=y} for x in rooms},
             scope_notes=dict(path=chart["path_id"],url=chart["source"],unassessed_optional_units=2,
                enrollment="Hypothetical approval and adjacent pairing, no account of all USC demand",
                contact="Only as listed. General minimum versus holidays or approved exception unresolved",
                resources="Synthetic posts and room access. Per-room zones for travel sensitivity only."))
    if len(d["students"])!=case["N"]:
        raise ValueError("Missing student")
    for label in DESIGN["courses"]:
        components=list(dict.fromkeys(COMPONENT[r["component"]] for r in data.values() if r["course"]==label))
        conf={}
        if label in MATH:
            conf["registration_sets"]=[dict(id=a+"-"+b,sections=[a,b],source="Conditional printed adjacency only")
                 for a,pair in bundles[label].items() for b in pair]
        if label=="ISE 382":
            conf["aliases"]=["TAC 383"]
        d["courses"].append(course(label,components=components,credits=4,**conf))
    for sid,r in data.items():
        opts=[]
        rid,tid=owners[sid]
        for i,(days,start,end) in enumerate(alternatives(r,profile)):
            tag=days+"-"+start.replace(":","")+"-"+end.replace(":","")
            d["patterns"][tag]=[slot(days,start,end)]
            opts.append(option("listed" if not i else tag,tag,rid,tid,r["section_max"]))
        d["sections"].append(section(sid,r["course"],opts,COMPONENT[r["component"]],required=True,
                     intensity=3))
        d["published"][sid]="listed"
    validate(d)
    return d
