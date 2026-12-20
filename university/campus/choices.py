"""Compile institution-specific placements and request bundles for one shared model.

The checker in audit.py is deliberately independent of every function here.
"""
from __future__ import annotations
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from itertools import combinations, product
import time

from ..policies import teaching_dates
from .protocol import cohort, digest
from .schema import validate


def minute(t):
    return int(t[:2])*60 + int(t[3:])


def occurrence(slot, cal):
    if "date" in slot:
        d = slot["date"]
        if any(x["first"]<=d<=x["last"] for x in cal.get("breaks",[])):
            return ()
        for lim in cal.get("windows",[]):
            if lim["date"] == d and (slot["start"]<lim["start"] or slot["end"]>lim["end"]
                    or lim.get("start_exclusive") and slot["start"]==lim["start"]):
                return ()
        return (d,)
    return teaching_dates({"calendar":cal},slot["days"],slot.get("first"),slot.get("last"),
                          start=slot["start"],end=slot["end"],exclude=slot.get("omit",()))


def includes(slot, day):
    if "date" in slot:
        return day == slot["date"]
    return (slot.get("first","")<=day<=slot.get("last","~") and day not in slot.get("omit",[])
            and "MTWRFSU"[date.fromisoformat(day).weekday()] in slot["days"])


def allowed(resource, events):
    for d,start,end,*_ in events:
        if any(includes(x,d) and minute(x["end"])>start and minute(x["start"])<end
               for x in resource.get("unavailable",())):
            return False
        if ("available" in resource and not any(includes(x,d) and minute(x["start"])<=start
                    and minute(x["end"])>=end for x in resource["available"])):
            return False
    return True


def collision(left, right, matrix):
    """Two individual events, directed travel. Unknown cross-building time is unsafe."""
    if left[0]!=right[0]:
        return False
    a,b = (left,right) if left[1]<=right[1] else (right,left)
    transit = (0 if matrix is None or a[3]==b[3] else matrix.get(a[3],{}).get(b[3]))
    return transit is None or a[2]+transit>b[1]


def intersect(a,b,matrix):
    j=0
    for x in a:
        while j<len(b) and b[j][0]<x[0]:
            j+=1
        k=j
        while k<len(b) and b[k][0]==x[0]:
            if collision(x,b[k],matrix):
                return True
            k+=1
    return False


@dataclass
class Placement:
    sec: str
    opt: str
    course: str
    component: str
    link: str | None
    teachers: tuple
    room: str | None
    seats: int
    events: tuple
    contact: int

    @property
    def key(self):
        return self.sec,self.opt


@dataclass
class Route:
    allocation: dict
    choices: tuple
    complete: int
    required: int
    preferred: int


class Instance:
    def __init__(self, doc, *, before=None, fixed=None, locked_people=None, deadline=None):
        validate(doc)
        self.raw=doc
        self.history=doc.get("history",{})
        self.travel=doc["travel"]
        self.calendar={"breaks":[],"windows":[],"overrides":[],"subterms":[],**doc["calendar"]}
        self.courses={c["id"]:c for c in doc["courses"]}
        self.alias={a:k for k,c in self.courses.items() for a in [k,*c.get("aliases",[])]}
        self.sections={s["id"]:s for s in doc["sections"]}
        self.set_rules={}
        for cid,c in self.courses.items():
            if "registration_sets" in c:
                order=c["components"]+c.get("additional_components",[])
                self.set_rules[cid]={tuple(sorted(row["sections"],key=lambda x:
                    order.index(self.sections[x]["component"]))):row for row in c["registration_sets"]}
        self.rooms={r["id"]:r for r in doc["rooms"]}
        self.teachers={t["id"]:t for t in doc["teachers"]}
        self.people=cohort(doc)[0]
        self.placements={}
        self.units=defaultdict(list)
        self.by_section=defaultdict(list)
        self.excluded=defaultdict(list)
        self.before=before
        self.mandatory_minimum={}
        self.new_entries=set()
        self.increase={}
        self.equivalents={}
        self.fixed=fixed or {}
        self.locked_people=locked_people or set()
        self.deadline=deadline
        self._events={}
        for sec,s in self.sections.items():
            for o in s["options"]:
                self.check_time()
                reason=self.add(s,o)
                if reason:
                    self.excluded[sec].append([o["id"],reason])
        if "seat_expansion" in doc:
            self._same_meeting()

    def _same_meeting(self):
        # For a student, permitted enrollment-limit variants of the very same
        # class are interchangeable. The shared resource model still keeps
        # each distinct option and charges its full approved increase.
        classes=defaultdict(list)
        for sid,section in self.sections.items():
            options={o["id"]:o for o in section["options"]}
            for x in self.by_section[sid]:
                o=options[x.opt]
                base=o.get("increase_from",x.opt)
                self.increase[x.key]=o["capacity"]-options[base]["capacity"]
                if x.seats>0:
                    classes[sid,base].append(x)
        for cell in self.units:
            self.units[cell]=[]
        for variants in classes.values():
            x=variants[0]
            self.equivalents[x.key]=tuple(v.key for v in variants)
            self.units[x.course,x.component].append(x)

    def check_time(self):
        if self.deadline and time.monotonic()>=self.deadline:
            raise TimeoutError("time budget reached while compiling choices")

    def add(self,s,o):
        sid,cid=s["id"],s["course"]
        c=self.courses[cid]
        if s.get("status","scheduled") not in ("scheduled","async") or s.get("cancelled"):
            return "unavailable_section"
        if s.get("locked") not in (None,o["id"]) or self.fixed.get(sid,o["id"])!=o["id"]:
            return "fixed_elsewhere"
        seats=o["capacity"]-s.get("occupied",0)
        if seats<max(sum(s.get("reserves",{}).values()),s.get("min_size",0)):
            return "reserved_capacity"
        delivered=self.history.get("delivered",{}).get(sid)
        if s.get("history_finished"):
            x=Placement(sid,o["id"],cid,s["component"],s.get("link"),(),None,seats,(),0)
            self.placements[x.key]=x
            self.units[cid,s["component"]].append(x)
            self.by_section[sid].append(x)
            return None
        if s.get("status")=="async":
            if c.get("contact_minutes",{}).get(s["component"],0):
                return "async_contact"
            events=()
            load=s["async_minutes"]
        else:
            if o["pattern"] in self.history.get("expired",()):
                return "already_elapsed"
            r=self.rooms[o["room"]]
            if r["capacity"]<o["capacity"] or not (set(c.get("features",[]))|
                                                    set(s.get("features",[])))<=set(r["features"]):
                return "room_requirements"
            if o["pattern"] not in self._events:
                pairs=[]
                for x in self.raw["patterns"][o["pattern"]]:
                    dates=occurrence(x,self.calendar)
                    if not dates:
                        pairs=[]
                        break
                    pairs.extend((day,minute(x["start"]),minute(x["end"])) for day in dates)
                self._events[o["pattern"]]=sorted(pairs)
            times=self._events[o["pattern"]]
            if not times:
                return "no_effective_meetings"
            events=tuple((*x,r["building"],sid,s["intensity"]) for x in times)
            if any(collision(a,b,None) for a,b in zip(events,events[1:])):
                return "self_conflict"
            if not allowed(r,events):
                return "closed_room"
            load=sum(x[2]-x[1] for x in events)
            target=delivered["outstanding"] if delivered else c.get("contact_minutes",{}).get(s["component"],1)
            if load<target:
                return "contact_shortfall"
        for tid in o["teachers"]:
            t=self.teachers[tid]
            if not set(t["qualified"]) & {cid,cid+":"+s["component"]}:
                return "not_qualified"
            if load>t["max_minutes"] or not allowed(t,events):
                return "staff_unavailable"
        placement=Placement(sid,o["id"],cid,s["component"],s.get("link"),tuple(o["teachers"]),
                            o.get("room"),seats,events,load)
        self.placements[placement.key]=placement
        self.units[cid,s["component"]].append(placement)
        self.by_section[sid].append(placement)
        return None

    def groups(self, *, expand=False, preserve=(), affected=(), match_before=False):
        preserve=set(preserve)
        groups=defaultdict(list)
        for uid,p in sorted(self.people.items()):
            previous=self.before["assignments"].get(uid) if self.before else None
            # An individually locked assignment is part of feasibility. For
            # other members change cost can be modeled with package counts.
            if match_before and uid not in self.locked_people:
                previous=None
            descriptor=[{k:v for k,v in p.items() if k!="id"},
                        previous,uid in self.locked_people,uid in preserve,uid in affected]
            if self.mandatory_minimum:
                descriptor.append(self.mandatory_minimum[uid])
            if self.new_entries:
                descriptor.append(uid in self.new_entries)
            key=uid if expand else digest(descriptor)
            groups[key].append(uid)
        return list(groups.values())

    def bundle_credits(self,parts):
        cid=parts[0].course
        if cid in self.set_rules:
            item=self.set_rules[cid][tuple(x.sec for x in parts)]
            return item.get("credits",self.courses[cid]["credits"])
        return self.courses[cid]["credits"]

    def bundles(self,p,raw):
        cid=self.alias[raw]
        c=self.courses[cid]
        history={self.alias.get(k,k) for k in p.get("completed",[])}
        if (not set(c.get("requires_tags",[]))<=set(p.get("tags",[])) or
            not {self.alias.get(k,k) for k in c.get("prerequisites",[])}<=history or
            {self.alias.get(k,k) for k in c.get("excludes",[])} & history):
            return
        if any(sum(self.alias.get(k,k) in history for k in g["courses"])<g.get("count",1)
               for g in c.get("prerequisite_groups",[])):
            return
        choices=[]
        tags=set(p.get("tags",[]))
        eligible=defaultdict(list)
        for component in c["components"]+c.get("additional_components",[]):
            alternatives=[x for x in self.units[cid,component] if x.seats and allowed(p,x.events)
                          and raw in self.sections[x.sec].get("allowed_courses",[raw])
                          and set(self.sections[x.sec].get("requires_tags",[]))<=tags
                          and not tags.intersection(self.sections[x.sec].get("excludes_tags",[]))
                          and (x.sec not in self.history.get("delivered",{}) or
                               x.sec in p.get("continued_sections",[]))
                          and (x.room is None or set(p.get("features",[]))<=set(self.rooms[x.room]["features"]))]
            choices.append(alternatives)
            if cid in self.set_rules:
                for x in alternatives:
                    eligible[x.sec].append(x)

        def permitted():
            if cid not in self.set_rules:
                yield from product(*choices)
                return
            for key,rule in self.set_rules[cid].items():
                self.check_time()
                if (raw not in rule.get("allowed_courses",[raw]) or
                    not tags.issuperset(rule.get("requires_tags",[])) or
                    "any_tags" in rule and tags.isdisjoint(rule["any_tags"]) or
                    not tags.isdisjoint(rule.get("excludes_tags",[]))):
                    continue
                yield from product(*(eligible[s] for s in key))

        for parts in permitted():
            self.check_time()
            if len({x.link for x in parts if x.link})>1:
                continue
            if not any(intersect(a.events,b.events,self.travel) for a,b in combinations(parts,2)):
                yield parts

    def routes(self,uid,*,must_complete=False,partial=True):
        p=self.people[uid]
        reqs=p.get("requests",[])
        prior=self.before["assignments"].get(uid) if self.before else None
        hard=must_complete or p.get("protected",False)
        frozen=uid in self.locked_people
        locks=set(p.get("locked_sections",[]))
        if p.get("incomplete") or not reqs:
            if not hard and not locks and not (frozen and prior):
                yield Route({},(),0,0,0)
            return
        menu={v:list(self.bundles(p,v)) for r in reqs for v in r["courses"]}
        # All earlier members of an atomic block have already committed to
        # either a full selection or no enrollment. Intersections are allowed.
        atomic=defaultdict(list)
        for block in p.get("atomic_requests",[]):
            ordered=[r["id"] for r in reqs if r["id"] in block["requests"]]
            for i,k in enumerate(ordered):
                atomic[k].append(ordered[0] if i else None)
        # Build request groups incrementally. A lecture/lab package remains atomic.
        def visit(i,chosen,parts,seen,credit,required,preferred,complete):
            self.check_time()
            if i==len(reqs):
                if not locks<={x.sec for x in parts} or (frozen and prior!=chosen):
                    return
                for cid in seen:
                    c=self.courses[cid]
                    if (not {self.alias[k] for k in c.get("corequisites",[])}<=seen or
                        {self.alias.get(k,k) for k in c.get("excludes",[])} & seen):
                        return
                    if any(sum(self.alias[k] in seen for k in g["courses"])<g.get("count",1)
                           for g in c.get("corequisite_groups",[])):
                        return
                success=complete and credit>=p["min_credits"]
                if success or not hard and (partial or not parts):
                    yield Route(chosen,parts,int(success),required,preferred)
                return
            r=reqs[i]
            need=r.get("count",1)
            primary=set(r.get("primary",r["courses"][:need]))
            minimum=need if hard else self.mandatory_minimum.get(uid,{}).get(r["id"],0)
            for size in range(need,minimum-1,-1):
                if r["id"] in atomic:
                    if size not in (0,need) or any((other in chosen)!=(size>0)
                            for other in atomic[r["id"]] if other is not None):
                        continue
                for subset in combinations(r["courses"],size):
                    physical=[self.alias[v] for v in subset]
                    if len(set(physical))!=len(physical) or set(physical)&seen:
                        continue
                    variable=any(c in self.set_rules for c in physical)
                    if not variable:
                        total=credit+sum(self.courses[c]["credits"] for c in physical)
                        if total>p["max_credits"]:
                            continue
                    for combination in product(*(menu[v] for v in subset)):
                        self.check_time()
                        if variable:
                            total=credit+sum(self.bundle_credits(parts) for parts in combination)
                            if total>p["max_credits"]:
                                continue
                        extra=tuple(x for pack in combination for x in pack)
                        if any(intersect(x.events,y.events,self.travel)
                               for x in extra for y in parts) or any(
                                   intersect(x.events,y.events,self.travel)
                                   for x,y in combinations(extra,2)):
                            continue
                        selection=[{"course":raw,"sections":[x.sec for x in pack]}
                                   for raw,pack in zip(subset,combination)]
                        yield from visit(i+1,{**chosen,r["id"]:selection} if selection else chosen,
                                         parts+extra,seen|set(physical),total,
                                         required+size*r.get("mandatory",True),
                                         preferred+len(primary.intersection(subset)),complete and size==need)
        yield from visit(0,{},(),set(),0,0,0,True)
