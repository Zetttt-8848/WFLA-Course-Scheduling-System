"""Register a resource incident against one verified normal-term timetable."""
from __future__ import annotations
from collections import defaultdict
from copy import deepcopy
from math import ceil
from .audit import audit
from .protocol import cohort,digest,SPEC
from .schema import Invalid,validate,day


def _ordered(keys,category,doc,seed):
    return sorted(set(keys),key=lambda k:digest([seed,doc["school_id"],doc["term"],category,k]))


def _open(doc,plan):
    sections={s["id"]:s for s in doc["sections"]}
    return {sid:next(o for o in sections[sid]["options"] if o["id"]==oid)
            for sid,oid in plan["open"].items()}


def _surge(doc,n,seed):
    """Only fictional request ledgers may be expanded without an explicit new roster."""
    if doc["evidence_type"] not in ("synthetic","public_simulation"):
        raise Invalid("A real demand surge requires the explicit new roster")
    people=cohort(doc)[0]
    aliases={key:c["id"] for c in doc["courses"] for key in (c["id"],*c.get("aliases",[]))}
    candidates=defaultdict(list)
    for uid,p in people.items():
        if p.get("incomplete"):
            continue
        for r in p.get("requests",[]):
            if r.get("mandatory",True) and len(r["courses"])==1:
                candidates[aliases[r["courses"][0]]].append(uid)
    if not candidates:
        return [],None
    code=min(candidates,key=lambda k:(-len(candidates[k]),k))
    order=_ordered(candidates[code],"surge",doc,seed)
    extra=[]
    for i in range(n):
        # Resample the whole request basket to preserve co-requisites, credits and major.
        p=deepcopy(people[order[i%len(order)]])
        p["id"]=f"surge-{seed}-{i:06d}"
        p.pop("locked_sections",None)
        extra.append(p)
    return extra,code


def design(doc,plan,event,level="light",*,seed=None,cutoff=None):
    """Nested deterministic shocks. Target selection never consults recovery performance."""
    original=audit(doc,plan)
    if not original["valid"]:
        raise Invalid("Cannot disturb a timetable with hard violations")
    if doc["evidence_type"] not in ("synthetic","public_simulation"):
        raise Invalid("Generated shocks are simulations only. Register the actual incident instead.")
    if seed is None:
        seed=SPEC["seeds"]["development"]
    if event==SPEC["extreme"]["id"]:
        level="extreme"
    elif event not in SPEC["events"] or level not in SPEC["levels"]:
        raise Invalid("Unknown preregistered shock")
    cutoff=cutoff or doc["calendar"]["first"]
    if not doc["calendar"]["first"]<=day(cutoff)<=doc["calendar"]["last"]:
        raise Invalid("Event must be inside the term")
    active={s:o for s,o in _open(doc,plan).items() if any(x[0]>=cutoff for x in original["events"][s])}
    sections={s["id"]:s for s in doc["sections"]}
    rooms={r["id"]:r for r in doc["rooms"]}
    selected=SPEC["levels"].get(level,{})
    def sample(keys,category):
        order=_ordered(keys,category,doc,seed)
        return order[:ceil(len(order)*selected["targeted_share"])]
    effect=dict(event=event,level=level,seed=seed,cutoff=cutoff,teachers=[],rooms=[],buildings=[],
                sections=[],minutes=0,new_students=[],target_course=None,
                input_hash=digest(doc),original_hash=digest(plan),basis="registered assumed intensity")
    if level=="extreme":
        effect["buildings"]=sorted({r["building"] for r in doc["rooms"]})
        return effect
    combined=event=="compound"
    if combined or event=="instructor_absence":
        effect["teachers"]=sample([t for o in active.values() for t in o["teachers"]],"teacher")
    if combined or event=="lab_closure":
        labs=[o["room"] for s,o in active.items() if sections[s]["component"]=="LAB" or
              "lab" in sections[s].get("features",[]) or "lab" in rooms[o["room"]]["features"]]
        effect["rooms"]=sample(labs,"lab")
    if event=="building_closure" or combined:
        effect["buildings"]=sample([rooms[o["room"]]["building"] for o in active.values()],"building")
    if event=="section_cancelled" or combined:
        effect["sections"]=sample(active,"class")
    if event=="demand_surge" or combined:
        n=ceil(original["N"]*selected["new_share"])
        effect["new_students"],effect["target_course"]=_surge(doc,n,seed)
    if event=="travel_delay" or combined:
        effect["minutes"]=selected["delay_minutes"]
    return effect


def apply(doc,plan,event):
    if event["input_hash"]!=digest(doc) or event["original_hash"]!=digest(plan):
        raise Invalid("Event does not refer to these frozen records")
    if not doc["calendar"]["first"]<=day(event["cutoff"])<=doc["calendar"]["last"]:
        raise Invalid("Invalid event date")
    if event["event"] not in [*SPEC["events"],SPEC["extreme"]["id"]]:
        raise Invalid("Unknown event type")
    extreme=event["event"]==SPEC["extreme"]["id"]
    if event["level"] not in (["extreme"] if extreme else SPEC["levels"]):
        raise Invalid("Invalid event severity")
    old=audit(doc,plan)
    if not old["valid"]:
        raise Invalid("Original timetable is not valid")
    after=deepcopy(doc)
    if event["cutoff"]>doc["calendar"]["first"]:
        from .horizon import remaining_term
        after=remaining_term(doc,plan,event["cutoff"],old)
    after["scenario_id"]=event["event"] if extreme else event["event"]+"."+event["level"]
    after["incident"]=dict(date=event["cutoff"],event_hash=digest(event),prior_plan=digest(plan))
    span=dict(first=event["cutoff"],last=doc["calendar"]["last"],
              days="MTWRFSU",start="00:00",end="24:00")
    for key in ("rooms","teachers","sections","buildings"):
        ids={row["id"] for row in after[key]} if key!="buildings" else {r["building"] for r in after["rooms"]}
        if not set(event[key])<=ids:
            raise Invalid("Unrecognized incident resource in "+key)
    for t in after["teachers"]:
        if t["id"] in event["teachers"]:
            t.setdefault("unavailable",[]).append(span)
    for r in after["rooms"]:
        if r["id"] in event["rooms"] or r["building"] in event["buildings"]:
            r.setdefault("unavailable",[]).append(span)
    for s in after["sections"]:
        if s["id"] in event["sections"]:
            if s.get("history_finished"):
                raise Invalid("An already delivered class cannot be cancelled")
            # Preserve mandatory openings, outside seats and explicit locks, even if inconsistent.
            s["cancelled"]=True
    if type(event["minutes"]) is not int or not 0<=event["minutes"]<=1440:
        raise Invalid("Travel deterioration must not reduce travel")
    if event["minutes"]:
        for start,ends in after["travel"].items():
            for finish in ends:
                if start!=finish:
                    ends[finish]+=event["minutes"]
    roster=event["new_students"]
    if roster:
        ids={u["id"] for u in doc["students"]}
        for p in roster:
            if p["id"] in ids or "no_demand_reason" in p or "continued_sections" in p:
                raise Invalid("Additional demand must contain new distinct demanders")
            ids.add(p["id"])
        after["students"].extend(deepcopy(roster))
        if after["population"].get("enrolled_count") is not None:
            after["population"]["enrolled_count"]+=len(roster)
    validate(after)
    return after


def impact(doc,plan,event):
    """Freeze victims by replaying all incumbent allocations, before considering any repairs."""
    changed=apply(doc,plan,event)
    before=audit(doc,plan)
    baseline=deepcopy(plan)
    baseline["input_hash"]=digest(changed)
    entrants={p["id"] for p in event["new_students"]}
    for u in entrants:
        baseline["assignments"][u]={}
    raw=audit(changed,baseline)
    if "outcomes" not in raw:
        raise Invalid("Incident replay failed to resolve the original roster")
    old_good={uid for uid,item in before["outcomes"].items() if item["complete"]}
    victims={uid for uid in old_good if not raw["outcomes"][uid]["complete"]}
    displaced=set()
    impacted_staff=set(event["teachers"])
    for e in raw["errors"]:
        displaced.update(e.get("sections",[]))
        if e["code"] in ("student_travel","student_overlap"):
            displaced.update(e["detail"][1:])
        if e["code"].startswith("teacher_"):
            impacted_staff.add(e["entity"])
    opened=_open(doc,plan)
    impacted_staff.update(t for key in displaced if key in opened for t in opened[key]["teachers"])
    touched={uid for uid,p in before["outcomes"].items() if displaced.intersection(p["sections"])}
    touched.update(u for u,v in raw["outcomes"].items() if "hard_violation" in v["reasons"])
    return dict(changed=changed,before=before,baseline=baseline,diagnostic=raw,entrants=entrants,
                affected=victims,intact=old_good-victims,touched=touched,staff=impacted_staff,
                displaced=displaced)


def quarantine(changed,base,diagnostic):
    """Withdraw unsafe placements. Never offer a closed room or absent instructor as a solution."""
    p=deepcopy(base)
    issues=diagnostic
    for _ in range(len(changed["sections"])+2):
        if issues.get("valid"):
            break
        previous=digest(p)
        broken=set()
        excluded=defaultdict(set)
        withdraw=set()
        for err in issues["errors"]:
            broken.update(err.get("sections",[]))
            if err["code"] in ("student_travel","student_overlap"):
                excluded[err["entity"]].add(err["detail"][-1])
            if err["code"] in {"corequisite","exclusion","student_unavailable","credit_overload"}:
                withdraw.add(err["entity"])
        for sec in broken:
            p["open"].pop(sec,None)
        for uid,requests in p["assignments"].items():
            for key,entries in list(requests.items()):
                keep=[x for x in entries if not set(x["sections"]) & (broken|excluded.get(uid,set()))]
                if keep:
                    requests[key]=keep
                else:
                    requests.pop(key)
            if uid in withdraw:
                p["assignments"][uid]={}
        if digest(p)==previous:
            break
        issues=audit(changed,p)
    return p,issues
