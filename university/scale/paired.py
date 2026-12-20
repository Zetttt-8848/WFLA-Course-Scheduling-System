"""Independent verification of both school budgets, route peaks and group shortfalls."""
from __future__ import annotations
from collections import Counter,defaultdict
from itertools import product
from .audit import _tables,_check_route,_peak
from ..campus.metrics import distribution
from ..campus.protocol import digest


def independently_bound(d,prior,target):
    """Optimistic number of compatible people, with distinct lab seats for each band."""
    dates,conflicts,_=_tables(d)
    cache={}
    eligible=Counter()
    cool=0
    bound_hot=0
    protected=0
    labs=defaultdict(set)
    for key,x in d["pools"].items():
        if x["role"]=="lab":
            labs[x["slot"]].add(x["seats"])
    sizes=set.union(*labs.values())
    if len(sizes)!=1:
        raise ValueError("Nonhomogeneous laboratories")
    size=next(iter(sizes))
    supply=sum(1 for x in d["rooms"].values() if x["family"]=="lab" for s in labs if s in x["slots"])
    for p,before in zip(d["students"],prior,strict=True):
        key=tuple(p[k] for k in ("band","blocked","ready","preferred","alternate","credits"))
        if key not in cache:
            menu=defaultdict(list)
            for name,x in d["pools"].items():
                if x["band"] in (None,p["band"]):
                    menu[x["role"]].append(name)
            candidates=product(*(menu[v] for v in ("core","lecture","lab","elective")))
            peaks=[_peak(d,dates,r) for r in candidates if not _check_route(p,r,d,conflicts)]
            cache[key]=(bool(peaks),bool(peaks) and min(peaks)<=target)
        possible,best=cache[key]
        if possible:
            eligible[str(p["band"])]+=1
        cool+=best
        protected+=bool(before)
        bound_hot+=bool(before) and not best
    gains=sorted((min(size,v-i) for v in eligible.values() for i in range(0,v,size)),reverse=True)
    return dict(max_K=sum(gains[:supply]),compatible=sum(eligible.values()),by_band=dict(eligible),
                full_sections=gains.count(size),tail_segments=sorted((x%size for x in eligible.values()),reverse=True),
                places=supply,seats=size,can_stay_cool=cool,forced_protected_peak=bound_hot,protected=protected)


def loads(d,plan):
    dates=_tables(d)[0]
    by_role=defaultdict(list)
    courses={}
    cache={}
    student={}
    instructor={}
    def metrics(pools):
        if pools not in cache:
            days=set()
            for k in pools:
                days.update(dates[d["pools"][k]["slot"]])
            cache[pools]=(_peak(d,dates,pools),len(days),len(pools))
        return cache[pools]
    for s in plan["sections"]:
        courses[s["id"]]=s["pool"]
        by_role[s["teacher"]].append(s["pool"])
    for u,selection in enumerate(plan["assignments"]):
        if selection:
            student[u]=metrics(tuple(courses[s] for s in selection))
    for t,keys in by_role.items():
        instructor[t]=metrics(tuple(sorted(keys)))
    return dict(student=student,instructor=instructor)


def contrasts(old,new):
    result={}
    for role in old:
        before,after=old[role],new[role]
        common=sorted(before.keys() & after.keys())
        out=result[role]=dict(prior=len(before),current=len(after),paired=len(common),
                              lost=len(before)-len(common),gained=len(after)-len(common),metrics={})
        for idx,measure in enumerate(("peak","days","components")):
            first=[before[u][idx] for u in common]
            second=[after[u][idx] for u in common]
            differences=[y-x for x,y in zip(first,second,strict=True)]
            out["metrics"][measure]=dict(
                old_active=distribution(x[idx] for x in before.values()),
                new_active=distribution(x[idx] for x in after.values()),
                old_paired=distribution(first),new_paired=distribution(second),
                differences=distribution(differences),increased=sum(x>0 for x in differences),
                decreased=sum(x<0 for x in differences))
    return result


def fairness(result):
    groups=sorted(result["groups"],key=lambda x:x["group"])
    return sum(max(0,(95*g["N"]+99)//100-g["K"])**2/g["N"] for g in groups)


def summary(d,old,p,a,log,equity,threshold):
    if not a["valid"]:
        return dict(reconstructed=False)
    previous=old["witness"]["assignments"]
    bound=independently_bound(d,previous,threshold)
    if bound!=log["capacity"] or a["K"]>bound["max_K"]:
        raise ValueError("Invalid band bound")
    data=loads(d,p)
    student=data["student"]
    affected=[u for u,r in student.items() if r[0]>threshold]
    high_old=sum(bool(previous[u]) for u in affected)
    floor=max(bound["forced_protected_peak"],a["K"]-bound["can_stay_cool"])
    value=fairness(a)
    if (len(affected)!=log["hot"] or high_old!=log["protected_hot"] or len(affected)<floor or
            high_old<bound["forced_protected_peak"] or abs(value-equity["after"])>1e-7):
        raise ValueError("Computed excess counts or shortfalls disagree")
    for role,pop in data.items():
        if distribution(x[0] for x in pop.values())["p95"]!=a[role+"_load_p95"]:
            raise ValueError("Incorrect reproduction of nearest-rank percentile")
    return dict(reconstructed=True,upper=bound["max_K"],service_proven=bound["max_K"]==a["K"],
                hot_floor=floor,hot_proven=len(affected)==floor,protected_hot=high_old,hot=len(affected),
                shortfall_before=equity["before"],shortfall_after=equity["after"],
                swaps=len(equity["swaps"]),swap_hash=digest(equity["swaps"]),load_hash=digest(data))
