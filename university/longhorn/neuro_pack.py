"""Shared-pool packing for an identical full-demand stratum.

Use the tightest common lecture as a partition. Generate one complete route
per block of identical requests when that suffices. The relaxation drops all
competition *except* the lecture cut when lower-bounding individual workload.
Check the actual proposal against every shared constraint after expansion.
"""
from __future__ import annotations

from collections import defaultdict,Counter
from itertools import combinations,permutations
from math import gcd
from time import monotonic

from .diagram import bits
from .neuro_data import compatible, simultaneous, route_load


class Paths:
    def __init__(self,study):
        self.study=study
        self.options=study.options
        self.domains=tuple(study.domains[i] for i in (1,0,2,3,4,5))
        self.zero=(0,)*len(self.domains)
        self.reserved=simultaneous(study)
        self.competes={k:{k} for k in self.options}
        for cut in self.reserved:
            for k in cut:
                self.competes[k].update(cut)
        self.pool=defaultdict(list)
        self.levels={}
        self.keys={}
        activity={}
        total_dates=len(study.dates)
        self.step=0
        for k,option in self.options.items():
            times=defaultdict(int)
            minutes=[0]*total_dates
            for m in option.periods:
                if m.end-m.start<20:
                    raise ValueError("Use an explicit ordered adjacency model for short classes")
                self.step=gcd(self.step,m.end-m.start)
                for d in bits(m.calendar):
                    minutes[d]+=m.end-m.start
                times[m.start,m.end,m.site]|=m.calendar
            self.keys[k]=tuple(sorted(times.items())),option.final
            activity[k]=tuple(minutes)
            if option.slot==0:
                lecture=option.periods[0]
                seat=(lecture.calendar,lecture.start,lecture.site,lecture.room)
                self.pool[seat].append(k)
        self.pool=tuple(tuple(sorted(v)) for k,v in sorted(self.pool.items()))
        if any(x not in self.competes[y] for members in self.pool for x in members for y in members):
            raise ValueError("Unverified overlapping principal pool")
        # Same dated workloads for all options means a single inequality suffices.
        days={}
        for i in range(total_dates):
            days[tuple(v[i] for v in activity.values())]=i
        self.minutes={k:tuple(value[i] for i in days.values()) for k,value in activity.items()}
        self.initial=(0,)*len(days)
        self.floor=(sum(min(sum(activity[k]) for k in slot) for slot in self.domains)
                    +total_dates*self.step-1)//(total_dates*self.step)*self.step
        self.room={}
        self.pair=defaultdict(dict)
        for i,slot in enumerate(self.domains):
            for k in slot:
                masks=[]
                a=self.options[k]
                for following in self.domains[i+1:]:
                    m=0
                    for j,l in enumerate(following):
                        b=self.options[l]
                        if not compatible(a,b,study.gap):
                            continue
                        m|=1<<j
                        cost=sum((x.calendar&y.calendar).bit_count() for x in a.periods for y in b.periods
                                  if x.end-x.start>=75 and y.end-y.start>=75 and
                                  (0<=x.start-y.end<20 or 0<=y.start-x.end<20))
                        if cost:
                            self.pair[l][k]=cost
                    masks.append(m)
                self.room[k]=tuple(masks)
        self.intra={k:sum((x.calendar&y.calendar).bit_count() for x,y in combinations(r.periods,2)
                     if x.end-x.start>=75 and y.end-y.start>=75 and
                     (0<=x.start-y.end<20 or 0<=y.start-x.end<20)) for k,r in self.options.items()}
        self.memo={}
        self.visits=0
        self.deadline=float("inf")

    def free(self,forbidden,cs):
        """One member per identical future calendar suffices for a single new route."""
        masks=[]
        for l,layer in enumerate(self.domains):
            mask=0
            seen=set()
            for i,k in enumerate(layer):
                if k in forbidden or l==0 and k not in cs or self.keys[k] in seen:
                    continue
                seen.add(self.keys[k])
                mask|=1<<i
            masks.append(mask)
        return tuple(masks)

    def match(self,masks,peak,adjacent):
        if 0 in masks:
            return None
        path=[]
        def extend(index,rem,loads,prior):
            self.visits+=1
            if not self.visits%2048 and monotonic()>self.deadline:
                raise TimeoutError
            if not rem:
                return tuple(path),max(loads),prior
            for i in bits(rem[0]):
                k=self.domains[index][i]
                second=prior+self.intra[k]+sum(self.pair[k].get(t,0) for t in path)
                if second>adjacent:
                    continue
                days=tuple(a+b for a,b in zip(loads,self.minutes[k],strict=True))
                if max(days)>peak:
                    continue
                other=tuple(a & b for a,b in zip(rem[1:],self.room[k],strict=True))
                if 0 in other:
                    continue
                path.append(k)
                result=extend(index+1,other,days,second)
                path.pop()
                if result is not None:
                    return result
            return None
        return extend(0,masks,self.initial,0)

    def best(self,slot,forbidden=(),limits=(1440,10**5),first=False):
        masks=self.free(forbidden,self.pool[slot])
        key=(masks,limits,first)
        if key in self.memo:
            return self.memo[key]
        if first:
            ans=self.match(masks,*limits)
        else:
            ans=None
            for threshold in range(self.floor,limits[0]+1,self.step):
                found=self.match(masks,threshold,limits[1])
                if not found:
                    continue
                ans=found
                while ans[2]:
                    trial=self.match(masks,threshold,ans[2]-1)
                    if not trial:
                        break
                    ans=trial
                break
        self.memo[key]=ans
        return ans

    def block(self,path,forbidden):
        for k in path:
            forbidden.update(self.competes[k])

    def single_minima(self):
        return [self.best(i) for i in range(len(self.pool))]

    def relaxation(self,quota,k):
        """For each first-component pool the cheapest path can be reused at most quota times."""
        places=[r[1:] for r in self.single_minima() if r is not None for _ in range(quota)]
        if len(places)<k:
            raise ValueError("Not enough usable principal seats")
        return tuple(sum(v[i] for v in sorted(places)[:k]) for i in range(2))

    def initial_plan(self,n,quota,seconds):
        t=monotonic()
        self.deadline=t+seconds
        active=[]
        assigned=[]
        forbidden=set()
        timed_out=False
        try:
            for pool in range(len(self.pool)):
                if len(assigned)==n:
                    break
                found=self.best(pool,forbidden,first=True)
                if not found:
                    continue
                path=found[0]
                count=min(quota,n-len(assigned))
                active.append((pool,count,found[1:]))
                assigned.extend([path]*count)
                self.block(path,forbidden)
        except TimeoutError:
            timed_out=True
        self.deadline=float("inf")
        answer=assigned+[()]*(n-len(assigned))
        complete=len(assigned)==min(n,len(self.pool)*quota)
        return answer,active,dict(status="TIMEOUT" if timed_out else "OPTIMAL" if complete else "FEASIBLE",
                                  elapsed=monotonic()-t)

    def protect(self,base,active,quota,seconds):
        t=monotonic()
        self.deadline=t+seconds
        incumbent=base
        best=tuple(sum(count*limits[i] for _,count,limits in active) for i in range(2))
        lower=None
        tried=0
        status="FEASIBLE"
        try:
            lower=self.relaxation(quota,sum(bool(row) for row in base))
            positions=tuple(range(len(active)))
            for mapping in permutations(range(len(self.pool)),len(active)):
                if best==lower:
                    break
                for order in permutations(positions):
                    if monotonic()>self.deadline:
                        raise TimeoutError
                    tried+=1
                    lock=set()
                    selected={}
                    for j in order:
                        result=self.best(mapping[j],lock,active[j][2])
                        if not result:
                            break
                        selected[j]=result
                        self.block(result[0],lock)
                    if len(selected)!=len(active):
                        continue
                    cost=tuple(sum(selected[j][i]*active[j][1] for j in positions) for i in (1,2))
                    if cost<best:
                        best=cost
                        result=[selected[j][0] for j in positions for _ in range(active[j][1])]
                        incumbent=result+[()]*(len(base)-len(result))
                    if best==lower:
                        break
            if lower==best:
                status="BOUND_MATCHED"
        except TimeoutError:
            status="TIMEOUT"
        self.deadline=float("inf")
        return incumbent,dict(status=status,lower=lower,objective=best,orders=tried,elapsed=monotonic()-t)


def score(study,plan):
    cache={}
    usage=Counter()
    for row in plan:
        if row:
            usage.update(row)
            if row not in cache:
                cache[row]=route_load(study,row)
    return cache, usage
