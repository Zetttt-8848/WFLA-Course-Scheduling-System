"""Verified normal-to-normal continuation. Never infer extra places from a substitution.

The per-request minima below are additional protections, not a replacement for
checking credit, requests, meetings, availability and shared capacity again.
"""
from collections import Counter,defaultdict
from .audit import audit
from .diagnostics import seat_cuts
from .protocol import cohort,digest
from .schema import Invalid


def guaranteed(doc,prior):
    """Number of already earned entries in *each* originally mandatory request."""
    return {uid:{r["id"]:len(prior["assignments"][uid].get(r["id"],[]))
                 for r in person.get("requests",[]) if r.get("mandatory",True)
                 and prior["assignments"][uid].get(r["id"])}
            for uid,person in cohort(doc)[0].items()}


def loss(doc,prior,later):
    """Direct comparison on raw request labels, separate from optimizer costs."""
    return [(uid,rid,old,len(later["assignments"][uid].get(rid,[])))
            for uid,requests in guaranteed(doc,prior).items() for rid,old in requests.items()
            if len(later["assignments"][uid].get(rid,[]))<old]


def limits(doc):
    """Two upper bounds. Course-seat deficits may add over units but NOT over students."""
    plain=seat_cuts(doc)
    cohort_ids=cohort(doc)[0]
    alias={code:c["id"] for c in doc["courses"] for code in [c["id"],*c.get("aliases",[])]}
    by=defaultdict(list)
    for r in plain["cuts"]:
        by[r["course"]].append((r["authorized_capacity_upper"],r["component"]))
    forced=Counter()
    total=0
    for p in cohort_ids.values():
        for r in p.get("requests",[]):
            if r.get("mandatory",True):
                n=r.get("count",1)
                total+=n
                if n==len(r["courses"]):
                    # Every chosen entry has exactly one physical canonical course.
                    forced.update(alias[k] for k in r["courses"])
    rows=[]
    for course,count in sorted(forced.items()):
        available,component=min(by[course])
        if count>available:
            rows.append(dict(course=course,component=component,must=count,optimistic_seats=available,
                             mandatory_deficit=count-available))
    return dict(N=plain["N"],K_upper=plain["K_upper"],mandatory=total,
                mandatory_upper=total-sum(r["mandatory_deficit"] for r in rows),
                graduating_upper=sum(bool(x.get("graduating")) for x in cohort_ids.values()),cuts=rows)


def inspect(doc,prior):
    before=audit(doc,prior)
    if not before["valid"]:
        raise Invalid("A verified normal-term baseline for this exact input is required")
    people=cohort(doc)[0]
    done={uid for uid,item in before["outcomes"].items() if item["complete"]}
    earned=guaranteed(doc,prior)
    upper=limits(doc)
    met=before["required_met"]
    k=before["K"]
    grads=sum(bool(people[u].get("graduating")) for u in done)
    if (upper["mandatory"]!=before["required"] or met!=sum(sum(f.values()) for f in earned.values())
            or k>upper["K_upper"] or met>upper["mandatory_upper"]):
        raise Invalid("Invalid continuation upper bound")
    fixed=(k==upper["K_upper"] and grads==upper["graduating_upper"] and met==upper["mandatory_upper"])
    # All higher-priority stages now attain upper bounds. Section edits and
    # package edits have lower bound zero. Zero edits fixes every variable of
    # the exported plan, leaving no tertiary trade available at these priorities.
    certificate=dict(**upper,prior_K=k,prior_mandatory=met,prior_graduating=grads,zero_edit_optimum=fixed,
                     prior_hash=digest(prior),required_floor_hash=digest(earned))
    return certificate,done,earned
