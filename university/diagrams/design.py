"""Freeze the entire synthetic grid. Do not classify these runs as academic terms."""
from pathlib import Path

from ..campus.fixtures import system,person,course,building,staff,section,option,slot
from ..campus.protocol import digest,freeze
from ..campus.runner import read
from ..campus.schema import validate

HERE=Path(__file__).resolve().parent
SPEC=read(HERE/"design.json")


def build(case):
    """One section per course and lane; room and faculty travel together down each lane.

    In a shift experiment, even and odd modules of each successive pair can
    also swap slots, but the two cannot use one slot simultaneously. In
    each track students have distinct registration records but identical
    demands. Cohort labels never grant extra resources.
    """
    n=case["N"]
    lanes=case["sections"]
    keys=[f"Q{i+1:02d}" for i in range(case["modules"])]
    hours=3 if len(keys)<=6 else 2 if len(keys)<=8 else 1
    width=(n+lanes-1)//lanes
    d=system("stress",n)
    d["scenario_id"]="diagram-"+case["id"]
    d["patterns"]={}
    for i,k in enumerate(keys):
        start=(8,10,13,15)[i//5]
        d["patterns"][k]=[slot("MTWRF"[i%5],f"{start:02}:00",f"{start:02}:50")]
        d["courses"].append(course(k,credits=hours))
    for j in range(lanes):
        room="Room"+str(j+1)
        teacher="T"+str(j+1)
        d["rooms"].append(building(room,width))
        d["teachers"].append(staff(teacher,keys,max_minutes=100*len(keys)))
        for i,k in enumerate(keys):
            seats=case["limit"] if i==0 else n
            limit=seats//lanes+int(j<seats%lanes)
            placements=[option("usual",k,room,teacher,limit)]
            if case["shift"]:
                placements.append(option("swap",keys[i^1],room,teacher,limit))
            d["sections"].append(section(k+"-"+str(j+1),k,placements,
                                         intensity=4 if i%3==0 else 2,required=True))
    for i in range(n):
        label="Track-"+str(i%case["tracks"]+1)
        d["students"].append(person(f"U{i+1:05d}",keys,majors=[label],
            disciplines=["Shared"],year=str(i%case["tracks"]+1),
            min_credits=hours*len(keys),max_credits=hours*len(keys)))
    return d


def bound(doc):
    """A cut in the compulsory course shared by every single student."""
    root=doc["courses"][0]["id"]
    if not all(any(r["courses"]==[root] and r.get("mandatory",True)
                   for r in p["requests"]) for p in doc["students"]):
        raise ValueError("Cannot use a compulsory course cut on this instance")
    return min(len(doc["students"]),sum(max(o["capacity"] for o in s["options"])
                                         for s in doc["sections"] if s["course"]==root))


def identity(case,doc):
    validate(doc)
    result=freeze(doc,variant=SPEC["variant"])
    if (result["seed"]!=SPEC["seed"] or result["limits"]!=SPEC["limits"] or result["N"]!=case["N"]
            or bound(doc)!=case["limit"]):
        raise ValueError("Frozen conditions differ")
    return {k:result[k] for k in ("school_id","term","scenario_id","N","input_hash","demand_hash")}


def progress_rows():
    for case in SPEC["cases"]:
        for name in SPEC["methods"]:
            yield dict(school_id="stress.example",term="2026-fall",scenario_id="diagram-"+case["id"],
                       run_id=SPEC["id"]+"-register-"+name,evidence_type="synthetic",N=case["N"],
                       coverage=dict(**case,method=name,study=digest(SPEC)),
                       status="registered",blocker="computational_stress_only",
                       artifact_path="university/diagrams/design.json")
