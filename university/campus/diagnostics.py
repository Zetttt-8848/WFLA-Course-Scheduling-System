"""Necessary conditions from raw inputs. No solver result is treated as an upper bound."""
from collections import Counter, defaultdict
from .protocol import cohort
from .schema import validate


def _eligibility_cut(neighbors,limits):
    """Find a Hall-deficient subset, then verify the deficit without solver state."""
    from ortools.graph.python import max_flow
    network=max_flow.SimpleMaxFlow()
    n=sum(neighbors.values())
    source,sink=0,1
    ids={sid:i for i,sid in enumerate(sorted(limits),2)}
    # Declare both terminals even for a course with no authorized section.
    network.add_arc_with_capacity(source,sink,0)
    for sid,j in ids.items():
        network.add_arc_with_capacity(j,sink,limits[sid])
    groups={}
    for j,group in enumerate(sorted(neighbors),len(ids)+2):
        groups[j]=group
        network.add_arc_with_capacity(source,j,neighbors[group])
        for sid in group:
            if sid in ids:
                network.add_arc_with_capacity(j,ids[sid],n+1)
    if network.solve(source,sink)!=network.OPTIMAL:
        raise ValueError("Could not verify enrollment cut")
    if network.optimal_flow()==n:
        return None
    left=set(network.get_source_side_min_cut())
    constrained=[group for j,group in groups.items() if j in left]
    population=sum(neighbors[a] for a in constrained)
    reachable={k:limits.get(k,0) for k in sorted({s for a in constrained for s in a})}
    deficit=population-sum(reachable.values())
    if deficit<=0 or n-deficit!=network.optimal_flow():
        raise ValueError("Invalid enrollment cut certificate")
    return population,reachable,[dict(sections=list(t),people=neighbors[t]) for t in constrained]


def _reachable(c,labels,tags,sections):
    """Optimistic allowed tuples. Ignore dates, rooms, capacity, reserves and other courses."""
    for row in c["registration_sets"]:
        if (not tags.issuperset(row.get("requires_tags",[])) or
            "any_tags" in row and tags.isdisjoint(row["any_tags"]) or
            not tags.isdisjoint(row.get("excludes_tags",[]))):
            continue
        names=set(labels).intersection(row.get("allowed_courses",labels))
        for sid in row["sections"]:
            sec=sections[sid]
            names.intersection_update(sec.get("allowed_courses",labels))
            if not tags.issuperset(sec.get("requires_tags",[])) or not tags.isdisjoint(sec.get("excludes_tags",[])):
                names.clear()
                break
        if names:
            yield from row["sections"]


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
    sections={s["id"]:s for s in doc["sections"]}
    demand=defaultdict(Counter)
    for p in students.values():
        forced=set()
        eligible=defaultdict(set)
        for req in p.get("requests",[]):
            options={aliases[c] for c in req["courses"]}
            if req.get("count",1)>=len(options):
                forced.update(options)
                for raw in req["courses"]:
                    if "registration_sets" in courses[aliases[raw]]:
                        eligible[aliases[raw]].add(raw)
        required.update(forced)
        for cid,labels in eligible.items():
            demand[cid][frozenset(labels),frozenset(p.get("tags",[]))]+=1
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
    for cid,profiles in sorted(demand.items()):
        reachable=defaultdict(Counter)
        for (names,tags),count in profiles.items():
            ids=set(_reachable(courses[cid],names,tags,sections))
            for kind in courses[cid]["components"]:
                choices=tuple(sorted(k for k in ids if sections[k]["component"]==kind))
                reachable[kind][choices]+=count
        for component,neighbors in reachable.items():
            cut=_eligibility_cut(neighbors,supply[cid,component])
            if cut is not None:
                need,details,proof=cut
                upper=sum(details.values())
                limit=n-need+upper
                rows.append(dict(course=cid,component=component,forced_people=need,
                                 authorized_capacity_upper=upper,by_section=details,K_upper=limit,
                                 shortfall_to_target=max(0,target-limit),registration_cut=proof))
    rows.sort(key=lambda r:(r["K_upper"],r["course"],r["component"]))
    best=rows[0]["K_upper"] if rows else n
    return dict(N=n,target=target,K_upper=best,proved_below=best<target if n else None,
                additional_seats_lower_bound=max(0,target-best),cuts=rows)
