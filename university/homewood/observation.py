"""Keep every source key visible in the inventory, no assumption of actual registration."""
from collections import Counter
from pathlib import Path

from ..campus.protocol import digest
from ..campus.runner import read
from ..policies import hopkins,hopkins_rooms

BASE=Path(__file__).parent
STUDY=read(BASE/"fixed.json")
FIELDS=("course","section","term","level","location","method","section_max","review_fields","school","known_canceled")
INTERVAL=("component","start","end","calendar_dates","prior_place")


def project(data):
    rows=[]
    for r in sorted(data,key=lambda r:(r["course"],r["section"])):
        facts={k:r[k] for k in FIELDS}
        facts["intervals"]=[{k:v[k] for k in INTERVAL} for v in r["intervals"]]
        rows.append(facts)
    return rows


def select(data):
    seen=set()
    chosen=[]
    reasons=Counter()
    origin=Counter()
    campus=Counter()
    component=Counter()
    starts=0
    for r in data:
        k=(r["course"],r["section"])
        if k in seen or r["term"]!=STUDY["term"]:
            raise ValueError("Conflicting registration keys")
        seen.add(k)
        if r["review_fields"]:
            reasons[",".join(r["review_fields"])]+=1
            continue
        if r["location"]!="Homewood Campus":
            campus[r["location"]]+=1
            continue
        if (r["known_canceled"] or r["method"]!="In-person" or r["section_max"]<=0
                or not r["intervals"] or not all(x["calendar_dates"] for x in r["intervals"])):
            raise ValueError("Unexpected change in source coverage")
        chosen.append(r)
        starts+=sum(len(x["calendar_dates"]) for x in r["intervals"])
        origin[r["school"]]+=1
        component.update(x["component"] or "unknown" for x in r["intervals"])
    if len(seen)!=len(chosen)+sum(reasons.values())+sum(campus.values()):
        raise ValueError("Search keys were dropped")
    return chosen,dict(search_keys=len(data),held_for_review=dict(reasons),other_campuses=dict(campus),
        schools=dict(origin),source_components=dict(component),retained_keys=len(chosen),
        courses=len({r["course"] for r in chosen}),meeting_instances=starts,
        observed_demand=None,verified_physical_classes=None)


def observed(folder):
    data=project(hopkins.sections(folder,include_canceled=True))
    if digest(data)!=STUDY["class_fields_sha256"]:
        raise ValueError("New dates, keys, limits or screening results. Preserve a separate version.")
    return select(data)


def buildings():
    return {s.removesuffix(" Hall") for s in STUDY["building_labels"]}


def pool(name):
    if name not in STUDY["room_pools"]:
        raise ValueError("Unregistered pool")
    all_rooms=list(hopkins_rooms.rooms())
    if len({r["room_id"] for r in all_rooms})!=len(all_rooms) or digest(all_rooms)!=STUDY["room_fields_sha256"]:
        raise ValueError("Room directory has changed")
    screened=[r for r in all_rooms if not r["renovation_notice"]]
    if name=="registrar_buildings":
        screened=[r for r in screened if r["building"] in buildings()]
    return screened


def cases():
    for name in STUDY["room_pools"]:
        options=pool(name)
        for study in STUDY["scenarios"]:
            for closure in [None,*sorted({r["building"] for r in options})]:
                selected=[r for r in options if r["building"]!=closure]
                key="homewood-"+name+"-"+study+"-"+(closure or "normal").lower().replace(" ","_")
                yield dict(scenario_id=key,identity=study,pool=name,closed=closure,
                           room_hash=digest(selected),rooms=len(selected),seats=sum(r["capacity"] for r in selected)),selected


def progress_rows():
    for panel,_ in cases():
        yield dict(school_id=STUDY["school_id"],term=STUDY["term"],scenario_id=panel["scenario_id"],
                   run_id=STUDY["version"]+"-registered",evidence_type=STUDY["evidence_type"],
                   status="registered",coverage=dict(**panel,study_hash=digest(STUDY)),
                   blocker="capacity_stress_only_no_demand_or_room_authorization",
                   artifact_path="university/homewood/fixed.json")
