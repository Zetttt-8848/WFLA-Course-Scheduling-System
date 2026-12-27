"""Independent sweep from printed fields and named documentary overlays, without optimizer state."""
from __future__ import annotations

from collections import Counter,defaultdict
from datetime import date
from itertools import combinations
from math import gcd

from ..campus.protocol import digest
from ..policies import austin_neuro as program, austin_rotation
from ..policies import austin_finals, austin_cs312, austin_updates, austin_tip
from .diagram import independent_totals
from .neuro_data import CFG, edition_rows


def minute(value):
    return int(value[:2])*60+int(value[3:])


def collision(x,y,gap):
    """Each time is a printed half-open interval, and walking is additional."""
    start,end,site=x[:3]
    a,b,other=y[:3]
    if end<=a:
        distance=a-end
    elif b<=start:
        distance=start-b
    else:
        return True
    return site!=other and distance<gap


def calendar(row,rotation):
    per_date=defaultdict(list)
    for m in [*row["meetings"],*row["extra_meetings"]]:
        if (not m["start"] or not m["end"] or not m["room"] or not m["building"]
                or not m["candidate_dates"] or m["candidate_basis"]=="special_review"):
            return {}
        days=m["candidate_dates"]
        for i,d in enumerate(days):
            room=m["room"]
            if row["course"]=="CH 104M":
                pair=austin_rotation.ROOMS[row["group"]]
                if rotation=="meeting_index":
                    step=i
                elif rotation=="calendar_week":
                    step=(date.fromisoformat(d)-date.fromisoformat(days[0])).days//7
                else:
                    raise ValueError("Unregistered phase")
                room=pair[(pair.index(room)+step)%2]
            per_date[d].append((minute(m["start"]),minute(m["end"]),m["building"],room))
    return {d:sorted(periods) for d,periods in per_date.items()}


def appointments(weekly,events):
    return [(d,a,b) for d,items in weekly.items() for a,b,*_ in items
             if any(d==when and max(a,s)<min(b,t) for when,s,t in events)]


def evaluate(weekly,gap):
    peak=continuous=transfers=long_pairs=lunch=detours=off=0
    for spans in weekly.values():
        ordered=sorted(spans)
        if not ordered or any(collision(a,b,gap) for a,b in combinations(ordered,2)):
            raise ValueError("Dated conflict or transfer shortfall")
        peak=max(peak,sum(b-a for a,b,*_ in ordered))
        start=ordered[0][0]
        for i,(a,b,c,room) in enumerate(ordered):
            if i:
                s,t,prev,_=ordered[i-1]
                dt=a-t
                transfers+=int(prev!=c)
                detours+=int(dt>=90)
                if dt>10:
                    start=a
                if s+75<=t and a+75<=b and dt<=19:
                    long_pairs+=1
            continuous=max(continuous,b-start)
            off+=b-a-max(0,min(b,1020)-max(a,540))
        limits=[(0,0,"",""),*ordered,(1440,1440,"","")]
        lunch+=int(max(min(b[0],840)-max(a[1],690) for a,b in zip(limits,limits[1:]))<30)
    return dict(peak=peak,adjacent=long_pairs,continuous=continuous,days=len(weekly),
                long_gaps=detours,missed_lunch=lunch,building_changes=transfers,outside_9_17=off)


class Audit:
    """Replay all required numbers, including rejection reasons and the shared room ledger."""

    def __init__(self,rows,docs,edition,rotation,gap):
        school=edition_rows(rows,docs,edition)
        self.raw={r["unique"]:r for r in school if r["course"] in program.COUNTS}
        self.gap=gap
        self.time={}
        self.labels={}
        self.final={}
        self.group={}
        self._loads={}
        docs_seen={(x["unique"],x["course"]) for x in docs}
        cst=[(x["date"],minute(x["start"]),minute(x["end"])) for x in austin_cs312.exams()]
        uncertain={r["unique"] for r in austin_updates.changes() if not r["eligible_for_default_overlay"]}
        final={i:(x["date"],minute(x["start"]),minute(x["end"]))
               for x in austin_finals.finals() for i in x["numbers"]}
        if (len(self.raw)!=sum(program.COUNTS.values()) or
                Counter(r["course"] for r in self.raw.values())!=program.COUNTS):
            raise ValueError("Missing original number")
        for k,v in self.raw.items():
            c=v["course"]
            if edition in ("index","syllabus") and (k,c) not in docs_seen:
                continue
            if edition=="syllabus" and k in uncertain:
                continue
            if (k in program.SIGNATURE or k in austin_tip.MATH or
                    (c in program.SPECIAL and program.SPECIAL[c][0]==v["group"]) or v["unattached_rooms"]):
                continue
            clock=calendar(v,rotation)
            if not clock or appointments(clock,cst):
                continue
            if any(collision(x,y,gap) for spans in clock.values() for x,y in combinations(spans,2)):
                continue
            slot,=[i for i,options in enumerate(CFG["slots"]) if c in options]
            self.group[k]=slot
            self.time[k]=clock
            self.labels[k]=tuple(sorted({u for m in v["meetings"] for u in m["teachers"]}))
            if k in final:
                self.final[k]=final[k]
        self.signatures={}
        for k,times in self.time.items():
            by_interval=defaultdict(set)
            for d,periods in times.items():
                for s,t,site,_ in periods:
                    by_interval[s,t,site].add(d)
            self.signatures[k]=[(span,frozenset(days)) for span,days in by_interval.items()]

    def compatible(self,x,y):
        if x in self.final and y in self.final:
            d,s,t=self.final[x]
            a,b,c=self.final[y]
            if d==a and max(b,s)<min(t,c):
                return False
        return all(days.isdisjoint(occ) or not collision(a,b,self.gap)
                for a,days in self.signatures[x] for b,occ in self.signatures[y])

    def crosscheck(self,study,full=True):
        if (set(study.options)!=set(self.time) or set(study.exclusions)!=self.raw.keys()-self.time.keys()
                or len(study.domains)!=len(CFG["slots"]) or sum(map(len,study.domains))!=len(self.time)):
            raise ValueError("Eligibility or grouping mismatch")
        for k,v in study.options.items():
            actual=defaultdict(list)
            for x in v.periods:
                for i,d in enumerate(study.dates):
                    if x.calendar&(1<<i):
                        actual[d].append((x.start,x.end,x.site,x.room))
            if ({d:sorted(val) for d,val in actual.items()}!=self.time[k]
                    or v.uid!=k or v.course!=self.raw[k]["course"] or v.credits!=self.raw[k]["units"]
                    or v.slot!=self.group[k]):
                raise ValueError("Translated component differs from source")
        if full:
            # Different order of requirements than the diagram.
            order=(0,2,1,4,3,5)
            return independent_totals([[k for k in self.time if self.group[k]==i] for i in order],self.compatible)

    def test_number_set(self,numbers):
        key=tuple(sorted(numbers))
        if key in self._loads:
            return self._loads[key]
        if (len(key)!=len(CFG["slots"]) or len(set(key))!=len(key) or any(x not in self.group for x in key)
                or sorted(self.group[x] for x in key)!=list(range(len(CFG["slots"])))
                or sum(self.raw[k]["units"] for k in key)!=17):
            raise ValueError("Incomplete, repeated or ineligible requirements")
        taking={self.raw[k]["course"] for k in key}
        if austin_tip.missing_corequisite(key) or austin_finals.review(key)["overlaps"]:
            raise ValueError("Linked course or exam conflict")
        whole=defaultdict(list)
        for k in key:
            r=self.raw[k]
            dep=program.DEPENDENCIES.get(r["course"])
            if dep and not set(dep[0])&taking:
                raise ValueError("Missing required concurrent choice")
            for day,spans in self.time[k].items():
                whole[day].extend(spans)
        result=evaluate(whole,self.gap)
        self._loads[key]=result
        return result

    def bound(self,n,quota):
        """Each person consumes one C S 312 seat. Rebuild a common physical pool cut."""
        ids=[k for k,s in self.group.items() if s==0]
        buckets=defaultdict(set)
        for k in ids:
            component=self.raw[k]["meetings"][0]
            if not component["candidate_dates"]:
                raise ValueError("No cut witness date")
            d=min(component["candidate_dates"])
            a=minute(component["start"])
            site,room=component["building"],component["room"]
            if not any(s<=a<t and b==site and r==room for s,t,b,r in self.time[k][d]):
                raise ValueError("Missing physical intersection")
            buckets[d,a,site,room].add(k)
        return min(n,len(buckets)*quota),sorted(sorted(v) for v in buckets.values())

    def daily_certificate(self):
        """Every complete request must fit this much classroom time into this many days."""
        unit=0
        totals=defaultdict(int)
        days=set()
        for k,weekly in self.time.items():
            days.update(weekly)
            for periods in weekly.values():
                for a,b,_,_ in periods:
                    unit=gcd(unit,b-a)
                    totals[k]+=b-a
        least=[min(total for k,total in totals.items() if self.group[k]==slot)
               for slot in range(len(CFG["slots"]))]
        units_by_day=len(days)*unit
        peak=(sum(least)+units_by_day-1)//units_by_day*unit
        return dict(slot_minimum_minutes=least,minimum_total=sum(least),date_count=len(days),
                    step=unit,peak_lower=peak,adjacent_lower=0)

    def verify(self,n,quota,allocation,original=None):
        if type(n) is not int or n<=0 or type(quota) is not int or quota<=0 or len(allocation)!=n:
            raise ValueError("Changed denominator or budget")
        loads={}
        usage=Counter()
        for i,record in enumerate(allocation):
            if type(record) not in (tuple,list):
                raise ValueError("Invalid path")
            if not record:
                continue
            loads[i]=self.test_number_set(record)
            usage.update(record)
        if any(nr>quota for nr in usage.values()):
            raise ValueError("Registration-number pool exceeded")
        events=defaultdict(Counter)
        for k,count in usage.items():
            for day,spans in self.time[k].items():
                for a,b,site,room in spans:
                    events[day,site,room][a]+=count
                    events[day,site,room][b]-=count
        max_use=0
        for times in events.values():
            total=0
            for t in sorted(times):
                total+=times[t]
                max_use=max(total,max_use)
                if total>quota or total<0:
                    raise ValueError("Simultaneous room pool exceeded")
            if total:
                raise ValueError("Unbalanced date")
        if original is not None:
            if set(loads)!=set(original):
                raise ValueError("Worse service or swapped identities")
            if any(loads[i][k]>old[k] for i,old in original.items() for k in ("peak","adjacent")):
                raise ValueError("Individual workload got worse")
        upper,cut=self.bound(n,quota)
        if len(loads)>upper:
            raise ValueError("Room bound contradicted")
        return dict(N=n,K=len(loads),hard_violations=0,credit_total=17*len(loads),
             simulated_threshold=100*len(loads)>=95*n,coverage_upper=upper,room_cut=cut,
             max_pool_use=max_use,distinct_numbers=len(usage),known_finals=sum(v for k,v in usage.items() if k in self.final),
             missing_finals=sum(v for k,v in usage.items() if k not in self.final),
             used_staff_labels=len({p for k in usage for p in self.labels[k]}),
             numbers_missing_some_staff=sum(any(not m["teachers"] for m in self.raw[k]["meetings"]) for k in usage),
             timetable_hash=digest(sorted((k,self.time[k]) for k in usage)),assignment_hash=digest(allocation)),loads
