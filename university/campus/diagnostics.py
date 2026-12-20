"""Necessary conditions from raw inputs. No solver result is treated as an upper bound."""
from collections import Counter, defaultdict
from .protocol import cohort
from .schema import validate


def seat_cuts(doc):
    """If a fixed set must all attend C, each needs a distinct seat per component.

    Relax ALL overlaps, qualifications, effective dates, linked combinations,
    reserves and competition from optional requests. Count the largest advertised
    option of each authorized section once. This can overstate capacity only.
    """
    validate(doc)
    students=cohort(doc)[0]
    n=len(students)
    target=(95*n+99)//100
    courses={c["id"]:c for c in doc["courses"]}
    aliases={x:key for key,c in courses.items() for x in (key,*c.get("aliases",[]))}
    required=Counter()
    for p in students.values():
        forced=set()
        for req in p.get("requests",[]):
            options={aliases[c] for c in req["courses"]}
            if req.get("count",1)>=len(options):
                forced.update(options)
        required.update(forced)
    supply=defaultdict(dict)
    for s in doc["sections"]:
        if s.get("status","scheduled") not in ("scheduled","async") or s.get("cancelled"):
            continue
        candidates=[o["capacity"]-s.get("occupied",0) for o in s["options"]
                    if s.get("locked") in (None,o["id"])]
        supply[s["course"],s["component"]][s["id"]]=max([0,*candidates])
    rows=[]
    for cid,need in sorted(required.items()):
        for component in courses[cid]["components"]:
            rooms=supply[cid,component]
            upper=sum(rooms.values())
            limit=n-max(0,need-upper)
            rows.append(dict(course=cid,component=component,forced_people=need,
                             authorized_capacity_upper=upper,by_section=rooms,K_upper=limit,
                             shortfall_to_target=max(0,target-limit)))
    rows.sort(key=lambda r:(r["K_upper"],r["course"],r["component"]))
    best=rows[0]["K_upper"] if rows else n
    return dict(N=n,target=target,K_upper=best,proved_below=best<target if n else None,
                additional_seats_lower_bound=max(0,target-best),cuts=rows)
