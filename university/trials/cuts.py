"""Recheck necessary conditions directly on raw timetables, independently of CP-SAT.

The relaxation preserves courses, calendar dates, direct conflict witnesses and
seats. It deliberately ignores student-specific constraints and instructor load.
Every real complete basket is a basket of the relaxation, never the converse.
"""
from __future__ import annotations
from collections import Counter,defaultdict
from functools import lru_cache
from itertools import combinations,product
from math import prod
from ..campus.audit import _available,_calendar,_expand,clashes
from ..campus.protocol import cohort,digest
from ..campus.schema import Invalid,validate


def _best_subset(weights,edges):
    """Exact maximum weight independent set for the small relaxed demand signatures."""
    conflicts={i:0 for i in range(len(weights))}
    for i,j in edges:
        conflicts[i]|=1<<j
        conflicts[j]|=1<<i

    @lru_cache(None)
    def best(mask):
        if not mask:
            return 0,()
        bit=mask & (-mask)
        i=bit.bit_length()-1
        skip=best(mask^bit)
        n,tail=best((mask^bit)&~conflicts[i])
        return max(skip,(n+weights[i],(i,*tail)))
    return best((1<<len(weights))-1)


class Relaxation:
    """A bounded proof search. Exceeding a proof budget is not a negative result."""
    def __init__(self,d):
        validate(d)
        if d.get("history"):
            raise Invalid("Apply this cut only to full, unprojected teaching terms")
        self.doc=d
        self.people=cohort(d)[0]
        self.courses={r["id"]:r for r in d["courses"]}
        self.sections={r["id"]:r for r in d["sections"]}
        self.alias={k:c for c,r in self.courses.items() for k in [c,*r.get("aliases",[])]}
        self.rooms={r["id"]:r for r in d["rooms"]}
        self.staff={t["id"]:t for t in d["teachers"]}
        self.cal=_calendar(d["calendar"])
        self.by_unit=defaultdict(list)
        self.by_class=defaultdict(list)
        self.events={}
        self.seats={}
        self.options={}
        self.rejected={}
        self.shared={}
        self.person={}
        self.impossible=[]
        for sid,s in self.sections.items():
            for o in s["options"]:
                k=(sid,o["id"])
                reason=self._choice(k,s,o)
                if reason:
                    self.rejected["/".join(k)]=reason
                    continue
                self.options[k]=o
                self.seats[k]=o["capacity"]-s.get("occupied",0)
                self.by_class[sid].append(k)
                if self.seats[k]>0:
                    self.by_unit[s["course"],s["component"]].append(k)
            if not self.by_class[sid] and (s.get("required") or s.get("occupied") or
                                            s.get("locked") not in (None,"CLOSED")):
                self.impossible.append(dict(section=sid,reason="no_authorized_option",
                                            outside=s.get("occupied",0)))
        for code,c in self.courses.items():
            count=sum(bool(self.by_class[k]) for k,s in self.sections.items() if s["course"]==code)
            if count<c.get("min_sections",0):
                self.impossible.append(dict(course=code,minimum=c["min_sections"],usable=count))
        # Pair incompatibilities have direct meeting witnesses (calendar day and reason).
        for i,j in combinations(self.options,2):
            left,right=self.options[i],self.options[j]
            if i[0]==j[0]:
                self.shared[i,j]=self.shared[j,i]="distinct_choices_for_one_section"
                continue
            hit=next(clashes(self.events[i]+self.events[j],d["travel"]),None)
            if not hit:
                continue
            reason=hit[0]+"@"+hit[1]
            self.person[i,j]=self.person[j,i]=reason
            if left.get("room") is not None and left.get("room")==right.get("room") and hit[0]=="overlap":
                self.shared[i,j]=self.shared[j,i]="room_"+reason
            elif set(left["teachers"])&set(right["teachers"]):
                self.shared[i,j]=self.shared[j,i]="teacher_"+reason

    def _choice(self,k,s,o):
        if s.get("cancelled") or s.get("status","scheduled") not in ("scheduled","async"):
            return "unavailable_status"
        if s.get("locked") not in (None,o["id"]):
            return "not_locked_option"
        times=[]
        if s.get("status")!="async":
            room=self.rooms[o["room"]]
            if o["capacity"]>room["capacity"]:
                return "room_capacity"
            for x in self.doc["patterns"][o["pattern"]]:
                for dt,a,b in _expand([x],self.cal):
                    times.append((dt,a,b,room["building"],k[0],s["intensity"]))
            if not times or not _available(room,times,self.cal):
                return "no_date_or_room_unavailable"
        for tid in o["teachers"]:
            if not _available(self.staff[tid],times,self.cal):
                return "teacher_unavailable"
        self.events[k]=times
        return None

    def _menus(self,requests):
        groups=[]
        for codes in requests:
            alternatives=[]
            for c in codes:
                rows=[self.by_unit[c,component] for component in self.courses[c]["components"]]
                if prod(map(len,rows))>25000:
                    raise Invalid("Component cut too large")
                alternatives.extend(product(*rows))
            groups.append(alternatives)
        if prod(map(len,groups))>25000:
            raise Invalid("Basket cut too large")
        paths=set()
        for selection in product(*groups):
            parts=tuple(x for row in selection for x in row)
            if not any(pair in self.person or pair in self.shared for pair in combinations(parts,2)):
                paths.add(frozenset(parts))
        return paths

    def _weights(self,paths,counts):
        # Only assert an incompatibility when two served groups would
        # necessarily open a pair of conflicting placements.
        forced=[set.intersection(*map(set,g)) if g else set() for g in paths]
        weights=[count if valid else 0 for count,valid in zip(counts,paths)]
        edges=[]
        examples=[]
        for i,j in combinations(range(len(forced)),2):
            for a,b in product(sorted(forced[i]),sorted(forced[j])):
                if (a,b) in self.shared:
                    edges.append((i,j))
                    examples.append(dict(left=i,right=j,first=list(a),second=list(b),why=self.shared[a,b]))
                    break
        n,subset=_best_subset(weights,edges)
        return dict(upper=n,possible_counts=weights,conflicts=examples,
                    largest_compatible=[i for i in subset if weights[i]])

    def certificate(self):
        n=len(self.people)
        result=dict(input_hash=digest(self.doc),N=n,target=(95*n+99)//100,
                    blocked=self.impossible,rejected=self.rejected)
        if self.impossible:
            return dict(result,K_upper=None,proof="mandatory_supply_contradiction")
        # Selecting just one candidate from each multi-course requirement
        # is a relaxation of selecting its full prescribed positive count.
        signatures=Counter()
        for p in self.people.values():
            requests=tuple(sorted(tuple(sorted({self.alias[c] for c in r["courses"]}))
                                  for r in p.get("requests",[]) if r.get("count",1)>0))
            signatures[requests]+=1
        if len(signatures)>18:
            raise Invalid("Cut budget limited to 18 different course baskets")
        reqs=sorted(signatures)
        counts=[signatures[r] for r in reqs]
        paths=[self._menus(r) for r in reqs]
        joint=self._weights(paths,counts)
        best=joint["upper"]
        summary=[]
        for cid,c in self.courses.items():
            forced=[i for i,r in enumerate(reqs) if (cid,) in r]
            if not forced:
                continue
            free=n-sum(counts[i] for i in forced)
            for component in c["components"]:
                # Bound the contribution from each physical section separately.
                # Its alternative placements cannot be combined to cover more people.
                caps=[]
                for sid,s in self.sections.items():
                    if s["course"]!=cid or s["component"]!=component:
                        continue
                    cases=[]
                    for choice in self.by_class[sid]:
                        use=[[route for route in menu if choice in route] if i in forced else []
                             for i,menu in enumerate(paths)]
                        bound=self._weights(use,counts)
                        capacity=max(0,self.seats[choice])
                        cases.append(dict(option=choice[1],seats=capacity,
                                          K_limit=min(bound["upper"],capacity),**bound))
                    caps.append(dict(section=sid,upper=max([0,*[t["K_limit"] for t in cases]]),
                                     cases=cases))
                upper=min(n,free+sum(e["upper"] for e in caps))
                summary.append(dict(course=cid,component=component,unrestricted=free,
                                    K_limit=upper,classes=caps))
                best=min(best,upper)
        return dict(result,proof="conflict_or_capacity" if n and 100*best<95*n else "inconclusive",
                    K_upper=best,signatures=[dict(requests=[list(x) for x in s],size=w,baskets=len(b))
                                            for s,w,b in zip(reqs,counts,paths)],
                    joint=joint,units=sorted(summary,key=lambda x:(x["K_limit"],x["course"],x["component"])))
