"""Only the canceled component may change. Successive augmentations retain each occupied free slot."""
from __future__ import annotations

from collections import Counter,defaultdict,deque
from .econ_grid import DESIGN,evidence


def physical_cap(ccn,policy):
    section=evidence()[0][ccn]
    meeting,=section["meetings"]
    if meeting["room"]=="Internet/Online":
        return section["displayed"]["limit"]
    size=DESIGN["unresolved_rooms"].get(meeting["room"])
    if size is not None:
        return 0 if policy=="isolate" else min(size["maximum"],size["standard"],size["rtl"])
    return section["room_ceiling_p61"]


def choices(incident,ccn,policy):
    """Build edges from the same course package with exactly one changed element."""
    alternatives={}
    free={}
    expanded={}
    for i in sorted(incident.affected[ccn]):
        prior=incident.plan[i].split("+")
        idx=prior.index(ccn)
        links=[]
        for key in incident.choices[incident.rows[i][1]]:
            labels=key.split("+")
            if labels[idx]==ccn or any(p!=v for j,(p,v) in enumerate(zip(prior,labels,strict=True)) if j!=idx):
                continue
            choice=labels[idx]
            links.append(choice)
            free[choice]=incident.caps[choice]-incident.used[choice]
            expanded[choice]=physical_cap(choice,policy)-incident.used[choice]
        alternatives[i]=sorted(links)
    return alternatives,free,expanded


def saturate(links,cap,init=None):
    allocation=dict(init or {})
    occupied=defaultdict(set)
    for student,section in allocation.items():
        if section not in links[student]:
            raise ValueError("Invalid incoming edge")
        occupied[section].add(student)
    if any(not 0<=len(occupied[k])<=v for k,v in cap.items()):
        raise ValueError("Invalid base capacity")
    while True:
        todo=deque(i for i in links if i not in allocation)
        reached=set(todo)
        predecessor={}
        dest=None
        while todo:
            i=todo.popleft()
            for k in links[i]:
                if k in predecessor:
                    continue
                predecessor[k]=i
                if len(occupied[k])<cap[k]:
                    dest=k
                    break
                for j in sorted(occupied[k]):
                    if j not in reached:
                        reached.add(j)
                        todo.append(j)
            if dest is not None:
                break
        if dest is None:
            return allocation,sorted(reached)
        # Each interior room loses one student and gains one student.
        # Only the terminal room gains occupancy; no occupied room loses demand.
        while dest is not None:
            i=predecessor[dest]
            old=allocation.get(i)
            if old is not None:
                occupied[old].remove(i)
            allocation[i]=dest
            occupied[dest].add(i)
            dest=old


def two_pass(links,free,expanded):
    if set(free)!=set(expanded) or any(added<free[k] for k,added in expanded.items()):
        raise ValueError("An expanded allowance cannot invalidate an existing seat")
    normal,cut0=saturate(links,free)
    full,cut1=saturate(links,expanded,normal)
    # Keep the maximum no-increase assignment and a maximum with additional registration.
    return dict(base=[list(x) for x in sorted(normal.items())],base_cut=cut0,
                expanded=[list(x) for x in sorted(full.items())],expanded_cut=cut1)


def restrict(plan,free,goal):
    """Only remove paid registrations. The result never sacrifices a free unit."""
    target=min(max(goal,len(plan["base"])),len(plan["expanded"]))
    if target==len(plan["base"]):
        return plan["base"]
    required=target-len(plan["base"])
    used=Counter()
    out=[]
    for i,key in plan["expanded"]:
        if used[key]>=free[key]:
            if not required:
                continue
            required-=1
        used[key]+=1
        out.append([i,key])
    if required!=0 or len(out)!=target:
        raise ValueError("Paid slot reconstruction failed")
    return out
