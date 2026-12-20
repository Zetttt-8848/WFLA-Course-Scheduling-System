"""Independent replay of raw university inputs. Does not import optimizer code.

A physical section is the seat ledger. An alias only changes the student's
requested course label. Every exported option is expanded against the calendar.
"""
from collections import Counter, defaultdict, deque
from datetime import date, timedelta
from itertools import combinations
from .protocol import cohort, digest, freeze, group_counts
from .schema import validate, Invalid


def _minute(s):
    h, m = s.split(":")
    return 60*int(h)+int(m)


def _calendar(raw):
    first, last = (date.fromisoformat(raw[k]) for k in ("first","last"))
    labels = {x["date"]:x["follows"] for x in raw.get("overrides",[])}
    limits = {x["date"]:x for x in raw.get("windows",[])}
    result = {}
    while first <= last:
        key = first.isoformat()
        if not any(x["first"]<=key<=x["last"] for x in raw.get("breaks",[])):
            natural = "MTWRFSU"[first.weekday()]
            result[key]=(labels.get(key,natural),natural,limits.get(key,{}))
        first+=timedelta(days=1)
    return result


def _expand(pattern, calendar, teaching=True):
    for x in pattern:
        start,end=_minute(x["start"]),_minute(x["end"])
        for d,(label,natural,lim) in calendar.items():
            if "date" in x:
                if d!=x["date"]:
                    continue
            elif (not x.get("first","")<=d<=x.get("last","~")
                  or (label if teaching else natural) not in x["days"] or d in x.get("omit",[])):
                continue
            if teaching and lim and (x["start"]<lim["start"] or x["end"]>lim["end"]
                         or (lim.get("start_exclusive") and x["start"]==lim["start"])):
                continue
            yield d,start,end


def _available(p, times, calendar):
    if not times:
        return True
    for key in ("unavailable","available"):
        if key not in p:
            continue
        bydate=defaultdict(list)
        for d,a,b in _expand(p[key],calendar,False):
            bydate[d].append((a,b))
        for d,a,b,*_ in times:
            if key=="unavailable" and any(a<hi and b>lo for lo,hi in bydate[d]):
                return False
            if key=="available" and not any(lo<=a and b<=hi for lo,hi in bydate[d]):
                return False
    return True


def clashes(events, travel=None):
    dates=defaultdict(list)
    for row in events:
        dates[row[0]].append(row)
    for d,day in dates.items():
        for (_,a,b,l,s,_),(_,c,f,r,t,_) in combinations(sorted(day),2):
            gap = 0 if travel is None or l==r else travel.get(l,{}).get(r)
            if b>c:
                yield "overlap",d,s,t
            elif gap is None or b+gap>c:
                yield "travel",d,s,t


def _reserve_feasible(capacity, reserves, groups):
    """Max flow across overlapping eligibility classes without creating seats."""
    if sum(groups.values())>capacity or sum(reserves.values())>capacity:
        return False
    if not reserves:
        return True
    net=defaultdict(Counter)
    def arc(x,y,n):
        net[x][y]=n
        net[y][x]=0
    arc("general","sink",capacity-sum(reserves.values()))
    for tag,n in reserves.items():
        arc(("tag",tag),"sink",n)
    for ix,(tags,n) in enumerate(groups.items()):
        arc("source",ix,n)
        arc(ix,"general",n)
        for tag in tags & reserves.keys():
            arc(ix,("tag",tag),n)
    sent=0
    while sent<sum(groups.values()):
        q=deque(["source"])
        back={"source":None}
        while q and "sink" not in back:
            x=q.popleft()
            for y,n in net[x].items():
                if n>0 and y not in back:
                    back[y]=x
                    q.append(y)
        if "sink" not in back:
            return False
        n=capacity
        x="sink"
        while x!="source":
            n=min(n,net[back[x]][x])
            x=back[x]
        x="sink"
        while x!="source":
            net[back[x]][x]-=n
            net[x][back[x]]+=n
            x=back[x]
        sent+=n
    return True


def _replay(doc,plan,manifest,affected):
    validate(doc)
    if manifest is not None and digest(freeze(doc,variant=manifest["variant"]))!=digest(manifest):
        raise Invalid("Frozen inputs or registration changed")
    people,_,_=cohort(doc)
    def index(key):
        return {r["id"]:r for r in doc[key]}
    courses=index("courses")
    sections=index("sections")
    teachers=index("teachers")
    rooms=index("rooms")
    aliases={a:k for k,c in courses.items() for a in [k,*c.get("aliases",[])]}
    cal=_calendar(doc["calendar"])
    history=doc.get("history",{})
    errors=[]
    bad_sections=set()
    bad_people=set()

    def fail(code,who="",*,secs=(),owner=None,detail=None):
        errors.append({"code":code,"entity":who,"sections":list(secs),"detail":detail})
        bad_sections.update(secs)
        if owner:
            bad_people.add(owner)

    if plan.get("input_hash")!=digest(doc):
        fail("input_hash")
    if (not isinstance(plan.get("open"),dict) or not isinstance(plan.get("assignments"),dict)):
        raise Invalid("Missing exported ledger")
    selected=plan["open"]
    assigned=plan["assignments"]
    for extra in sorted(set(selected)-sections.keys()):
        fail("unknown_section",extra)
    for extra in sorted(set(assigned)-people.keys()):
        fail("unknown_student",extra)
    counts=Counter()
    staff_times=defaultdict(list)
    room_times=defaultdict(list)
    staff_async=Counter()
    taught=defaultdict(set)
    catalogue={}
    events={}
    section_users=defaultdict(set)
    owned=defaultdict(set)
    for sid,s in sections.items():
        cid=s["course"]
        c=courses[cid]
        chosen=selected.get(sid)
        if "locked" in s and s["locked"] is not None and chosen!=(
                None if s["locked"]=="CLOSED" else s["locked"]):
            fail("section_lock",sid,secs=[sid])
        if sid not in selected:
            if s.get("required") or s.get("occupied",0):
                fail("required_closed",sid,secs=[sid])
            continue
        o=next((x for x in s["options"] if x["id"]==chosen),None)
        if not o:
            fail("unknown_option",sid,secs=[sid])
            continue
        catalogue[sid]=o
        counts[cid]+=1
        if s.get("status","scheduled") not in ("scheduled","async") or s.get("cancelled"):
            fail("unschedulable",sid,secs=[sid])
        times=[]
        if s.get("history_finished"):
            events[sid]=[]
            continue
        if s.get("status")!="async":
            if o["pattern"] in history.get("expired",[]):
                fail("past_time",sid,secs=[sid])
            room=rooms[o["room"]]
            if not (set(s.get("features",[]))|set(c.get("features",[])))<=set(room["features"]):
                fail("room_equipment",room["id"],secs=[sid])
            if o["capacity"]>room["capacity"]:
                fail("room_capacity",room["id"],secs=[sid])
            for slot in doc["patterns"][o["pattern"]]:
                dates=list(_expand([slot],cal))
                if not dates:
                    fail("no_teaching_date",sid,secs=[sid])
                times.extend((d,a,b,room["building"],sid,s["intensity"]) for d,a,b in dates)
            if not _available(room,times,cal):
                fail("room_closed",room["id"],secs=[sid])
            room_times[room["id"]].extend(times)
            required_minutes=history.get("delivered",{}).get(sid,{}).get(
                "outstanding",c.get("contact_minutes",{}).get(s["component"],1))
            if sum(t[2]-t[1] for t in times)<required_minutes:
                fail("insufficient_contact",sid,secs=[sid])
        else:
            if c.get("contact_minutes",{}).get(s["component"],0)>0:
                fail("async_contact",sid,secs=[sid])
        events[sid]=times
        for tid in o["teachers"]:
            staff=teachers[tid]
            if not {cid,cid+":"+s["component"]}.intersection(staff["qualified"]):
                fail("unqualified",tid,secs=[sid])
            if not _available(staff,times,cal):
                fail("teacher_unavailable",tid,secs=[sid])
            staff_times[tid].extend(times)
            if s.get("status")=="async":
                staff_async[tid]+=s["async_minutes"]
            taught[tid].add(sid)

    for cid,c in courses.items():
        if not c.get("min_sections",0)<=counts[cid]<=c.get("max_sections",len(sections)):
            fail("offering_count",cid)
    for rid,times in room_times.items():
        for code,d,s,t in clashes(times):
            fail("room_"+code,rid,secs=[s,t],detail=d)
    for tid,staff in teachers.items():
        times=staff_times[tid]
        for code,d,s,t in clashes(times,doc["travel"]):
            fail("teacher_"+code,tid,secs=[s,t],detail=d)
        daily,weekly=Counter(),Counter()
        for d,a,b,*_ in times:
            daily[d]+=b-a
            weekly[date.fromisoformat(d).isocalendar()[:2]]+=b-a
        elapsed=history.get("teacher_usage",{}).get(tid,{})
        load=sum(daily.values())+staff_async[tid]+elapsed.get("minutes",0)
        held=set(elapsed.get("sections",[]))|taught[tid]
        for week in weekly:
            weekly[week]+=elapsed.get("weeks",{}).get("%d-W%02d"%week,0)
        if (not staff.get("min_minutes",0)<=load<=staff["max_minutes"]
            or max(daily.values(),default=0)>staff.get("max_daily",1440)
            or max(weekly.values(),default=0)>staff.get("max_weekly",10080)
            or not staff.get("min_sections",0)<=len(held)<=staff.get("max_sections",len(sections))):
            fail("teacher_load",tid,secs=sorted(taught[tid]),detail=load)

    outcomes={}
    timing_cache={}
    for uid,p in people.items():
        if uid not in assigned:
            fail("missing_student",uid,owner=uid)
        picks=assigned.get(uid,{})
        requirements={r["id"]:r for r in p.get("requests",[])}
        if set(picks)-requirements.keys():
            fail("unknown_request",uid,owner=uid)
        known=bool(requirements) and not p.get("incomplete")
        if not known and any(picks.values()):
            fail("unverified_demand",uid,owner=uid)
        courses_taken=set()
        credits=0
        reasons=[]
        primary=alternative=fulfilled=required=covered=0
        student_tags=set(p.get("tags",[]))
        previous_courses={aliases.get(x,x) for x in p.get("completed",[])}
        for rid,req in requirements.items():
            entries=picks.get(rid,[])
            count=req.get("count",1)
            if len(entries)>count:
                fail("too_many_choices",uid,owner=uid,detail=rid)
            if len(entries)<count:
                reasons.append("missing:"+rid)
            if req.get("mandatory",True):
                required+=count
                covered+=len(entries)
            for entry in entries:
                raw=entry["course"]
                if raw not in req["courses"]:
                    fail("unauthorized_substitute",uid,owner=uid,detail=raw)
                    continue
                cid=aliases[raw]
                c=courses[cid]
                if cid in courses_taken:
                    fail("same_physical_course",uid,owner=uid,detail=cid)
                courses_taken.add(cid)
                if not set(c.get("requires_tags",[]))<=student_tags:
                    fail("eligibility",uid,owner=uid,detail=cid)
                if not {aliases.get(r,r) for r in c.get("prerequisites",[])}<=previous_courses:
                    fail("prerequisite",uid,owner=uid,detail=cid)
                for ix,rule in enumerate(c.get("prerequisite_groups",[])):
                    qualified=previous_courses.intersection(aliases.get(r,r) for r in rule["courses"])
                    if len(qualified)<rule.get("count",1):
                        fail("prerequisite_group",uid,owner=uid,detail=[cid,ix])
                earning=c["credits"]
                if "registration_sets" in c:
                    same=[b for b in c["registration_sets"] if sorted(b["sections"])==sorted(entry["sections"])]
                    if len(same)!=1:
                        fail("unapproved_registration_set",uid,owner=uid,detail=[cid,entry["sections"]])
                    else:
                        rule=same[0]
                        earning=rule.get("credits",earning)
                        if (("allowed_courses" in rule and raw not in rule["allowed_courses"]) or
                            any(tag not in student_tags for tag in rule.get("requires_tags",[])) or
                            ("any_tags" in rule and not any(tag in student_tags for tag in rule["any_tags"])) or
                            any(tag in student_tags for tag in rule.get("excludes_tags",[]))):
                            fail("registration_set_eligibility",uid,owner=uid,detail=[cid,rule["id"]])
                credits+=earning
                components=[]
                links=set()
                for sec in entry["sections"]:
                    if sec not in catalogue or sections[sec]["course"]!=cid or sec in owned[uid]:
                        fail("invalid_section_assignment",uid,owner=uid,detail=sec)
                        continue
                    unit=sections[sec]
                    if (raw not in unit.get("allowed_courses",[raw]) or
                            student_tags.intersection(unit.get("excludes_tags",[])) or
                            set(unit.get("requires_tags",[]))-student_tags):
                        fail("section_eligibility",uid,owner=uid,detail=sec)
                    if sec in history.get("delivered",{}) and sec not in p.get("continued_sections",[]):
                        fail("retroactive_enrollment",uid,owner=uid,detail=sec)
                    components.append(unit["component"])
                    if unit.get("link"):
                        links.add(unit["link"])
                    if unit.get("status")!="async" and not unit.get("history_finished"):
                        room=rooms[catalogue[sec]["room"]]
                        if not set(p.get("features",[]))<=set(room["features"]):
                            fail("accessibility",uid,owner=uid,detail=sec)
                    section_users[sec].add(uid)
                    owned[uid].add(sec)
                if (any(components.count(k)!=1 for k in c["components"]) or
                    any(v!=1 or k not in c["components"]+c.get("additional_components",[])
                        for k,v in Counter(components).items()) or len(links)>1):
                    fail("missing_or_incompatible_component",uid,owner=uid,detail=cid)
                if raw in req.get("primary",req["courses"][:count]):
                    primary+=1
                else:
                    alternative+=1
                fulfilled+=1
        for block in p.get("atomic_requests",[]):
            sizes=[(len(picks.get(k,[])),requirements[k].get("count",1)) for k in block["requests"]]
            if any(chosen for chosen,_ in sizes) and any(a!=b for a,b in sizes):
                fail("split_registration_group",uid,owner=uid,detail=block["id"])
        for cid in courses_taken:
            c=courses[cid]
            if not {aliases[r] for r in c.get("corequisites",[])}<=courses_taken:
                fail("corequisite",uid,owner=uid,detail=cid)
            for ix,rule in enumerate(c.get("corequisite_groups",[])):
                present=courses_taken.intersection(aliases[r] for r in rule["courses"])
                if len(present)<rule.get("count",1):
                    fail("corequisite_group",uid,owner=uid,detail=[cid,ix])
            if {aliases.get(r,r) for r in c.get("excludes",[])} & (courses_taken | previous_courses):
                fail("exclusion",uid,owner=uid,detail=cid)
        if credits>p.get("max_credits",0):
            fail("credit_overload",uid,owner=uid)
        if credits<p.get("min_credits",0):
            reasons.append("credits")
        if not known:
            reasons.append("incomplete_input")
        if not set(p.get("locked_sections",[]))<=owned[uid]:
            fail("lost_lock",uid,owner=uid)
        key=tuple(sorted(owned[uid]))
        if key not in timing_cache:
            times=[e for sec in key for e in events[sec]]
            timing_cache[key]=(times,list(clashes(times,doc["travel"])))
        times,conflicts=timing_cache[key]
        for code,d,s,t in conflicts:
            fail("student_"+code,uid,owner=uid,detail=[d,s,t])
        if not _available(p,times,cal):
            fail("student_unavailable",uid,owner=uid)
        outcomes[uid]={"complete":False,"credits":credits,"sections":list(key),
                       "required":required,"required_met":covered,"assigned":fulfilled,
                       "first_choices":primary,"approved_alternatives":alternative,"reasons":reasons}

    occupancy={}
    for sec,o in catalogue.items():
        users=section_users[sec]
        s=sections[sec]
        remaining=o["capacity"]-s.get("occupied",0)
        eligibility=Counter(frozenset(people[u].get("tags",[])) for u in users)
        if len(users)>remaining:
            fail("over_capacity",sec,secs=[sec],detail=len(users)-remaining)
        if len(users)<s.get("min_size",0):
            fail("under_minimum",sec,secs=[sec])
        if len(users)<=remaining and not _reserve_feasible(remaining,s.get("reserves",{}),eligibility):
            fail("reserved_seat",sec,secs=[sec])
        occupancy[sec]={"assigned":len(users),"external":s.get("occupied",0),"capacity":o["capacity"]}

    approval={}
    if "seat_expansion" in doc:
        charges={}
        for sid,used in catalogue.items():
            if "increase_from" in used:
                initial=next(v for v in sections[sid]["options"] if v["id"]==used["increase_from"])
                charges[sid]=used["capacity"]-initial["capacity"]
        amount=sum(charges.values())
        budget=doc["seat_expansion"]["budget"]
        if amount>budget:
            fail("seat_expansion_budget","seat_expansion",secs=sorted(charges),detail=amount-budget)
        approval=dict(limit=budget,activated=amount,by_section=charges)
    pools={}
    for group in doc.get("seat_pools",[]):
        members=group["sections"]
        assigned_count=sum(len(section_users[sec]) for sec in members)
        external=group.get("outside",0)+sum(sections[sec].get("occupied",0) for sec in members)
        pools[group["id"]]=dict(assigned=assigned_count,external=external,capacity=group["capacity"])
        if "max_open" in group:
            active=sorted(set(members)&set(catalogue))
            pools[group["id"]].update(opened=len(active),max_open=group["max_open"])
            if len(active)>group["max_open"]:
                fail("shared_opening_limit",group["id"],secs=active,detail=len(active)-group["max_open"])
        if "max_offered" in group:
            active=sorted(set(members)&set(catalogue))
            total=group.get("outside",0)+sum(catalogue[s]["capacity"] for s in active)
            pools[group["id"]].update(offered=total,max_offered=group["max_offered"])
            if total>group["max_offered"]:
                fail("shared_offered_limit",group["id"],secs=active,detail=total-group["max_offered"])
        if assigned_count+external>group["capacity"]:
            fail("shared_capacity",group["id"],secs=list(members),
                 detail=assigned_count+external-group["capacity"])
    for uid,out in outcomes.items():
        if bad_sections.intersection(out["sections"]) or uid in bad_people:
            out["reasons"].append("hard_violation")
        out["complete"]=not out["reasons"]
        if people[uid].get("protected") and not out["complete"]:
            fail("lost_protected",uid,owner=uid)
    # Only credit valid requests to the per-choice metrics.
    valid_people=[r for r in outcomes.values() if "hard_violation" not in r["reasons"]]
    total=sum(r.get("count",1) for p in people.values() for r in p.get("requests",[]))
    must=sum(x["required"] for x in outcomes.values())
    earned=sum(x["required_met"] for x in valid_people)
    primary=sum(x["first_choices"] for x in valid_people)
    alt=sum(x["approved_alternatives"] for x in valid_people)
    return {"valid":not errors,"hard_violations":len(errors),"errors":errors,
            "N":len(people),"K":sum(x["complete"] for x in outcomes.values()),
            "outcomes":outcomes,"groups":group_counts(people,outcomes,affected),
            "occupancy":occupancy, "events":events, "taught":{k:sorted(v) for k,v in taught.items()},
            **({"seat_pools":pools} if pools else {}),
            **({"seat_expansion":approval} if approval else {}),
            "required":must,"required_met":earned,"required_rate":earned/must if must else None,
            "first_choices":primary,"approved_alternatives":alt,"choice_total":total,
            "primary_rate":primary/total if total else None,"alternative_rate":alt/total if total else None,
            "open_count":len(catalogue),"candidate_sections":len(sections),
            "teachers_used":sum(bool(sids) for sids in taught.values())}


def audit(doc, plan, manifest=None, affected=()):
    """All defects are fatal to certification. Invalid ledgers are still diagnostic."""
    try:
        return _replay(doc,plan,manifest,affected)
    except (Invalid,ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError) as exc:
        return {"valid":False,"hard_violations":1,
                "errors":[{"code":"malformed","detail":str(exc)}],
                "K":None,"N":manifest.get("N") if isinstance(manifest,dict) else None}
