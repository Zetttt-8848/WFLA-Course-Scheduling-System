"""Exhaustive time relaxation, independent of optimization, resource lanes and pairing assumptions."""
from __future__ import annotations

from collections import Counter
from functools import lru_cache
from itertools import combinations,product

from .data import MATH,evidence
from .grid import DESIGN


def as_minutes(t):
    return int(t[:2])*60+int(t[-2:])


def standard(r):
    """Start minutes transcribed independently from the two applicable module lines."""
    if r["section"] in ("31683","31628"):
        values=range(480,961,120)
    elif r["course"] in MATH and r["component"]=="Lecture":
        values=range(480,1021,60)
    else:
        values=[as_minutes(r["start"])]
    return tuple(values)


def durations(rows):
    return {k:as_minutes(r["end"])-as_minutes(r["start"]) for k,r in rows.items()}


def contact():
    """Minutes per registration, including each scheduled component once."""
    _,rows,bundles,_=evidence()
    lengths=durations(rows)
    for code in DESIGN["courses"]:
        if code in MATH:
            groups=[[k,d] for k,options in bundles[code].items() for d in options]
        else:
            groups=[[k for k,r in rows.items() if r["course"]==code]]
        for keys in groups:
            counts=[len(rows[k]["calendar_dates"]) for k in keys]
            minutes=sum(lengths[k]*n for k,n in zip(keys,counts))
            yield dict(course=code,sections="+".join(keys),dates=counts,
                       durations=[lengths[k] for k in keys],total=minutes,
                       reference=3000,difference=minutes-3000,
                       determination="unresolved" if minutes<3000 else "duration_only")


@lru_cache(maxsize=1)
def proof():
    _,rows,bundles,_=evidence()
    lengths=durations(rows)
    dates={k:set(v["calendar_dates"]) for k,v in rows.items()}
    original={k:as_minutes(v["start"]) for k,v in rows.items()}
    assert all(original[k] in standard(v) for k,v in rows.items())
    fixed=tuple(k for k,r in rows.items() if r["course"] not in MATH)
    result=[]
    for gap in DESIGN["gap_minutes"]:
        by_edits=Counter()
        paired=Counter()
        reasons=Counter()
        first={}
        attempts=count=0
        for code in MATH:
            discussions=[k for k,r in rows.items() if r["course"]==code and r["component"]=="Discussion"]
            for lec,dis in product(bundles[code],discussions):
                keys=(*fixed,lec,dis)
                edges=[(i,j,lengths[a]+gap,lengths[b]+gap) for (i,a),(j,b)
                       in combinations(enumerate(keys),2) if not dates[a].isdisjoint(dates[b])]
                if any(rows[keys[i]]["course"]==rows[keys[j]]["course"] and
                       rows[keys[i]]["course"] not in MATH for i,j,_,_ in edges):
                    raise ValueError("Check same-room transition exception")
                old=tuple(original[k] for k in keys)
                count+=1
                for i,j,ij,ji in edges:
                    if old[i]+ij>old[j] and old[j]+ji>old[i]:
                        reasons[(keys[i],keys[j])]+=1
                for starts in product(*(standard(rows[k]) for k in keys)):
                    attempts+=1
                    if any(starts[i]+ij>starts[j] and starts[j]+ji>starts[i] for i,j,ij,ji in edges):
                        continue
                    n=sum(x!=y for x,y in zip(old,starts))
                    by_edits[n]+=1
                    if dis in bundles[code][lec]:
                        paired[n]+=1
                    if n not in first:
                        first[n]=dict(lecture=lec,discussion=dis,changed={
                            k:v for k,v in zip(keys,starts) if v!=original[k]})
        if (count,attempts)!=(80,20000):
            raise ValueError("Incomplete enumeration")
        result.append(dict(gap=gap,pairs=count,assignments=attempts,
                      minimum=min(by_edits,default=None),printed_minimum=min(paired,default=None),
                      feasible=[by_edits[i] for i in range(4)],printed_feasible=[paired[i] for i in range(4)],
                      examples=[first.get(i) for i in range(4)],
                      conflict_pairs=[dict(left=a,right=b,bundles=n) for (a,b),n in sorted(reasons.items())]))
    return result


if __name__=="__main__":
    import json
    print(json.dumps(dict(contacts=list(contact()),clock=proof()),indent=2))
