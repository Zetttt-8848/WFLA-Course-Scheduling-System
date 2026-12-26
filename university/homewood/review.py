"""Preserve the first frozen sample and vary the uncertain CS keys and room inventory separately."""
from collections import Counter
from copy import deepcopy

from ..campus.protocol import digest
from ..campus.runner import read
from ..policies import hopkins_links,hopkins_map
from .experiment import ARCHIVE,validate
from .observation import BASE,STUDY,pool,observed

VERSION=read(BASE/"adjusted.json")


def verify_sources():
    archive=read(ARCHIVE)
    validate(archive)
    links=hopkins_links.annotations()
    capacities=list(hopkins_map.capacity_checks())
    if (archive["report_hash"]!=VERSION["prior_report"] or digest(sorted(links.items()))!=VERSION["cls"]
            or digest(capacities)!=VERSION["place"]):
        raise ValueError("Review sources have changed")
    return links,{q["room_id"]:q for q in capacities if q["comparison"]=="different_values"}


def amendments(directory):
    from ..policies import hopkins
    hopkins_links.verify(list(hopkins.sections(directory)))
    rows,counts=observed(directory)
    links,_=verify_sources()
    changed={k:v for k,v in links.items() if v["review_fields"]}
    by_source={(r["course"],r["section"]):r for r in rows}
    held={k:v for k,v in changed.items() if k in by_source}
    cancel=[k for k,v in held.items() if v["explicit_cancel"]]
    if len(held)!=20 or len(cancel)!=1:
        raise ValueError("Different CS evidence")
    uncertain=dict(initial=counts,held=len(held),new_reason_counts=dict(Counter(
        reason for k,v in held.items() for reason in v["review_fields"])),canceled=len(cancel),
        unresolved=sum(not c["explicit_cancel"] for c in held.values()),
        displayed_limits_held=sum(by_source[k]["section_max"] for k in held))
    categories={}
    for demand in VERSION["demand"]:
        kept=[]
        for key,row in by_source.items():
            if key in cancel or (demand=="cleared" and key in held):
                continue
            entry=deepcopy(row)
            if key in held and held[key]["co_listed"]:
                entry["co_listed"]=tuple(sorted(held[key]["co_listed"]))
            kept.append(entry)
        categories[demand]=kept
    return categories,uncertain


def panels():
    _,differences=verify_sources()
    base=pool("registrar_buildings")
    if not differences.keys()<={r["room_id"] for r in base} or len(differences)!=5:
        raise ValueError("Different historical comparisons")
    for supply in VERSION["capacity"]:
        options=[]
        for r in base:
            part=differences.get(r["room_id"])
            if part and supply=="quarantine":
                continue
            limit=min(r["capacity"],part["older_capacity"]) if part and supply=="lower" else r["capacity"]
            options.append(dict(r,capacity=limit))
        for setting in VERSION["demand"]:
            for identity in STUDY["scenarios"]:
                for closed in [None,*sorted({r["building"] for r in options})]:
                    active=[r for r in options if r["building"]!=closed]
                    k="-".join(["homewood",setting,supply,identity,(closed or "normal").lower().replace(" ","_")])
                    yield dict(scenario_id=k,demand=setting,capacity=supply,identity=identity,closed=closed,
                               rooms=len(active),seats=sum(r["capacity"] for r in active),room_hash=digest(active)),active


def progress_rows():
    for panel,_ in panels():
        yield dict(school_id=STUDY["school_id"],term=STUDY["term"],scenario_id=panel["scenario_id"],
                run_id=VERSION["version"]+"-registered",evidence_type=STUDY["evidence_type"],status="registered",
                coverage=dict(**panel,protocol_hash=digest(VERSION)),blocker="only_conditional_venue_stress",
                artifact_path="university/homewood/adjusted.json")
